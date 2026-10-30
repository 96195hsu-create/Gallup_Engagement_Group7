"""Plan check (SPEC 4.11). Code sets owner_is_manager from team_members.is_manager; the model never does.

`CommitmentIn {key, owner_member_id | None, owner_is_manager, due_date | None}`. All flags are warnings; none blocks
"Confirm meeting record".
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, model_validator

import config


class CommitmentIn(BaseModel):
    key: str
    owner_member_id: int | None = None
    owner_is_manager: bool = False
    due_date: date | None = None

    @model_validator(mode="after")
    def _no_owner_is_not_the_manager(self):
        if self.owner_member_id is None:
            self.owner_is_manager = False  # SPEC 4.11: false when there is no owner
        return self


class Flag(BaseModel):
    code: str
    key: str | None = None


class PlanCheck(BaseModel):
    manager_share: Decimal
    manager_count: int
    count: int
    flags: list[Flag]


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
    if share > Decimal(str(config.MANAGER_SHARE_FLAG)):
        flags.append(Flag(code="manager_heavy"))
    flags += [Flag(code="missing_owner", key=r.key) for r in rows if r.owner_member_id is None]
    flags += [Flag(code="missing_due_date", key=r.key) for r in rows if r.due_date is None]
    if not config.COMMITMENTS_MIN <= count <= config.COMMITMENTS_MAX:
        flags.append(Flag(code="count_out_of_range"))
    if first_review_date is None:
        flags.append(Flag(code="no_review_date"))
    return PlanCheck(manager_share=share, manager_count=manager_count, count=count, flags=flags)
