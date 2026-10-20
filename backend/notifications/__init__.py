"""Outgoing notifications (task 03 section 2): reminders, invitations and the pre-meeting form stay in-app previews.

Nothing is sent in Demo 0. Code that would deliver a message calls `sender().send(...)`; the only sender is
`NoOpSender`, which records nothing outside the app and returns False. A real sender (email, calendar) can be added
here once the team has permission; until then no other module may send anything.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Notification:
    kind: str  # due_7d, due_1d, overdue, monday_summary, invite, form
    recipient: str  # an owner's name or "manager"; never an address in Demo 0
    text: str  # fixed wording from SPEC 6.3; no scores


class Sender(Protocol):
    def send(self, note: Notification) -> bool: ...


class NoOpSender:
    """Demo 0: shows reminders in the app only. Sends nothing and says so (returns False)."""

    def send(self, note: Notification) -> bool:
        return False


def sender() -> Sender:
    return NoOpSender()
