"""Business dates (SPEC 2.3). Always use today(), never date.today() directly."""

from __future__ import annotations

from datetime import date

import config

# shortcut: a date picked ahead lives in process memory, so a backend restart returns to the real date;
# store it in app.db if presenters need it to survive restarts.
_demo_today: date | None = config.DEMO_TODAY


def today() -> date:
    """The computer's date. A date picked ahead with the Demo date control holds until the real date reaches it;
    a fixed config.DEMO_TODAY always holds."""
    real = date.today()
    if not config.DEMO_MODE or _demo_today is None:
        return real
    return _demo_today if config.DEMO_TODAY else max(_demo_today, real)


def set_demo_today(value: date) -> date:
    """Demo date control: it can only move forward."""
    global _demo_today
    if value < today():
        raise ValueError("The demo date can only move forward.")
    _demo_today = value
    return value
