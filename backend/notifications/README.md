# backend/notifications/

Where a real email or calendar sender would plug in (task 03 section 2). Demo 0 sends nothing: reminders,
invitations and the pre-meeting form are in-app previews only.

| file | what it is |
| --- | --- |
| `__init__.py` | `Notification`, the `Sender` interface and `NoOpSender` (the only sender; sends nothing) |
