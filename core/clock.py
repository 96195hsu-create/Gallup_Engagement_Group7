"""Business dates (SPEC 2.3). Always use today(), never date.today() directly."""

from __future__ import annotations

from datetime import date

import config

# shortcut: the demo date lives in process memory, so a backend restart resets it to DEMO_TODAY;
# store it in app.db if presenters need it to survive restarts.
_demo_today: date = config.DEMO_TODAY


def today() -> date:
    return _demo_today if config.DEMO_MODE else date.today()


def set_demo_today(value: date) -> date:
    """Demo date control: it can only move forward."""
    global _demo_today
    if value < _demo_today:
        raise ValueError("The demo date can only move forward.")
    _demo_today = value
    return _demo_today
