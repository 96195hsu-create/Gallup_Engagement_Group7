"""Results Analysis Agent (SPEC 7.2): writes the "why this item" text of the three step-1 cards.

The ranking is decided by code (the pipeline's `card_role`); this agent only explains it. It never sees the database,
never computes a number and never changes the picks. Numbers reach the model only as placeholders ({{Q07.mean}});
ranks are given as rank text ("2.5") and may be written as given.

Entry points used by `core.dispatch.write_cards`:
- `card_rationales(call, *, ranking_view, goal_label, chunks, decision_history, ctx) -> ModeResult`
- `card_fallback(ranking_view) -> Cards`
Helpers for the caller: `picks_from_view`, `card_chunks`, `history_from_agent_db`, `history_for_model`,
`history_texts`.
"""

from __future__ import annotations

import re
import dataclasses
from typing import Any, Callable, Iterable

from agents.schemas import Card, Cards
from core.agent_runner import ModeCall, ModeResult
from guard.output import GuardContext

AGENT = "results_analysis"
MODE = "card_rationales"

# SPEC 6.4 CARD_FALLBACK; used only if the catalog key is missing.
CARD_FALLBACK_TEXT = "Selected by the ranking rule: mean rank and percentile rank, weighted equally."

PICK_FIELDS = ("item_id", "role", "level", "manager_driven", "r_mean", "r_pct", "combined", "decided_by", "tied_with",
               "decline_flag", "text", "band", "direction")  # text, band, direction: RA manual 5.1 inputs
PLACEHOLDER_FIELDS = ("mean", "prev_mean", "change", "percentile")
# Decision History fields that may reach the model (allow-list; SPEC 3.3). Scores, organization means, owners,
# assignment flags, due dates and free-text notes never do. Rows should come from agent.db `history`, where names are already replaced and rows
# written while a hidden survey was in force are already removed (data handbook 8).
HISTORY_KEEP = {"kind", "item_id", "cycle_no", "cycle", "decision_month", "date", "decided_on", "what_was_done",
                "decision_summary", "action_text", "status", "assessment_at_the_time", "outcome_label",
                "follow_up_label"}
HISTORY_RENAME = {"team_view": "assessment_at_the_time", "outcome_assessment": "assessment_at_the_time"}


# ---------------------------------------------------------------- reading the RankingView
def _get(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(name, default)
    return getattr(obj, name, default)


def _rank_text(value: Any) -> str | None:
    """Rank text format (SPEC 4): exact value without trailing zeros, e.g. "2.5", "1.75", "12"."""
    if value is None:
        return None
    from decimal import Decimal

    d = Decimal(str(value)).normalize()
    return format(d, "f")


def picks_from_view(view: Any) -> list[dict]:
    """Return the picks in card order (strength first, then opportunity 1 and 2) as plain dicts.

    Accepts this app's RankingView (a list of picks, tools/model_tools.ranking_view), an object with `picks`, or a
    RankingResult-like object with `strength` / `opportunities`. Each pick may carry an `item` / `view` sub-object
    with placeholders; missing placeholders are created here, but a value the view sets to None (no previous survey:
    prev_mean, change) stays None (RA manual 5.1).
    """
    raw = list(view) if isinstance(view, list) else _get(view, "picks")
    if raw is None:
        strength = _get(view, "strength")
        raw = ([strength] if strength else []) + list(_get(view, "opportunities", []) or [])
        roles = (["strength"] if strength else []) + ["opportunity"] * (len(raw) - (1 if strength else 0))
    else:
        roles = [None] * len(raw)
    picks = []
    for pick, default_role in zip(raw, roles):
        item_id = _get(pick, "item_id")
        out: dict[str, Any] = {"item_id": item_id, "role": _get(pick, "role", default_role)}
        for f in PICK_FIELDS[2:]:
            v = _get(pick, f)
            if v is None:
                v = _get(_get(pick, "item") or _get(pick, "view") or {}, f)
            out[f] = _rank_text(v) if f in ("r_mean", "r_pct", "combined") else v
        out["decided_by"] = out["decided_by"] or "no_tie"
        out["tied_with"] = list(out["tied_with"] or [])
        out["decline_flag"] = bool(out["decline_flag"])
        out["manager_driven"] = bool(out["manager_driven"])
        given = pick if isinstance(pick, dict) else {}
        out.update({f: given[f] if f in given else f"{{{{{item_id}.{f}}}}}" for f in PLACEHOLDER_FIELDS})
        picks.append(out)
    order = {"strength": 0, "opportunity": 1}
    return sorted(picks, key=lambda p: order.get(p["role"], 2))  # stable: opportunity 1 stays before 2


# ---------------------------------------------------------------- inputs the caller prepares
def card_chunks(picks: list[dict], search: Callable[..., list[dict]], item_text: dict[str, str], k: int = 3) -> list[dict]:
    """SPEC 7.2: per pick, search(query=<item text>, item_id=<id>, k=RAG_K_CARD). The SPEC 11 fallback (fewer than
    2 passages -> item text + level name, no item filter) is done inside rag.retriever.search. Duplicates are dropped
    and only the fields a model may see are kept."""
    seen: dict[str, dict] = {}
    for p in picks:
        for c in list(search(query=item_text.get(p["item_id"], p["item_id"]), item_id=p["item_id"], k=k) or [])[:k]:
            if c.get("chunk_id") and c.get("text") and c["chunk_id"] not in seen:
                seen[c["chunk_id"]] = {key: c.get(key) for key in ("chunk_id", "doc", "title", "page_or_section", "text")}
    return list(seen.values())


def history_from_agent_db(path, team_id: str) -> list[dict]:
    """Decision History for the session team from agent.db (read-only): the `history` rows (earlier decisions and
    reviews) and the confirmed app `commitments` (SPEC 3.3, 3.4), each tagged with `kind`. agent.db already has names
    replaced, no owners and no hidden-survey rows. Fails closed: no file, or a table without a team column -> skipped."""
    import sqlite3
    from pathlib import Path

    p = Path(path)
    if not p.is_file():
        return []
    con = sqlite3.connect(f"{p.resolve().as_uri()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    rows: list[dict] = []
    try:
        for table, kind in (("history", "decision"), ("commitments", "commitment")):
            if "team_id" in [r[1] for r in con.execute(f"PRAGMA table_info({table})")]:
                rows += [{**dict(r), "kind": kind} for r in con.execute(f"SELECT * FROM {table} WHERE team_id=?", (team_id,))]
    finally:
        con.close()
    return rows


def history_for_model(entries: Iterable[dict], item_ids: Iterable[str]) -> list[dict]:
    """Decision History entries for the picks, without scores, organization means or owners (SPEC 3.3)."""
    wanted = set(item_ids)
    out = []
    for e in entries:
        if e.get("item_id") not in wanted:
            continue
        renamed = {HISTORY_RENAME.get(k, k): v for k, v in e.items()}
        out.append({k: v for k, v in renamed.items() if k in HISTORY_KEEP and v is not None})
    return out


def history_texts(entries: Iterable[dict]) -> list[str]:
    """The history strings the model may quote (dates, actions, labels), for GuardContext.non_stat_inputs."""
    return [str(v) for e in entries for k, v in e.items() if k != "item_id" and v is not None]


# ---------------------------------------------------------------- the mode
def card_fallback(ranking_view: Any) -> Cards:
    """SPEC 7.2: CARD_FALLBACK on every card, no explanation. Picks, roles and numbers are still correct because
    code computed them."""
    why = _fallback_text()
    cards = [Card(item_id=p["item_id"], role=p["role"], why=why, goal_context=None,
                  goal_context_citation_ids=[], past_actions_summary=None) for p in picks_from_view(ranking_view)]
    data: dict[str, Any] = {"cards": cards, "citation_ids": []}
    if "explanation" in Cards.model_fields:  # older schemas have no explanation field
        data["explanation"] = None
    return Cards(**data)


def _fallback_text() -> str:
    try:
        from core.messages import msg
        return msg("CARD_FALLBACK")
    except Exception:  # key missing in an older catalog
        return CARD_FALLBACK_TEXT


def contract_failures(cards: Cards, picks: list[dict]) -> list[str]:
    """Checks this agent adds to the shared output guard. The guard already checks that ids and roles equal the
    ranking, that citations were retrieved and that goal_context cites a passage (SPEC 9.2 rules 1 and 4)."""
    failures = []
    if cards.explanation is None or not cards.explanation.text.strip():
        failures.append("explanation is required (it is None only in the code fallback)")
    for c in cards.cards:
        if c.goal_context_citation_ids and not c.goal_context:
            failures.append(f"{c.item_id}: citation ids without goal_context")
    allowed = {p[f] for p in picks for f in ("r_mean", "r_pct", "combined") if p.get(f)}
    texts = [c.why for c in cards.cards] + [cards.explanation.text if cards.explanation else ""]
    for text in texts:  # SPEC 7.2: ranks of the picks only; the guard accepts every item's rank (e.g. Q10's 6.75)
        bare = re.sub(r"\{\{[^}]*\}\}|\bQ\d{2}\b", " ", text)
        failures += [f"rank {n} is not a rank of the picks" for n in re.findall(r"(?<![\d.])\d+\.\d+(?!\.?\d)", bare)
                     if _rank_text(n) not in allowed]
    return failures


def _with_check(ctx: GuardContext, check) -> GuardContext:
    """Add an agent contract to the guard so a failure gets the runner's one regeneration (SPEC 9.2)."""
    if hasattr(ctx, "extra_checks"):
        return dataclasses.replace(ctx, extra_checks=[*ctx.extra_checks, check])
    return ctx


def card_rationales(call: ModeCall, *, ranking_view: Any, goal_label: str | None, chunks: list[dict],
                    decision_history: list[dict], ctx: GuardContext) -> ModeResult:
    """Run the mode once (Set goal, Change goal "No", Use new survey, New focus). The caller stores the result.

    `call` is the shared ModeCall: it loads prompts/results_analysis/card_rationales.md, calls the model with the
    Cards schema, runs the output guard (including this agent's contract), regenerates once with the reasons and
    returns source "model" or "fallback". The contract is checked again afterwards as a safety net.
    """
    picks = picks_from_view(ranking_view)
    if not picks:
        return ModeResult(card_fallback(ranking_view), "fallback", "NO_RANKING")
    payload = {
        "goal": goal_label,
        "picks": picks,
        "chunks": [{k: c.get(k) for k in ("chunk_id", "doc", "title", "page_or_section", "text")} for c in chunks],
        "history": history_for_model(decision_history, [p["item_id"] for p in picks]),
    }

    def check(output) -> list[str]:
        return contract_failures(output, picks) if isinstance(output, Cards) else []

    result = call(AGENT, MODE, Cards, payload, _with_check(ctx, check))
    if result.source != "model" or not isinstance(result.output, Cards):
        return ModeResult(card_fallback(ranking_view), "fallback", result.error or "MODEL_UNAVAILABLE")
    failures = check(result.output)
    if failures:
        return ModeResult(card_fallback(ranking_view), "fallback", "GUARD_FAILED: " + "; ".join(failures))
    return result
