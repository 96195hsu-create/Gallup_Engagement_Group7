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
from core import clock, router
from core.db import connect
from core.messages import msg
from core.state_machine import ACTIONS, ActionResult, NotBuilt, run_action
from llm.client import get_llm

app = FastAPI(title="State of the Team Agent API", description="Synthetic demo data only.")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])


def _team(con, team_id: str) -> None:
    if not con.execute("SELECT 1 FROM teams WHERE team_id=?", (team_id,)).fetchone():
        raise HTTPException(404, "Unknown team")


@app.get("/api/health")
def health() -> dict:
    llm = get_llm()
    return {"ok": True, "synthetic": True, "demo_today": clock.today().isoformat(),
            "llm": "none" if llm is None else ("fake" if config.LLM_MODE == "fake" else "azure"),
            "deployment": getattr(llm, "deployment", None)}


@app.get("/api/messages")
def messages() -> dict:
    """SPEC 6.3 fixed messages (with the Demo Profile changes), so the UI shows them word for word."""
    from core.messages import MESSAGES, REQUIREMENTS, SCREEN_NAMES

    return {"messages": MESSAGES, "screen_names": SCREEN_NAMES,
            "requirements": {k: v[0] for k, v in REQUIREMENTS.items()}}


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


class ChatBody(BaseModel):
    message: str
    active_screen: Literal["dashboard", "1", "2", "3", "4", "scores", "history"] = "1"


@app.post("/api/teams/{team_id}/chat")
def chat(team_id: str, body: ChatBody) -> dict:
    with connect() as con:
        _team(con, team_id)
        out = router.chat(con, team_id, body.message.strip(), body.active_screen)
        return {"reply": out["reply"], "button": out.get("button"), "navigate": out.get("navigate")}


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


@app.post("/api/demo/reset")
def reset_demo() -> dict:
    """Rebuild app.db from Dataset/ (clears cycles, drafts, records and chat)."""
    from data.build_app_db import build

    return {"ok": True, "summary": build()}
