"""Chat flow (SPEC 6.1) as a LangGraph StateGraph.

    input_guard -> classify (Orchestrator) -> validate (code) -> one handler -> END

The graph is code: it routes chat only and holds no business state. cycles.step, drafts and
records live in SQLite and change only through core/state_machine.py button actions. No node
lets model output move the step, write a record or change a preference.

Replies: agent replies that passed the output guard are shown as written; every other reply
is a fixed message (SPEC 6.3). `button` = a "Go to {screen}" button shown with the reply;
`navigate` = code sets active_screen (intent `navigate` only).
"""

from __future__ import annotations

import re
import sqlite3
from typing import TypedDict

from langchain_core.runnables import RunnableConfig
from langgraph.graph import END, START, StateGraph

import config as settings
from agents import orchestrator
from core import dispatch
from core.agent_runner import mode_caller
from core.messages import msg
from core.state_machine import active_cycle, current_ranking, ranking_requirement
from guard.input import validate_input
from rag.retriever import search
from tools.ranking import RankingResult

SCREENS = {"1", "2", "3", "4", "history", "metrics"}
ITEM = re.compile(r"Q(0\d|1[0-2])")

# Demo 0 chat intents (task 02 section 3). Every other intent -> OUT_OF_SCOPE,
# except screen requests -> SCREEN_REQUEST_UNSUPPORTED (Interface Agent not in Demo 0).
DEMO0_INTENTS = {"explain_card", "why_question", "gallup_qa", "navigate", "out_of_scope", "screen_request"}


class ChatState(TypedDict, total=False):
    team_id: str
    message: str
    active_screen: str
    history: list[str]
    intent: str
    args: dict
    reply: str
    button: str | None
    navigate: str | None


def _con(config: RunnableConfig) -> sqlite3.Connection:
    return config["configurable"]["con"]


def _reply(key: str, **kw) -> ChatState:
    return {"intent": "reply", "reply": msg(key, **kw)}


# ---------------------------------------------------------------- nodes
def input_guard(state: ChatState, config: RunnableConfig) -> ChatState:
    check = validate_input(state["message"], "chat")
    if not check.ok:
        _con(config).execute(
            "INSERT INTO ui_events (ts, team_id, screen, action, payload_json) VALUES (datetime('now'),?,?,?,?)",
            (state["team_id"], state.get("active_screen"), "input_guard_hit", f'{{"hit": "{check.hit}", "kind": "chat"}}'))
        return _reply(check.reply_key)
    return {}


def classify(state: ChatState, config: RunnableConfig) -> ChatState:
    con = _con(config)
    cycle = active_cycle(con, state["team_id"])
    rk = current_ranking(con, cycle["cycle_id"])
    card_items = []
    if rk:
        r = RankingResult.model_validate_json(rk["json"])
        card_items = [p.item_id for p in ([r.strength] if r.strength else []) + r.opportunities]
    result = orchestrator.classify(mode_caller(con, state["team_id"]), message=state["message"],
                                   history=state.get("history", []), step=cycle["step"],
                                   active_screen=state.get("active_screen", "1"), card_items=card_items)
    if result.output is None:
        return _reply("CONTENT_FILTERED" if result.error == "CONTENT_FILTERED" else "MODEL_UNAVAILABLE")
    return {"intent": result.output.intent, "args": result.output.args.model_dump()}


def validate(state: ChatState, config: RunnableConfig) -> ChatState:
    """SPEC 6.1 steps 3-4. Code never trusts the model's args."""
    intent, args = state["intent"], dict(state.get("args") or {})
    if intent not in DEMO0_INTENTS:
        return _reply("OUT_OF_SCOPE")
    item = args.get("item_id")
    args["item_id"] = item if item and ITEM.fullmatch(item) else None  # optional args: invalid -> dropped
    if intent == "explain_card":
        if not args["item_id"]:
            return _reply("CLARIFY_ITEM")
        con = _con(config)
        unmet = ranking_requirement(con, active_cycle(con, state["team_id"]))
        if unmet:
            from core.messages import REQUIREMENTS

            text, screen = REQUIREMENTS[unmet]
            return {**_reply("MISSING_PREREQ", requirement=text), "button": str(screen)}
    if intent == "navigate" and args.get("screen") not in SCREENS:
        return _reply("CLARIFY_GENERIC")
    if intent == "gallup_qa" and not (args.get("question") or "").strip():
        args["question"] = state["message"]
    return {"args": args}


def handle_explain_card(state: ChatState, config: RunnableConfig) -> ChatState:
    con = _con(config)
    cycle = active_cycle(con, state["team_id"])
    text = dispatch.explain_card(con, state["team_id"], cycle["cycle_id"], state["args"]["item_id"],
                                 state["message"], state.get("history", []))
    return {"reply": text if text is not None else msg("MODEL_UNAVAILABLE")}


def handle_why(state: ChatState, config: RunnableConfig) -> ChatState:
    return {"reply": msg("WHY_REDIRECT"), "button": "2"}


def handle_gallup_qa(state: ChatState, config: RunnableConfig) -> ChatState:
    # TODO(P5): Coach gallup_qa over retrieved chunks. With no chunks there is nothing to cite.
    chunks = search(query=state["args"]["question"], k=5)
    if not chunks:
        return {"reply": msg("NOT_IN_DOCS")}
    return {"reply": msg("MODEL_UNAVAILABLE")}


def handle_navigate(state: ChatState, config: RunnableConfig) -> ChatState:
    return {"reply": msg("DONE"), "navigate": state["args"]["screen"]}


def handle_screen_request(state: ChatState, config: RunnableConfig) -> ChatState:
    return {"reply": msg("SCREEN_REQUEST_UNSUPPORTED")}


def handle_out_of_scope(state: ChatState, config: RunnableConfig) -> ChatState:
    return {"reply": msg("OUT_OF_SCOPE")}


HANDLERS = {
    "explain_card": handle_explain_card,
    "why_question": handle_why,
    "gallup_qa": handle_gallup_qa,
    "navigate": handle_navigate,
    "screen_request": handle_screen_request,
    "out_of_scope": handle_out_of_scope,
}


def _after(state: ChatState) -> str:
    return "end" if state.get("intent") == "reply" else "next"


def build_graph():
    g = StateGraph(ChatState)
    g.add_node("input_guard", input_guard)
    g.add_node("classify", classify)
    g.add_node("validate", validate)
    for name, fn in HANDLERS.items():
        g.add_node(name, fn)
        g.add_edge(name, END)
    g.add_edge(START, "input_guard")
    g.add_conditional_edges("input_guard", _after, {"end": END, "next": "classify"})
    g.add_conditional_edges("classify", _after, {"end": END, "next": "validate"})
    g.add_conditional_edges("validate", lambda s: "end" if s.get("intent") == "reply" else s["intent"],
                            {"end": END, **{k: k for k in HANDLERS}})
    return g.compile()


GRAPH = build_graph()


def chat(con: sqlite3.Connection, team_id: str, message: str, active_screen: str = "1") -> ChatState:
    history = [r["text"] for r in con.execute(
        "SELECT text FROM (SELECT * FROM chat_turns WHERE team_id=? ORDER BY turn_id DESC LIMIT ?) ORDER BY turn_id",
        (team_id, settings.CHAT_HISTORY_TURNS * 2))]
    state = GRAPH.invoke({"team_id": team_id, "message": message, "active_screen": active_screen, "history": history},
                         config={"configurable": {"con": con}})
    for role, text in (("user", message), ("assistant", state["reply"])):
        con.execute("INSERT INTO chat_turns (team_id, ts, role, text) VALUES (?, datetime('now'), ?, ?)",
                    (team_id, role, text))
    return state
