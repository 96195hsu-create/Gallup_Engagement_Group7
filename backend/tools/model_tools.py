"""Item views for the step-screen modes (SPEC v1.7 8.1 `RankingView`). Code builds them; no model calls them.

Numbers are placeholder strings (SPEC 9.3); ranks, bands and directions are qualitative facts. The chat tools are in
tools/chat_tools.py (chat).
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

import config
from core.results import TeamResults
from tools.ranking import RankingResult
from tools.stats import change, fmt_rank, is_decline, percentile_band, round2


@dataclass
class Session:
    """What code knows about the current request. Never shown to a model."""

    con: sqlite3.Connection
    team_id: str
    cycle_id: int
    results: TeamResults | None       # the results survey (SPEC 4.9); None or hidden below MIN_N
    ranking: RankingResult | None
    goal: sqlite3.Row | None
    goal_latest_available: bool = False


def _direction(delta) -> str | None:
    if delta is None:
        return None
    return "flat" if round2(delta) == 0 else "up" if delta > 0 else "down"


def get_q12_item(s: Session, item_id: str) -> dict:
    row = s.con.execute("SELECT text, level, manager_driven FROM items WHERE item_id=?", (item_id,)).fetchone()
    return {"item_id": item_id, "text": row["text"],
            "level": config.LEVELS[row["level"]][0] if row["level"] else None,
            "manager_driven": bool(row["manager_driven"])}


def get_item_view(s: Session, item_id: str) -> dict:
    stat = s.results.items[item_id]
    delta = change(stat.mean, stat.prev_mean)
    rank = next((r for r in (s.ranking.rows if s.ranking else []) if r.item_id == item_id), None)
    has_prev = stat.prev_mean is not None
    return {
        **get_q12_item(s, item_id),
        "mean": f"{{{{{item_id}.mean}}}}",
        "prev_mean": f"{{{{{item_id}.prev_mean}}}}" if has_prev else None,
        "change": f"{{{{{item_id}.change}}}}" if has_prev else None,
        "percentile": f"{{{{{item_id}.percentile}}}}",
        "band": percentile_band(stat.percentile) if stat.percentile is not None else None,
        "direction": _direction(delta),
        "decline_flag": item_id != "Q00" and is_decline(delta),
        "r_mean": fmt_rank(rank.r_mean) if rank else None,
        "r_pct": fmt_rank(rank.r_pct) if rank else None,
        "combined": fmt_rank(rank.combined) if rank else None,
    }


def ranking_view(s: Session) -> list[dict]:
    """RankingView (SPEC 8.2): each pick with decided_by and tied_with, plus its item view."""
    r = s.ranking
    picks = ([("strength", r.strength)] if r.strength else []) + [("opportunity", p) for p in r.opportunities]
    return [{"role": role, "decided_by": p.decided_by, "tied_with": p.tied_with, **get_item_view(s, p.item_id)}
            for role, p in picks]
