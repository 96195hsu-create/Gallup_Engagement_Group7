"""FastAPI backend for the Next.js UI.

Run:  uv run uvicorn api.main:app --reload --port 8000

Buttons call POST /api/teams/{team_id}/actions/{action}; only these change data (SPEC 5.2).
Chat goes through core/chat_service.py and agents/orchestrator.py. Model output never changes the step.
"""

from __future__ import annotations

import re
from contextlib import asynccontextmanager
from datetime import date, timedelta
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel, Field, StringConstraints

import config
from api import views
from core import chat_service, clock, team_input
from core.db import connect, transaction
from core.messages import msg
from core.state_machine import ACTIONS, ActionResult, NotBuilt, active_cycle, run_action
from tools.reminders import schedule as schedule_reminders

@asynccontextmanager
async def _startup(_app):
    from rag.ingest import ensure_index
    ensure_index()  # ENV-03: build the git-ignored passage index from the PDFs when it is missing
    yield


app = FastAPI(title="EnvolAI API", description="Synthetic demo data only.", lifespan=_startup)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_methods=["*"], allow_headers=["*"])


def _team(con, team_id: str) -> None:
    if not con.execute("SELECT 1 FROM teams WHERE team_id=?", (team_id,)).fetchone():
        raise HTTPException(404, "Unknown team")


@app.get("/api/health")
def health() -> dict:
    """Task 03 A10: the deployment name, whether a key is present and MIN_N. Never the key or the endpoint hostname."""
    from rag.retriever import load_chunks

    return {"ok": True, "synthetic": True, "llm": config.LLM_MODE, "deployment": config.AZURE_OPENAI_DEPLOYMENT_CHAT,
            "key_present": config.api_key() is not None, "min_n": config.MIN_N,
            "gallup_passages": len(load_chunks())}  # 0: the kit has no Gallup guidance (ENV-03, README Setup 2)


@app.get("/api/messages")
def messages() -> dict:
    """SPEC 6.3 fixed messages (with the Demo Profile changes), so the UI shows them word for word."""
    from core.messages import MESSAGES, REQUIREMENTS, SCREEN_NAMES

    return {"messages": MESSAGES, "screen_names": SCREEN_NAMES,
            "requirements": {k: v[0] for k, v in REQUIREMENTS.items()},
            "min_n": config.MIN_N, "line_max_items": config.LINE_MAX_ITEMS, "max_charts": config.MAX_CHARTS}  # the UI reads the threshold from here, never a literal (task 03 A1)


# ---------------------------------------------------------------- sign-in (core/access.py)
PUBLIC_TEAM_PAGES = re.compile(r"^/api/teams/[^/]+/(?:form|check)$")  # team members' links: no sign-in
PUBLIC = {"/api/health", "/api/messages", "/api/accounts", "/api/login", "/api/logout", "/api/me"}


def _may_see(account: str | None, team_id: str) -> bool:
    """Runs in a worker thread: a database wait here must not stop the whole server."""
    from core import access

    with connect() as con:
        return access.may_see(con, account, team_id)


@app.middleware("http")
async def require_login(request: Request, call_next):
    """Every team API needs a signed-in manager who may see that team (judges' feedback)."""
    from core import access

    path = request.url.path
    request.state.account = access.account_of(request.cookies.get(access.COOKIE))
    if not config.REQUIRE_LOGIN or not path.startswith("/api/") or path in PUBLIC or PUBLIC_TEAM_PAGES.match(path):
        return await call_next(request)
    if path == "/api/demo/today" and request.method == "GET":
        return await call_next(request)
    if request.state.account is None:
        return JSONResponse({"detail": "Sign in first"}, status_code=401)
    team = re.match(r"^/api/teams/([^/]+)", path)
    if team and not await run_in_threadpool(_may_see, request.state.account, team.group(1)):
        return JSONResponse({"detail": "Not your team"}, status_code=403)
    if path == "/api/demo/today" and request.state.account != access.DEMO:
        return JSONResponse({"detail": "Only the demo presenter moves the demo date"}, status_code=403)
    return await call_next(request)


@app.get("/api/accounts")
def accounts() -> list[dict]:
    """The demo accounts to sign in with (no passwords)."""
    from core import access

    with connect() as con:
        return [{"account_id": a["account_id"], "name": a["name"]} for a in access.accounts(con)]


class Login(BaseModel):
    account_id: str


@app.post("/api/login")
def login(body: Login, response: Response) -> dict:
    from core import access

    with connect() as con:
        if body.account_id not in {a["account_id"] for a in access.accounts(con)}:
            raise HTTPException(404, "Unknown account")
    response.set_cookie(access.COOKIE, access.token(body.account_id), max_age=config.SESSION_DAYS * 86400, httponly=True,
                        samesite="lax")
    return {"ok": True}


@app.post("/api/logout")
def logout(response: Response) -> dict:
    from core import access

    response.delete_cookie(access.COOKIE)
    return {"ok": True}


@app.get("/api/me")
def me(request: Request) -> dict:
    from core import access

    account = access.account_of(request.cookies.get(access.COOKIE))
    with connect() as con:
        match = next((a for a in access.accounts(con) if a["account_id"] == account), None)
    return {"signed_in": match is not None, "login_required": config.REQUIRE_LOGIN,
            "account": {"account_id": match["account_id"], "name": match["name"]} if match else None}


@app.get("/api/teams")
def teams(request: Request) -> list[dict]:
    """The teams this manager may see (every team for the demo presenter, or when sign-in is off)."""
    from core import access

    with connect() as con:
        allowed = access.allowed_teams(con, request.state.account) if config.REQUIRE_LOGIN else None
        return [t for t in views.team_list(con) if allowed is None or t["team_id"] in allowed]


_reminders_on: date | None = None  # the date the reminders were last regenerated for


def _regenerate_reminders(con) -> None:
    """SPEC 4.15: reminders are regenerated on every today() change, also when the real date moves on."""
    global _reminders_on
    if _reminders_on == clock.today():
        return
    with transaction(con):
        for row in con.execute("SELECT cycle_id FROM cycles WHERE status='active'").fetchall():
            schedule_reminders(con, row["cycle_id"])
    _reminders_on = clock.today()


@app.get("/api/teams/{team_id}/state")
def team_state(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        _regenerate_reminders(con)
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


@app.get("/api/teams/{team_id}/invite")
def team_invite(team_id: str, date: str | None = None, start_time: str | None = None) -> dict:
    """Step 3 (optional): the invitation draft, what was sent from the manager's email app, and the recorded replies."""
    with connect() as con:
        _team(con, team_id)
        return team_input.invite_view(con, active_cycle(con, team_id), date, start_time)


@app.get("/api/teams/{team_id}/input")
def team_input_view(team_id: str) -> dict:
    """Step 4 (optional): the form's state; votes and questions only from FORM_MIN_N responses on."""
    with connect() as con:
        _team(con, team_id)
        return team_input.form_view(con, active_cycle(con, team_id))


def _linked_cycle(con, team_id: str, cycle: int | None):
    """The cycle a team member's link names (SPEC 15.1: a team may have several active cycles), else the manager's."""
    from core.state_machine import active_cycles

    return next((c for c in active_cycles(con, team_id) if c["cycle_id"] == cycle), None) or active_cycle(con, team_id)


@app.get("/api/teams/{team_id}/form")
def team_form(team_id: str, cycle: int | None = None) -> dict:
    """The team's anonymous form (what a team member sees): the topics and whether it is open. Never any answers."""
    with connect() as con:
        _team(con, team_id)
        view = team_input.form_view(con, _linked_cycle(con, team_id, cycle))
        team = con.execute("SELECT team_name FROM teams WHERE team_id=?", (team_id,)).fetchone()["team_name"]
        return {"team_name": team, "open": bool(view["form"] and view["form"]["open"]),
                "closes_at": view["form"]["closes_at"] if view["form"] else None, "options": view["options"],
                "max_questions": team_input.MAX_QUESTIONS_PER_RESPONSE, "min_n": config.FORM_MIN_N}


class FormAnswer(BaseModel):
    vote: str | None = None
    questions: list[str] = []


@app.post("/api/teams/{team_id}/form")
def team_form_answer(team_id: str, body: FormAnswer, cycle: int | None = None) -> dict:
    """One anonymous answer. Stores no identity, time or order (SPEC 15.2)."""
    with connect() as con:
        _team(con, team_id)
        error = team_input.submit_response(con, _linked_cycle(con, team_id, cycle), body.vote, body.questions)
        return {"ok": error is None, "message": error}


class NotesText(BaseModel):
    notes: str


@app.post("/api/teams/{team_id}/notes/pointers")
def notes_pointers(team_id: str, body: NotesText) -> dict:
    """Words in the notes that may point to one person (core/identifying.py), shown before the notes go to the model.
    Nothing is saved or sent."""
    from core.identifying import pointers_in

    with connect() as con:
        _team(con, team_id)
    return {"pointers": pointers_in(body.notes)}


@app.get("/api/teams/{team_id}/calendar.ics")
def team_calendar(team_id: str) -> Response:
    """This cycle's plan as a calendar file for Outlook or Google Calendar (judges' feedback: workflow integration).
    No account is connected; no owner names, no survey numbers."""
    from core import calendar_export

    with connect() as con:
        _team(con, team_id)
        team = con.execute("SELECT team_name FROM teams WHERE team_id=?", (team_id,)).fetchone()["team_name"]
        body = calendar_export.ics(con, active_cycle(con, team_id), team)
    return Response(body, media_type="text/calendar",
                    headers={"Content-Disposition": f'attachment; filename="envolai-{team_id}.ics"'})


@app.get("/api/teams/{team_id}/remind.ics")
def team_reminder(team_id: str, on: date) -> Response:
    """"Remind me" on Home: one calendar event on the chosen day, with a link back to the step the cycle waits on."""
    from core import calendar_export

    if on <= clock.today():
        raise HTTPException(422, "Choose a day after today.")
    with connect() as con:
        _team(con, team_id)
        team = con.execute("SELECT team_name FROM teams WHERE team_id=?", (team_id,)).fetchone()["team_name"]
        body = calendar_export.remind_ics(active_cycle(con, team_id), team, on)
    return Response(body, media_type="text/calendar",
                    headers={"Content-Disposition": f'attachment; filename="envolai-reminder-{on}.ics"'})


@app.get("/api/metrics")
def metrics(request: Request) -> dict:
    """SPEC 15.3 Metrics page: product success measures across teams (counts only, no team names), for the demo
    presenter account; a manager account sees only their own team (core/access.py)."""
    from core import access
    from tools.product_kpis import compute_product_kpis

    if request.state.account != access.DEMO:
        raise HTTPException(403, "Only the demo presenter account sees measures across teams.")
    with connect() as con:
        return compute_product_kpis(con)


@app.get("/api/monitor")
def monitor(request: Request, days: int = 1) -> dict:
    """How the AI is answering now, with alerts, and what becomes of its suggestions (OPEN_ITEMS #110): counts only, no
    team, no text; the demo presenter account only. Never calls the model."""
    from core import access
    from tools.ai_monitor import PERIODS, compute_ai_monitor
    from tools.ai_reliance import compute_ai_reliance

    if request.state.account != access.DEMO:
        raise HTTPException(403, "Only the demo presenter account sees measures across teams.")
    if days not in PERIODS:
        raise HTTPException(422, "Choose 1, 7 or 30 days.")
    with connect() as con:
        return {"health": compute_ai_monitor(con, days), "reliance": compute_ai_reliance(con)}


@app.get("/api/teams/{team_id}/invite.ics")
def team_invite_calendar(team_id: str) -> Response:
    """The sent invitation as a calendar event the manager opens in Outlook or Google Calendar and sends to the team
    from there. The app sends nothing itself (user decision 2026-11-16)."""
    from core import calendar_export

    with connect() as con:
        _team(con, team_id)
        team = con.execute("SELECT team_name FROM teams WHERE team_id=?", (team_id,)).fetchone()["team_name"]
        body = calendar_export.meeting_ics(con, active_cycle(con, team_id), team)
    if body is None:
        raise HTTPException(404, "Send the invitation first.")
    return Response(body, media_type="text/calendar",
                    headers={"Content-Disposition": f'attachment; filename="team-conversation-{team_id}.ics"'})


@app.get("/api/teams/{team_id}/plan-message")
def team_plan_message(team_id: str) -> dict:
    """This cycle's plan as a short message to paste into Teams or Slack."""
    from core import calendar_export

    with connect() as con:
        _team(con, team_id)
        team = con.execute("SELECT team_name FROM teams WHERE team_id=?", (team_id,)).fetchone()["team_name"]
        return {"text": calendar_export.message(con, active_cycle(con, team_id), team)}


@app.get("/api/teams/{team_id}/check")
def team_check_page(team_id: str, cycle: int | None = None) -> dict:
    """The team check (what a team member sees): the open commitments. Never any answers."""
    from core import team_check

    with connect() as con:
        _team(con, team_id)
        team = con.execute("SELECT team_name FROM teams WHERE team_id=?", (team_id,)).fetchone()["team_name"]
        return {"team_name": team, **team_check.public_view(con, _linked_cycle(con, team_id, cycle))}


class CheckAnswer(BaseModel):
    answers: dict[str, int | str] = {}  # did_we_do_it / did_it_help: 1 to 5 (OPEN_ITEMS #109)


@app.post("/api/teams/{team_id}/check")
def team_check_answer(team_id: str, body: CheckAnswer, cycle: int | None = None) -> dict:
    """One anonymous answer to the team survey: counts only, no identity, time or order."""
    from core import team_check

    with connect() as con:
        _team(con, team_id)
        error = team_check.submit(con, _linked_cycle(con, team_id, cycle), body.answers)
        return {"ok": error is None, "message": error}


@app.get("/api/teams/{team_id}/carryovers")
def team_carryovers(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        return views.carryovers(con, team_id)


@app.get("/api/teams/{team_id}/kit")
def team_kit(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        return views.kit(con, team_id)


@app.get("/api/teams/{team_id}/meeting")
def team_meeting(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        return views.meeting(con, team_id)


@app.get("/api/teams/{team_id}/track")
def team_track(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        return views.track(con, team_id)


@app.get("/api/teams/{team_id}/checkin")
def team_checkin(team_id: str) -> dict:
    from core import checkin

    with connect() as con:
        _team(con, team_id)
        return checkin.view(con, active_cycle(con, team_id))


@app.get("/api/teams/{team_id}/checkin.ics")
def team_checkin_calendar(team_id: str) -> Response:
    """The planned check-in for the manager's calendar (and, from there, the team's); the app sends nothing."""
    from core import checkin

    with connect() as con:
        _team(con, team_id)
        team = con.execute("SELECT team_name FROM teams WHERE team_id=?", (team_id,)).fetchone()["team_name"]
        body = checkin.ics(con, active_cycle(con, team_id), team)
    if body is None:
        raise HTTPException(404, "Plan the check-in first.")
    return Response(body, media_type="text/calendar",
                    headers={"Content-Disposition": f'attachment; filename="check-in-{team_id}.ics"'})


@app.get("/api/teams/{team_id}/review")
def team_review(team_id: str) -> dict:
    with connect() as con:
        _team(con, team_id)
        return views.review(con, team_id)


def _result(r: ActionResult) -> dict:
    return {"ok": r.ok, "message": r.message, "go_to_screen": r.go_to_screen, "step": r.step}


SAMPLE_ACTIONS = {"add_sample_responses", "add_sample_check_answers"}


@app.post("/api/teams/{team_id}/actions/{action}")
def action(team_id: str, action: str, request: Request, body: dict | None = None) -> dict:
    """Buttons only (SPEC 5.2). Body carries the widget values the action needs."""
    from core import access

    if action not in ACTIONS:
        raise HTTPException(404, "Unknown action")
    if action in SAMPLE_ACTIONS and config.REQUIRE_LOGIN and request.state.account != access.DEMO:
        # made-up answers stand in for a team only in a demo; a manager's team answers by its links
        raise HTTPException(403, "Only the demo presenter account adds sample answers.")
    with connect() as con:
        _team(con, team_id)
        try:
            return _result(run_action(con, team_id, action, body or {}))
        except NotBuilt:
            # only `use_new_survey`, which no button calls: its step checks passed but it has no body
            return {"ok": False, "not_built": True, "message": msg("NOT_BUILT"), "go_to_screen": None, "step": None}


@app.post("/api/teams/{team_id}/plan-check")
def plan_check(team_id: str, body: dict | None = None) -> dict:
    """#78: the plan check (SPEC 4.11) of the rows on step 5 as the manager edits them, so the screen shows every
    warning, thresholds included (AGENTS rule 1: the front end computes no threshold). Writes nothing."""
    from core.state_machine import _plan_payload

    body = dict(body or {})
    if body.get("meeting_date") and not body.get("first_review_date"):  # the default Confirm would use (SPEC 5.2)
        body["first_review_date"] = (date.fromisoformat(body["meeting_date"])
                                     + timedelta(days=config.REVIEW_DEFAULT_DAYS)).isoformat()
    with connect() as con:
        _team(con, team_id)
        return _plan_payload(con, active_cycle(con, team_id), body)


class Feedback(BaseModel):
    kind: str
    rating: int
    ref_id: int | None = None
    note: str | None = None


@app.post("/api/teams/{team_id}/feedback")
def feedback(team_id: str, body: Feedback) -> dict:
    """Good, Fine or Bad on a chat answer or an AI draft (core/feedback.py). Changes no draft, record or step."""
    from core import feedback as fb

    with connect() as con:
        _team(con, team_id)
        ok, key = fb.save(con, team_id, body.kind, body.rating, body.ref_id, body.note)
    return {"ok": ok, "message": msg("FEEDBACK_SAVED" if ok else key)}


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


@app.post("/api/teams/{team_id}/cycles/{cycle_id}/select")
def choose_cycle(team_id: str, cycle_id: int) -> dict:
    """SPEC 15.1 cycle switcher: which active cycle the pages and actions work on. It changes no cycle's state."""
    from core.state_machine import select_cycle

    with connect() as con:
        _team(con, team_id)
        if not select_cycle(con, team_id, cycle_id):
            raise HTTPException(404, "Not an active cycle of this team")
    return {"ok": True}


class CycleName(BaseModel):
    name: str


@app.put("/api/teams/{team_id}/cycles/{cycle_id}/name")
def rename_cycle(team_id: str, cycle_id: int, body: CycleName) -> dict:
    """The manager names a cycle; an empty name goes back to the one code builds (core/cycle_names.py)."""
    from core import cycle_names

    with connect() as con:
        _team(con, team_id)
        try:
            cycle_names.rename(con, team_id, cycle_id, body.name)
        except LookupError:
            raise HTTPException(404, "Unknown cycle")
        row = con.execute("SELECT * FROM cycles WHERE cycle_id=?", (cycle_id,)).fetchone()
        return {"name": row["name"], "label": cycle_names.label(con, row)}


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
    # an empty or too long message never reaches the model (OPEN_ITEMS #103); the Ask box allows neither
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=config.CHAT_MAX_CHARS)]
    active_screen: Literal["dashboard", "1", "2", "3", "4", "scores", "history", "overview", "track"] = "1"
    # the conversation this message belongs to (user 2026-11-24): the app page it was started on, and which thread
    page: Literal["/", "/overview", "/results", "/kit", "/invite", "/input", "/meeting", "/track", "/review", "/scores", "/history"] | None = None
    thread: int = Field(1, ge=1, le=999)


@app.post("/api/teams/{team_id}/chat")
def chat(team_id: str, body: ChatBody) -> dict:
    with connect() as con:
        _team(con, team_id)
        # Orchestrator chat (task 04, core/chat_service.py): `ai` = model text that passed the chat output check
        # ("AI-generated"); fixed messages are not. `button` = one "Go to" page; chat never changes the page itself.
        # `sources` are built by code (SPEC 6.2); `table` only when the model asked for one (labelled, display rounding).
        return chat_service.chat(con, team_id, body.message, body.active_screen, body.page, body.thread)


@app.get("/api/teams/{team_id}/chat")
def chat_history(team_id: str) -> list[dict]:
    """Every turn of the team with the conversation it belongs to; turns of other cycles come back with their
    cycle_id so the panel can show this cycle's conversations and keep the rest under Earlier."""
    with connect() as con:
        chat_service.ensure_thread_columns(con)
        return [dict(r) for r in con.execute(
            "SELECT turn_id, role, text, ts, cycle_id, page, thread FROM chat_turns WHERE team_id=? ORDER BY turn_id", (team_id,))]


class DemoDate(BaseModel):
    date: str


@app.get("/api/demo/today")
def demo_today() -> dict:
    return {"demo_mode": config.DEMO_MODE, "today": clock.today().isoformat()}


@app.post("/api/demo/today")
def set_demo_today(body: DemoDate) -> dict:
    """SPEC 2.3: the demo date can only move forward."""
    try:
        today = clock.set_demo_today(date.fromisoformat(body.date))
    except ValueError:
        raise HTTPException(400, "The demo date can only move forward.")
    with connect() as con:
        _regenerate_reminders(con)
    return {"today": today.isoformat()}

