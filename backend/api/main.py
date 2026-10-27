"""FastAPI backend for the Next.js UI.

Run:  uv run uvicorn api.main:app --reload --port 8000

Buttons call POST /api/teams/{team_id}/actions/{action}; only these change data (SPEC 5.2).
Chat goes through the LangGraph flow (agents/graph.py). Model output never changes the step.
"""

from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import config
from api import views
from core import chat_service, clock
from core.db import connect
from core.messages import msg
from core.state_machine import ACTIONS, ActionResult, NotBuilt, run_action

app = FastAPI(title="State of the Team Agent API", description="Synthetic demo data only.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])


def _team(con, team_id: str) -> None:
    if not con.execute("SELECT 1 FROM teams WHERE team_id=?", (team_id,)).fetchone():
        raise HTTPException(404, "Unknown team")


@app.get("/api/health")
def health() -> dict:
    """Task 03 A10: the deployment name, whether a key is present and MIN_N. Never the key or the endpoint hostname."""
    return {"ok": True, "synthetic": True, "llm": config.LLM_MODE, "deployment": config.AZURE_OPENAI_DEPLOYMENT_CHAT,
            "key_present": config.api_key() is not None, "min_n": config.MIN_N}


@app.get("/api/messages")
def messages() -> dict:
    """SPEC 6.3 fixed messages (with the Demo Profile changes), so the UI shows them word for word."""
    from core.messages import MESSAGES, REQUIREMENTS, SCREEN_NAMES

    return {"messages": MESSAGES, "screen_names": SCREEN_NAMES,
            "requirements": {k: v[0] for k, v in REQUIREMENTS.items()},
            "min_n": config.MIN_N, "line_max_items": config.LINE_MAX_ITEMS, "max_charts": config.MAX_CHARTS}  # the UI reads the threshold from here, never a literal (task 03 A1)


@app.get("/api/teams")
def teams() -> list[dict]:
    with connect() as con:
        return views.team_list(con)


@app.get("/api/teams/{team_id}/state")
def team_state(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        return views.state(con, team_id)


@app.get("/api/teams/{team_id}/results")
def team_results(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        return views.results(con, team_id)


@app.get("/api/teams/{team_id}/scores")
def team_scores(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        return views.scores(con, team_id)


@app.get("/api/teams/{team_id}/history")
def team_history(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        return views.history(con, team_id)


def _result(r: ActionResult) -> dict:
    return {"ok": r.ok, "message": r.message, "go_to_screen": r.go_to_screen, "step": r.step}


@app.post("/api/teams/{team_id}/actions/{action}")
def action(team_id: str, action: str, body: dict | None = None) -> dict:
    """Buttons only (SPEC 5.2). Body carries the widget values the action needs."""
    if action not in ACTIONS:
        raise HTTPException(404, "Unknown action")
    with connect() as con:
        _team(con, team_id)
        try:
            return _result(run_action(con, team_id, action, body or {}))
        except NotBuilt:
            # Skeleton only: the step checks passed but the action body is not built yet.
            return {"ok": False, "not_built": True, "message": msg("NOT_BUILT"), "go_to_screen": None, "step": None}


class FavoriteView(BaseModel):
    items: list[str]
    charts: list[str] = []


@app.get("/api/teams/{team_id}/view")
def get_view(team_id: str) -> dict:
    """The team's Favorite view, or null for the Default view (SPEC 6.4, task 03 A5)."""
    from core import view_prefs

    with connect() as con:
        _team(con, team_id)
        return {"favorite": view_prefs.get(con, team_id)}


@app.put("/api/teams/{team_id}/view")
def save_view(team_id: str, body: FavoriteView) -> dict:
    """Called only after the manager clicks Save in the CONFIRM_SAVE_FAVORITE dialog."""
    from core import view_prefs

    with connect() as con:
        _team(con, team_id)
        try:
            return {"favorite": view_prefs.save(con, team_id, body.items, body.charts)}
        except ValueError:
            raise HTTPException(400, "Unknown item or chart")


@app.delete("/api/teams/{team_id}/view")
def reset_view(team_id: str) -> dict:
    """Called only after the manager clicks Reset in the CONFIRM_RESET_FAVORITE dialog."""
    from core import view_prefs

    with connect() as con:
        _team(con, team_id)
        view_prefs.reset(con, team_id)
        return {"favorite": None}


class TeamList(BaseModel):
    names: list[str]


@app.get("/api/teams/{team_id}/members")
def get_members(team_id: str) -> dict:
    """The team member list for the owner select (task 03 A9). Names never go to a model or to agent.db."""
    from core import team_members

    with connect() as con:
        _team(con, team_id)
        return {"members": team_members.members(con, team_id)}


@app.put("/api/teams/{team_id}/members")
def save_members(team_id: str, body: TeamList) -> dict:
    """"Edit team list": the manager sets the members' names (the manager stays first)."""
    from core import team_members

    with connect() as con:
        _team(con, team_id)
        try:
            return {"members": team_members.save(con, team_id, body.names), "message": None}
        except ValueError:
            return {"members": team_members.members(con, team_id),
                    "message": msg("MISSING_PREREQ", requirement="enter a name")}


class NotesFile(BaseModel):
    filename: str
    data_base64: str


@app.post("/api/teams/{team_id}/notes/extract")
def extract_notes_file(team_id: str, body: NotesFile) -> dict:
    """Task 03 A4: text from an uploaded .txt or .pdf for the notes box (.docx: UPLOAD_DOCX_PENDING). Saves nothing."""
    import base64
    import binascii

    from core.notes_file import MAX_BYTES, extract_text

    with connect() as con:
        _team(con, team_id)
    if len(body.data_base64) > (MAX_BYTES * 4) // 3 + 8:  # larger than 2 MB once decoded
        return {"text": None, "message": msg("UPLOAD_UNSUPPORTED")}
    try:
        data = base64.b64decode(body.data_base64, validate=True)
    except (binascii.Error, ValueError):
        return {"text": None, "message": msg("UPLOAD_UNSUPPORTED")}
    text, error = extract_text(body.filename, data)
    return {"text": text, "message": msg(error) if error else None}


class ChatBody(BaseModel):
    message: str
    active_screen: Literal["dashboard", "1", "2", "3", "4", "scores", "history", "overview", "track"] = "1"


@app.post("/api/teams/{team_id}/chat")
def chat(team_id: str, body: ChatBody) -> dict:
    with connect() as con:
        _team(con, team_id)
        # Orchestrator chat (task 04, core/chat_service.py): `ai` = model text that passed the chat output check
        # ("AI-generated"); fixed messages are not. `button` = one "Go to" page; chat never changes the page itself.
        # `sources` are built by code (SPEC 6.2); `table` only when the model asked for one (labelled, display rounding).
        return chat_service.chat(con, team_id, body.message.strip(), body.active_screen)


@app.get("/api/teams/{team_id}/chat")
def chat_history(team_id: str) -> list[dict]:
    with connect() as con:
        return [dict(r) for r in con.execute(
            "SELECT role, text, ts FROM chat_turns WHERE team_id=? ORDER BY turn_id", (team_id,))]


class DemoDate(BaseModel):
    date: str


@app.get("/api/demo/today")
def demo_today() -> dict:
    return {"demo_mode": config.DEMO_MODE, "today": clock.today().isoformat()}


@app.post("/api/demo/today")
def set_demo_today(body: DemoDate) -> dict:
    """SPEC 2.3: the demo date can only move forward."""
    from datetime import date

    try:
        return {"today": clock.set_demo_today(date.fromisoformat(body.date)).isoformat()}
    except ValueError:
        raise HTTPException(400, "The demo date can only move forward.")

