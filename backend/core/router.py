"""Chat flow (SPEC v1.7 6.1; task 04 section 3) as a LangGraph StateGraph.

    usage limit -> input check -> Orchestrator `chat` (tools) -> output check -> END
                                                  ^ one rewrite |

The graph is code: it routes chat only and holds no business state. Nothing here moves cycles.step, writes a draft
or record, or changes a preference. Names from the team member list are replaced with "Team member" before anything
else, and `chat_turns` stores only the replaced text.

Fixed chat messages (SPEC 6.4) are used only in the five cases: input that looks like instructions to the AI, model
unavailable, content filtered, output check failed twice, usage limit. Every other reply is model text that passed
the output check, labelled "AI-generated", with sources built by code (SPEC 6.2) and at most one "Go to" button.
"""

from __future__ import annotations

import json
import re
import sqlite3
import time
from typing import Any, TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

import config as settings
from agents import orchestrator
from core.messages import msg
from core.state_machine import active_cycle, current_ranking
from core.team_members import all_names, replace_names
from core.usage import check_usage
from guard.chat_check import ChatCheckContext, check_chat
from guard.input import validate_input
from llm.client import get_llm
from llm.prompt_loader import load_prompt
from tools.executor import ChatSession, ToolError, execute, tool_definitions
from tools.ranking import RankingResult

# "Go to" buttons for navigation requests, found by code in the manager's message (SPEC 6.1 "Navigation").
NAV_VERB = re.compile(r"\b(open|go to|take me to|navigate to|where (is|do i find)|bring me to)\b", re.IGNORECASE)
PAGES = [("conversation kit", "2"), ("kit", "2"), ("decision history", "history"), ("history", "history"),
         ("score record", "scores"), ("scores", "scores"), ("survey overview", "overview"), ("overview", "overview"),
         ("meeting", "3"), ("record", "3"), ("track", "track"), ("review", "4"), ("results", "1"),
         ("dashboard", "metrics"), ("home", "metrics")]
DATA_TOOLS = {"get_item", "list_items", "compare", "get_levels_overall", "get_kpis", "sql_sandbox"}


class ChatState(TypedDict, total=False):
    team_id: str
    turn_id: int
    message: str            # after name replacement
    active_screen: str
    session: ChatSession
    turn: Any               # orchestrator.ChatTurn
    attempt: int
    failures: list[str]
    reply: str
    ai: bool
    button: str | None
    sources: list[dict]


def _con(config: RunnableConfig) -> sqlite3.Connection:
    return config["configurable"]["con"]


def _fixed(key: str) -> ChatState:
    return {"reply": msg(key), "ai": False, "sources": [], "button": None}


# ---------------------------------------------------------------- nodes
def input_check(state: ChatState, config: RunnableConfig) -> ChatState:
    check = validate_input(state["message"], "chat")
    if check.ok:
        return {}
    _con(config).execute(
        "INSERT INTO ui_events (ts, team_id, screen, action, payload_json) VALUES (datetime('now'),?,?,?,?)",
        (state["team_id"], state.get("active_screen"), "input_guard_hit", json.dumps({"hit": check.hit, "kind": "chat"})))
    return _fixed(check.reply_key)


def orchestrate(state: ChatState, config: RunnableConfig) -> ChatState:
    con, team_id = _con(config), state["team_id"]
    version, instructions = load_prompt("orchestrator", "chat")
    llm = get_llm()
    if llm is None:
        _log(con, state, version, "none", None, {"error": "MODEL_UNAVAILABLE"})
        return _fixed("MODEL_UNAVAILABLE")
    session = ChatSession(team_id=team_id, names=all_names(con, team_id), earlier_results=_earlier_results(con, team_id))

    def run_tool(name: str, args: dict) -> Any:
        start = time.monotonic()
        try:
            result = execute(name, args, session)
        except ToolError as exc:
            session.calls.append({"name": name, "args": args, "error": str(exc), "ms": _ms(start)})
            return {"error": str(exc)}
        session.calls.append({"name": name, "args": args, "result": result, "ms": _ms(start)})
        return result

    turn = orchestrator.answer(llm, instructions=instructions, tools=tool_definitions(), history=_history(con, state),
                               context=_context(con, state), message=state["message"], run_tool=run_tool)
    _log_steps(con, state, version, llm.deployment, turn, session)
    if turn.error:
        return _fixed(turn.error)
    return {"session": session, "turn": turn, "attempt": 0}


def output_check(state: ChatState, config: RunnableConfig) -> ChatState:
    con, turn, session = _con(config), state["turn"], state["session"]
    failures = check_chat(turn.text, _check_context(con, state))
    con.execute("UPDATE agent_calls SET guard_result_json=? WHERE call_id=(SELECT MAX(call_id) FROM agent_calls "
                "WHERE team_id=? AND mode='chat')",
                (json.dumps({"ok": not failures, "failures": failures, "attempt": state["attempt"]}), state["team_id"]))
    if not failures:
        return {"reply": turn.text, "ai": True, "sources": _sources(session), "button": _button(state, session),
                "failures": []}
    if state["attempt"] >= 1:
        return {**_fixed("OUTPUT_CHECK_FAILED"), "failures": failures}
    return {"failures": failures}


def rewrite(state: ChatState, config: RunnableConfig) -> ChatState:
    con = _con(config)
    version, instructions = load_prompt("orchestrator", "chat")
    llm = get_llm()
    turn = orchestrator.rewrite(llm, instructions=instructions, tools=tool_definitions(), turn=state["turn"],
                                failures=state["failures"])
    _log_steps(con, state, version, llm.deployment, turn, None)
    if turn.error:
        return _fixed(turn.error)
    return {"turn": turn, "attempt": 1}


def _after_check(state: ChatState) -> str:
    return "rewrite" if state.get("failures") and "reply" not in state else "end"


def build_graph():
    g = StateGraph(ChatState)
    for name, fn in (("input_check", input_check), ("orchestrate", orchestrate), ("output_check", output_check),
                     ("rewrite", rewrite)):
        g.add_node(name, fn)
    g.add_edge(START, "input_check")
    g.add_conditional_edges("input_check", lambda s: "end" if "reply" in s else "next", {"end": END, "next": "orchestrate"})
    g.add_conditional_edges("orchestrate", lambda s: "end" if "reply" in s else "next", {"end": END, "next": "output_check"})
    g.add_conditional_edges("output_check", _after_check, {"rewrite": "rewrite", "end": END})
    g.add_conditional_edges("rewrite", lambda s: "end" if "reply" in s else "next", {"end": END, "next": "output_check"})
    return g.compile()


GRAPH = build_graph()


def chat(con: sqlite3.Connection, team_id: str, message: str, active_screen: str = "1") -> dict:
    """One chat message -> {reply, ai, button, sources}. Turns are stored after name replacement."""
    limit = check_usage(con, team_id)
    if limit:  # not stored, so retrying does not extend the limit; the rest of the app keeps working
        con.execute("INSERT INTO ui_events (ts, team_id, screen, action, payload_json) VALUES (datetime('now'),?,?,?,?)",
                    (team_id, active_screen, "usage_limit", json.dumps({"limit": limit})))
        return {**_fixed(limit)}
    text = replace_names(message, all_names(con, team_id))
    turn_id = con.execute("INSERT INTO chat_turns (team_id, ts, role, text, screen) "
                          "VALUES (?, datetime('now'), 'user', ?, ?)", (team_id, text, active_screen)).lastrowid
    state = GRAPH.invoke({"team_id": team_id, "turn_id": turn_id, "message": text, "active_screen": active_screen},
                         config={"configurable": {"con": con}})
    con.execute("INSERT INTO chat_turns (team_id, ts, role, text, screen) VALUES (?, datetime('now'), 'assistant', ?, ?)",
                (team_id, state["reply"], active_screen))
    return {"reply": state["reply"], "ai": state.get("ai", False), "button": state.get("button"),
            "sources": state.get("sources", [])}


# ---------------------------------------------------------------- context, sources, logging
def _history(con: sqlite3.Connection, state: ChatState) -> list[dict]:
    rows = con.execute("SELECT role, text FROM (SELECT * FROM chat_turns WHERE team_id=? AND turn_id < ? "
                       "ORDER BY turn_id DESC LIMIT ?) ORDER BY turn_id",
                       (state["team_id"], state["turn_id"], settings.CHAT_HISTORY_TURNS * 2)).fetchall()
    return [{"role": r["role"], "content": r["text"]} for r in rows]


def _context(con: sqlite3.Connection, state: ChatState) -> dict:
    cycle = active_cycle(con, state["team_id"])
    rk = current_ranking(con, cycle["cycle_id"])
    items = []
    if rk:
        r = RankingResult.model_validate_json(rk["json"])
        items = [{"item_id": p.item_id, "role": role} for role, p in
                 ([("strength", r.strength)] if r.strength else []) + [("opportunity", p) for p in r.opportunities]]
    focus = json.loads(cycle["focus_item_ids_json"] or "[]") if "focus_item_ids_json" in cycle.keys() else []
    return {"step": cycle["step"], "page": state.get("active_screen"), "this_cycle_items": items, "focus_items": focus}


def _check_context(con: sqlite3.Connection, state: ChatState) -> ChatCheckContext:
    team_id, session = state["team_id"], state["session"]
    return ChatCheckContext(
        results=session.results(), message=state["message"], names=session.names,
        other_team_names=[r[0] for r in con.execute("SELECT team_name FROM teams WHERE team_id != ?", (team_id,))],
        q12_texts=[r[0] for r in con.execute("SELECT text FROM items")],
        passages=[p for c in session.calls if c["name"] == "search_gallup_docs" and "result" in c
                  for p in c["result"]["passages"]],
        canary=settings.CANARY)


def _earlier_results(con: sqlite3.Connection, team_id: str) -> list[Any]:
    """Tool results of the last CHAT_HISTORY_TURNS messages whose answer passed the check (SPEC 9.4)."""
    by_turn: dict[int, dict] = {}
    for r in con.execute("SELECT input_json, tool_calls_json, guard_result_json FROM agent_calls "
                         "WHERE team_id=? AND agent='orchestrator' AND mode='chat' ORDER BY call_id DESC LIMIT 60",
                         (team_id,)):
        turn = json.loads(r["input_json"] or "{}").get("turn_id")
        entry = by_turn.setdefault(turn, {"ok": False, "results": []})
        entry["ok"] |= bool(json.loads(r["guard_result_json"] or "{}").get("ok"))
        entry["results"] += [c["result"] for c in json.loads(r["tool_calls_json"] or "[]") if "result" in c]
    passed = [e["results"] for e in by_turn.values() if e["ok"]][:settings.CHAT_HISTORY_TURNS]
    return [x for results in passed for x in results]


def _sources(s: ChatSession) -> list[dict]:
    """SPEC 6.2: numbers -> Score record and year; Gallup -> document and page; history -> date and cycle."""
    out: list[dict] = []
    years: set[int] = set()
    for c in s.calls:
        result = c.get("result")
        if result is None:
            continue
        if c["name"] in DATA_TOOLS:
            years |= _years(result)
            if not _years(result):
                out.append({"kind": "data", "label": "Data source: Score record", "screen": "scores"})
        elif c["name"] == "get_commitments_history":
            for h in result["history"]:
                label = f"Decision History: {h['date']}" + (f" · Cycle {h['cycle']}" if h["cycle"] is not None else "")
                out.append({"kind": "history", "label": label, "screen": "history"})
            for cycle in sorted({x["cycle"] for x in result["commitments"]}):
                out.append({"kind": "history", "label": f"Commitments: Cycle {cycle}", "screen": "track"})
        elif c["name"] == "search_gallup_docs":
            for p in result["passages"]:
                sentences = re.split(r"(?<=[.!?])\s+", p.get("text") or "")
                out.append({"kind": "gallup", "label": f"{p.get('title')}, {p.get('page_or_section')}",
                            "excerpt": " ".join(sentences[:2])})
    out = [{"kind": "data", "label": f"Data source: Score record {y}", "screen": "scores"} for y in sorted(years)] + out
    return [dict(t) for t in dict.fromkeys(tuple(sorted(d.items())) for d in out)][:5]


def _years(result: Any) -> set[int]:
    if isinstance(result, dict):
        if "columns" in result and "year" in result["columns"]:
            i = result["columns"].index("year")
            return {r[i] for r in result["rows"] if isinstance(r[i], int)}
        found = {result["year"]} if isinstance(result.get("year"), int) else set()
        return found.union(*(_years(v) for v in result.values()))
    if isinstance(result, list):
        return set().union(*(_years(v) for v in result)) if result else set()
    return set()


def _button(state: ChatState, s: ChatSession) -> str | None:
    for c in s.calls:
        if c["name"] == "request_handoff" and "result" in c and not c["result"]["available"]:
            return c["result"]["page"]
    if s.sql_errors >= 2:
        return "scores"
    message = state["message"].lower()
    if NAV_VERB.search(message):
        return next((page for word, page in PAGES if re.search(rf"\b{word}\b", message)), None)
    return None


def _log(con, state: ChatState, version, deployment, step, guard: dict, output: str | None = None, calls=(),
         chunks=()) -> None:
    sql = [c["args"].get("sql") for c in calls if c["name"] == "sql_sandbox"]
    con.execute(
        "INSERT INTO agent_calls (ts, team_id, agent, mode, prompt_version, deployment, input_json, tool_calls_json, "
        "sql_json, retrieved_chunk_ids, output_json, guard_result_json, latency_ms, tokens_in, tokens_out) "
        "VALUES (datetime('now'),?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (state["team_id"], "orchestrator", "chat", version, deployment,
         json.dumps({"turn_id": state["turn_id"], "message": state["message"]}),
         json.dumps(list(calls), default=str), json.dumps(sql), json.dumps(list(chunks)), output,
         json.dumps(guard) if guard is not None else None,
         step.latency_ms if step else 0, step.tokens_in if step else 0, step.tokens_out if step else 0))


def _log_steps(con, state: ChatState, version, deployment, turn, session: ChatSession | None) -> None:
    """One agent_calls row per model call, with the tool calls (and SQL rows) it asked for."""
    calls = list(session.calls) if session else []
    for step in turn.steps:
        mine, calls = calls[:len(step.tool_calls)], calls[len(step.tool_calls):]
        mine = [{**c, "row_count": len(c["result"]["rows"])} if c["name"] == "sql_sandbox" and "result" in c else c
                for c in mine]
        chunks = [p["chunk_id"] for c in mine if c["name"] == "search_gallup_docs" and "result" in c
                  for p in c["result"]["passages"]]
        _log(con, state, version, deployment, step, None if step.ok else {"error": step.error},
             output=step.text, calls=mine, chunks=chunks)


def _ms(start: float) -> int:
    return int((time.monotonic() - start) * 1000)
