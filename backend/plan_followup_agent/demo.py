"""Offline smoke demo. Run from backend: uv run python -m plan_followup_agent.demo."""

from datetime import date

from tools.plan_check import CommitmentIn, check_plan


def main() -> None:
    result = check_plan([CommitmentIn(key="1", owner_member_id=None, due_date=None)], date(2026, 11, 13))
    print({"count": result.count, "flags": [flag.code for flag in result.flags]})


if __name__ == "__main__":
    main()
