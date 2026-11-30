"""Sign-in (judges' feedback, 2026-11-16): a manager sees only their own team; the demo presenter sees every team;
team members' links (form, team check) need no sign-in. Demo accounts, no passwords."""

import pytest
from fastapi.testclient import TestClient

import config
from api.main import app


@pytest.fixture
def signed(monkeypatch, app_db):
    monkeypatch.setattr(config, "REQUIRE_LOGIN", True)
    return TestClient(app)


def test_nothing_about_a_team_without_signing_in(signed):
    assert signed.get("/api/teams/T006/state").status_code == 401
    assert signed.get("/api/teams").status_code == 401
    assert signed.get("/api/me").json()["signed_in"] is False
    assert signed.get("/api/teams/T006/form").status_code == 200  # team members' links stay open
    assert signed.get("/api/teams/T006/check").status_code == 200


def test_a_manager_sees_only_their_team(signed):
    assert signed.post("/api/login", json={"account_id": "m-T006"}).json()["ok"]
    assert [t["team_id"] for t in signed.get("/api/teams").json()] == ["T006"]
    assert signed.get("/api/teams/T006/state").status_code == 200
    assert signed.get("/api/teams/T001/state").status_code == 403
    assert signed.post("/api/teams/T001/actions/set_goal", json={"metric_id": "turnover_rate"}).status_code == 403
    assert signed.post("/api/demo/today", json={"date": "2026-12-01"}).status_code == 403
    assert signed.get("/api/me").json()["account"]["name"].startswith("Manager of ")


def test_the_demo_presenter_sees_every_team_and_signing_out_ends_it(signed):
    signed.post("/api/login", json={"account_id": "demo"})
    assert len(signed.get("/api/teams").json()) > 30
    assert signed.get("/api/teams/T001/state").status_code == 200
    signed.post("/api/logout")
    assert signed.get("/api/teams/T001/state").status_code == 401


def test_an_edited_cookie_or_unknown_account_gets_nothing(signed):
    from core import access

    assert signed.post("/api/login", json={"account_id": "m-T999"}).status_code == 404
    signed.cookies.set(access.COOKIE, "demo.forged")
    assert signed.get("/api/teams").status_code == 401


def test_the_team_check_never_runs_on_the_servers_main_loop(signed, monkeypatch):
    """The check reads the database, which can wait up to 30 s for a lock; on the main loop that wait froze every page."""
    import asyncio

    from core import access

    seen = []
    real = access.may_see

    def recording(con, account_id, team_id):
        try:
            asyncio.get_running_loop()
            seen.append("main loop")
        except RuntimeError:
            seen.append("worker thread")
        return real(con, account_id, team_id)

    monkeypatch.setattr(access, "may_see", recording)
    signed.post("/api/login", json={"account_id": "m-T006"})
    assert signed.get("/api/teams/T006/state").status_code == 200
    assert seen == ["worker thread"]


def test_the_session_key_survives_a_restart(tmp_path, monkeypatch):
    """A restart signs no one out: the key is made once and kept in a git-ignored file only this user can read."""
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    monkeypatch.delenv("SESSION_SECRET", raising=False)
    first = config._session_secret()
    assert config._session_secret() == first and len(first) == 64
    assert oct((tmp_path / "session_secret").stat().st_mode & 0o777) == "0o600"


def test_only_the_presenter_adds_sample_answers(signed):
    signed.post("/api/login", json={"account_id": "m-T006"})
    assert signed.post("/api/teams/T006/actions/add_sample_responses", json={}).status_code == 403
    assert signed.post("/api/teams/T006/actions/add_sample_check_answers", json={}).status_code == 403
    signed.post("/api/login", json={"account_id": "demo"})
    assert signed.post("/api/teams/T006/actions/add_sample_responses", json={}).status_code == 200


def test_a_sign_in_lasts_on_this_browser_and_then_ends(signed, monkeypatch):
    """User 2026-11-30: a manager who comes back from a reminder is still signed in; the end is signed, not only a
    cookie date the browser could ignore."""
    import time

    from core import access

    r = signed.post("/api/login", json={"account_id": "m-T006"})
    cookie = r.headers["set-cookie"]
    assert f"Max-Age={config.SESSION_DAYS * 86400}" in cookie and "HttpOnly" in cookie and "SameSite=lax" in cookie
    now = time.time()
    good = access.token("m-T006", now)
    assert access.account_of(good) == "m-T006"
    assert access.account_of(access.token("m-T006", now - (config.SESSION_DAYS + 1) * 86400)) is None  # ended
    account, end, signature = good.split(".")
    for edited in (f"{account}.{int(end) + 999}.{signature}", f"demo.{end}.{signature}", f"{account}.{signature}", "a.b.c", "..", "m-T006.é.x"):
        assert access.account_of(edited) is None
    assert "Max-Age=0" in signed.post("/api/logout").headers["set-cookie"]
