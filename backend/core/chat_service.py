"""Wiring of the Orchestrator chat into the app (replaces `core.router.chat`; task 04).

`chat(con, team_id, message, active_screen)` returns the front end's ChatReply shape
({"reply", "ai", "button", "sources"} plus "table") and does all database work: it reads the context, builds the tools
on the session team's agent.db rows, runs agents.orchestrator.chat, writes chat_turns and agent_calls.

Everything host-specific is in the small `_host_*` helpers at the bottom, so a renamed setting or module is fixed in
one place. Nothing here sends a team id, other teams' data or member names to the model.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agents import orchestrator
from agents.orchestrator import ChatContext, ChatDeps, values_from_json
from core.usage import check_usage, ensure_counted_column
from guard.chat_output import Value
from tools.chat_tools import AgentData, ChatTools, sql_tool_adapter

# page name (tools/chat_tools.PAGES) -> front-end SCREENS key (frontend/lib/api.ts)
SCREEN_KEY = {"Read the results": "1", "Plan the meeting": "2", "Record what was agreed": "3", "Review and decide": "4",
              "Survey overview": "overview", "Decision History": "history", "Score record": "scores",
              "Track actions": "track", "Dashboard": "metrics"}
SCREEN_NAME = {v: k for k, v in SCREEN_KEY.items()} | {"dashboard": "Dashboard"}


def _button(button: dict | None) -> str | None:
    """The screen key of the "Go to" button, plus "#<anchor>" when it jumps to a place on that page."""
    key = SCREEN_KEY.get((button or {}).get("page", ""))
    return f"{key}#{button['anchor']}" if key and button and button.get("anchor") else key


def ensure_thread_columns(con: sqlite3.Connection) -> None:
    """One conversation per cycle, page and thread (user 2026-11-24): `cycle_id`, `page` (the app path the chat
    belongs to) and `thread` (1, 2, … after New chat). Older rows have none and show as earlier chats."""
    cols = {r[1] for r in con.execute("PRAGMA table_info(chat_turns)")}
    for column, kind in (("cycle_id", "INTEGER"), ("page", "TEXT"), ("thread", "INTEGER")):
        if column not in cols:
            con.execute(f"ALTER TABLE chat_turns ADD COLUMN {column} {kind}")


def chat(con: sqlite3.Connection, team_id: str, message: str, active_screen: str, page: str | None = None,
         thread: int = 1) -> dict:
    ensure_counted_column(con)
    ensure_thread_columns(con)
    cycle = _host_active_cycle(con, team_id)
    where = {"cycle_id": cycle.get("cycle_id"), "page": page, "thread": thread} if page else None
    names = _host_member_names(con, team_id)
    data = _agent_data(team_id)
    tools = ChatTools(data=data, step=cycle.get("step"), search=_host_search(), sql=_host_sql(team_id), rag_k=_setting("RAG_K_CHAT", 3),
                      max_rows=_setting("SQL_MAX_ROWS", 100), max_year=_host_today().year)
    history, earlier = _recent_turns(con, team_id, where)
    ctx = ChatContext(step=cycle.get("step"), page=SCREEN_NAME.get(active_screen, active_screen),
                      cycle_items=_cycle_items(con, cycle), focus_items=_focus_items(cycle),
                      latest_survey_year=tools.latest_year, history=history, earlier_values=earlier)
    deps = ChatDeps(llm=_host_llm(), tools=tools, prompt=_host_prompt(), member_names=names,
                    other_team_names=_other_teams(con, team_id), canary=_canary(),
                    profanity=_host_profanity(), input_refused=_host_input_refused,
                    usage_key=lambda: check_usage(con, team_id),
                    max_tool_calls=_setting("CHAT_MAX_TOOL_CALLS", orchestrator.MAX_TOOL_CALLS))
    started = datetime.now(timezone.utc)
    reply = orchestrator.chat(message, ctx, deps)
    text = reply.text if reply.text is not None else _host_msg(reply.fixed_key)
    if reply.text is not None and tools.handoff:  # SPEC 15.3: the agent the Orchestrator handed to, run by code
        text = f"{text}\n\n{run_handoff(con, team_id, tools.handoff, reply.stored_message, history)}"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    thread_cols = {"cycle_id": cycle.get("cycle_id"), "page": page, "thread": thread} if page else {}
    _insert(con, "chat_turns", {"team_id": team_id, "ts": now, "role": "user", "text": reply.stored_message,
                                "screen": active_screen, "counted": int(reply.counted), **thread_cols})
    _insert(con, "chat_turns", {"team_id": team_id, "ts": now, "role": "assistant", "text": text,
                                "screen": active_screen, "counted": 0, **thread_cols,
                                "values_json": json.dumps([{"field": v.field, "value": str(v.value),
                                                            **({"item": v.item, "name": v.name} if v.item else {})}
                                                           for v in reply.values]) if reply.text else None})
    turn_id = con.execute("SELECT last_insert_rowid()").fetchone()[0]  # the answer's id, for the manager's feedback
    if reply.counted:
        _insert(con, "agent_calls", {
            "ts": now, "team_id": team_id, "agent": orchestrator.AGENT, "mode": orchestrator.MODE,
            "prompt_version": _host_prompt_version(), "deployment": _setting("AZURE_OPENAI_DEPLOYMENT_CHAT", "gpt-5.4"),
            "input_json": json.dumps({"message": reply.stored_message, "screen": active_screen}),
            "tool_calls_json": json.dumps(reply.tool_log), "sql_json": json.dumps(reply.sql_log),
            "retrieved_chunk_ids": json.dumps(reply.chunk_ids),
            "output_json": json.dumps({"text": reply.text, "fixed": reply.fixed_key,
                                       **({"rejected": reply.rejected_text} if reply.rejected_text else {})}),
            "guard_result_json": json.dumps(reply.check_failures),
            "latency_ms": int((datetime.now(timezone.utc) - started).total_seconds() * 1000),
            "tokens_in": reply.tokens_in, "tokens_out": reply.tokens_out})
    return {"reply": text, "ai": reply.text is not None, "turn_id": turn_id,
            "button": _button(reply.button),
            "sources": [{"kind": s["kind"], "label": s["label"],
                         **({"screen": SCREEN_KEY[s["page"]]} if s.get("page") in SCREEN_KEY else {}),
                         **({"excerpt": s["excerpt"]} if s.get("excerpt") else {})}
                        for s in reply.sources] if reply.text else [],
            "table": reply.table if reply.text else None,
            "follow_ups": reply.follow_ups if reply.text else []}


ASSISTANT = {"plan.assistant_unstick": "unstick", "plan.assistant_prep_review": "prep_review",
             "plan.assistant_update": "update"}


def run_handoff(con: sqlite3.Connection, team_id: str, handoff: dict, message: str, history: list[dict]) -> str:
    """Run the agent a chat hand-off names (SPEC 15.3) and return the text to add below the Orchestrator's answer.
    adjust_kit writes a kit draft (code writes it; the step does not move); the assistant only answers."""
    from core import dispatch
    from core.state_machine import active_cycle

    cycle = active_cycle(con, team_id)
    instruction = handoff.get("instruction") or message
    if handoff["target"] == "coach.adjust_kit":
        why = dispatch.adjust_kit(con, cycle, instruction)
        return why or "I made a new draft of the kit. Check it on Plan the meeting before you use it (AI draft)."
    found = dispatch.assistant(con, cycle, ASSISTANT[handoff["target"]], instruction, history)
    if "error" in found:
        return found["error"]
    options = "\n".join(f"• {o}" for o in found["options"])
    return f"{found['text']}\n\nOptions to take back to the team (project-authored, for the team to decide):\n{options}"


def _agent_data(team_id: str) -> AgentData:
    """The session team's agent.db rows. When agent.db is missing or unreadable (not built yet), the tools see an empty
    database and answer "no data"; the chat still runs its input check and never crashes the request."""
    try:
        return AgentData(_host_agent_db_path(), team_id)
    except (sqlite3.Error, FileNotFoundError):
        import tempfile

        empty = Path(tempfile.gettempdir()) / "state_of_the_team_empty_agent.db"
        empty.touch(exist_ok=True)  # a 0-byte file is an empty SQLite database
        return AgentData(empty, team_id)


# ---------------------------------------------------------------- context from the database
def _recent_turns(con: sqlite3.Connection, team_id: str, where: dict | None = None) -> tuple[list[dict], list[Value]]:
    """The last turns sent to the model as history; with `where` (cycle_id, page, thread) only that conversation, so
    another step's talk never steers the answer (user 2026-11-24)."""
    cols = {r[1] for r in con.execute("PRAGMA table_info(chat_turns)")}
    if "values_json" not in cols:
        con.execute("ALTER TABLE chat_turns ADD COLUMN values_json TEXT")
    turns = _setting("CHAT_HISTORY_TURNS", orchestrator.HISTORY_TURNS)
    extra, args = "", []
    if where:
        extra = " AND cycle_id IS ? AND page=? AND thread=?"
        args = [where["cycle_id"], where["page"], where["thread"]]
    rows = con.execute("SELECT role, text, counted, values_json FROM chat_turns WHERE team_id=?" + extra +
                       " AND role IN ('user','assistant') ORDER BY turn_id DESC LIMIT ?", (team_id, *args, 6 * turns)
                       ).fetchall()[::-1]
    # Pairs (manager message, reply). A message that never reached the model (refused or over the limit) is left out
    # with its reply, so a refused injection is never sent later as history (SPEC 9.1).
    pairs = [(rows[i], rows[i + 1]) for i in range(len(rows) - 1)
             if rows[i]["role"] == "user" and rows[i + 1]["role"] == "assistant" and rows[i]["counted"]]
    pairs = pairs[-turns:]
    history = [t for u, a in pairs for t in ({"role": "manager", "text": u["text"]},
                                              {"role": "assistant", "text": a["text"]})]
    earlier = [v for _, a in pairs if a["values_json"] for v in values_from_json(json.loads(a["values_json"]))]
    return history, earlier


def _cycle_items(con: sqlite3.Connection, cycle: dict) -> list[dict]:
    ids = json.loads(cycle.get("linked_items_json") or "[]")
    roles = {}
    try:
        from core.state_machine import current_ranking
        from tools.ranking import RankingResult
        rk = current_ranking(con, cycle["cycle_id"])
        if rk:
            r = RankingResult.model_validate_json(rk["json"])
            roles = {**({r.strength.item_id: "strength"} if r.strength else {}),
                     **{p.item_id: "opportunity" for p in r.opportunities}}
    except Exception:  # pragma: no cover - ranking not available yet
        pass
    short = {}
    if ids:
        try:
            short = {r["item_id"]: r["short_name"] for r in con.execute(
                "SELECT item_id, short_name FROM items WHERE item_id IN (%s)" % ",".join("?" * len(ids)), ids)}
        except sqlite3.Error:
            short = {}
    return [{"item_id": i, "role": roles.get(i), "short_name": short.get(i)} for i in ids]


def _focus_items(cycle: dict) -> list[str]:
    return list(json.loads(cycle.get("focus_item_ids_json") or "[]"))


def _other_teams(con: sqlite3.Connection, team_id: str) -> list[str]:
    return [r[0] for r in con.execute("SELECT team_name FROM teams WHERE team_id != ?", (team_id,))]


def _insert(con: sqlite3.Connection, table: str, row: dict[str, Any]) -> None:
    """Insert only the columns the host table has (Part B may differ between builds)."""
    cols = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
    data = {k: v for k, v in row.items() if k in cols}
    if data:
        con.execute(f"INSERT INTO {table} ({','.join(data)}) VALUES ({','.join('?' * len(data))})", list(data.values()))


# ---------------------------------------------------------------- host adapters (one place to fix names)
def _setting(name: str, default: Any) -> Any:
    import config
    return getattr(config, name, default)


_RUNTIME_CANARY: list[str] = []


def _canary() -> str:
    """SPEC 2.4: a random string generated at each back-end start-up, never logged or stored."""
    value = _setting("CANARY", "")
    if value:
        return value
    if not _RUNTIME_CANARY:
        import secrets
        _RUNTIME_CANARY.append("cnry-" + secrets.token_hex(6))
    return _RUNTIME_CANARY[0]


def _host_today():
    from core import clock
    return clock.today()


def _host_active_cycle(con: sqlite3.Connection, team_id: str) -> dict:
    from core.state_machine import active_cycle
    return dict(active_cycle(con, team_id))


def _host_member_names(con: sqlite3.Connection, team_id: str) -> list[str]:
    from core.team_members import all_names
    return list(all_names(con, team_id))


def _host_agent_db_path() -> Path:
    for name in ("AGENT_DB", "AGENT_DB_PATH"):
        value = _setting(name, None)
        if value:
            return Path(value)
    here = Path(__file__).resolve().parents[2]  # repository root
    for candidate in (here / "4_databases" / "agent.db", here / "data" / "agent.db"):
        if candidate.exists():
            return candidate
    raise FileNotFoundError("agent.db not found; set config.AGENT_DB")


def _host_search():
    """`search_gallup_docs` uses rag.qa_service.retrieve_evidence (search() plus the hierarchy query); the SPEC 11
    item fallback lives in rag.retriever.search. Returns None when the rag package is missing (no passages)."""
    try:
        from rag.qa_service import retrieve_evidence
    except ImportError:  # pragma: no cover
        return None

    def search_docs(query, item_id=None, level=None, doc=None, k=3):
        return retrieve_evidence(query, k=k, item_id=item_id, level=level, doc=doc)
    return search_docs


def _host_sql(team_id: str):
    from core import clock
    path = _setting("SQL_TOOL_PATH", None) or Path(__file__).resolve().parents[2] / "5_app_integration" / "sql_tool.py"
    if not Path(path).exists():
        return None  # sql_sandbox answers "sandbox unavailable"
    return sql_tool_adapter(_host_agent_db_path(), team_id, clock.today().isoformat(), path)


_CHAT_LLM_OVERRIDE: list = []


def set_chat_llm(llm) -> None:
    """Tests and demo fake mode: use this ChatLLM (e.g. llm.chat_client.FakeChatLLM); None restores Azure."""
    _CHAT_LLM_OVERRIDE[:] = [llm] if llm is not None else []


def _host_llm():
    if _CHAT_LLM_OVERRIDE:
        return _CHAT_LLM_OVERRIDE[0]
    if _setting("LLM_MODE", "azure") == "fake":  # offline demo: canned answers, never the network
        from llm.fake_responses import OfflineDemoChat
        return OfflineDemoChat()
    from llm.chat_client import AzureChatLLM, ModelUnavailable
    try:
        return AzureChatLLM()
    except ModelUnavailable:  # no key -> MODEL_UNAVAILABLE; the rest of the app keeps working
        return None


def _host_prompt() -> str:
    from llm.prompt_loader import load_prompt
    _, text = load_prompt("orchestrator", "chat")
    return text.replace("{{CANARY}}", _canary())


def _host_prompt_version() -> str:
    from llm.prompt_loader import load_prompt
    return str(load_prompt("orchestrator", "chat")[0])


def _host_input_refused(text: str) -> bool:
    """guard/input.py validate_input(text, "chat") (SPEC 9.1). Accepts the shapes the host may return:
    an object with `.ok`, a message key (refused) or None (accepted)."""
    from guard.input import validate_input
    result = validate_input(text, "chat")
    if result is None or result is True:
        return False
    if hasattr(result, "ok"):
        return not result.ok
    return bool(result)


def _host_profanity() -> list[str]:
    try:
        from guard.wordlists import team_list
        return list(team_list("profanity_en"))
    except ImportError:  # pragma: no cover
        return []


def _host_msg(key: str | None) -> str:
    from core.messages import msg
    return msg(key or "MODEL_UNAVAILABLE")
