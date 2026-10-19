"""Plan check (SPEC 4.11). Code sets owner_is_manager; the model never does."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel

import config


class CommitmentIn(BaseModel):
    key: str
    owner_name: str | None
    owner_is_manager: bool = False
    due_date: date | None


class Flag(BaseModel):
    code: str
    key: str | None = None


class PlanCheck(BaseModel):
    manager_share: Decimal
    manager_count: int
    count: int
    flags: list[Flag]


def is_manager(owner_name: str | None, manager_name: str) -> bool:
    if not owner_name:
        return False
    owner = owner_name.strip().lower()
    full = manager_name.strip().lower()
    return owner in {full, full.split(" ")[0], "me", "i", "manager"}


def check_plan(rows: list[CommitmentIn], first_review_date: date | None) -> PlanCheck:
    flags: list[Flag] = []
    if not rows:
        flags.append(Flag(code="no_commitments"))
        if first_review_date is None:
            flags.append(Flag(code="no_review_date"))
        return PlanCheck(manager_share=Decimal(0), manager_count=0, count=0, flags=flags)

    count = len(rows)
    manager_count = sum(1 for r in rows if r.owner_is_manager)
    share = Decimal(manager_count) / Decimal(count)
    if share > config.MANAGER_SHARE_FLAG:
        flags.append(Flag(code="manager_heavy"))
    flags += [Flag(code="missing_owner", key=r.key) for r in rows if not (r.owner_name or "").strip()]
    flags += [Flag(code="missing_due_date", key=r.key) for r in rows if r.due_date is None]
    if not config.COMMITMENTS_MIN <= count <= config.COMMITMENTS_MAX:
        flags.append(Flag(code="count_out_of_range"))
    if first_review_date is None:
        flags.append(Flag(code="no_review_date"))
    return PlanCheck(manager_share=share, manager_count=manager_count, count=count, flags=flags)
