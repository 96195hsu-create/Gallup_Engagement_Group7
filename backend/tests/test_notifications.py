"""Task 03 A8: reminders are previews only; the only sender sends nothing."""

from notifications import Notification, NoOpSender, sender


def test_the_only_sender_sends_nothing():
    note = Notification(kind="due_7d", recipient="Team member", text='Reminder: "Draft a checklist" is due on 2026-10-27.')
    assert isinstance(sender(), NoOpSender)
    assert sender().send(note) is False
