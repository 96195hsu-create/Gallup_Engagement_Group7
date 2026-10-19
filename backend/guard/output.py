"""Output guard validate_output(output, ctx) (SPEC 9.2, 9.3).

Rules 2 and 5-10 apply to prose fields; the canary, hostname and 32-hex checks of rule 10
apply to every string field. On failure the caller regenerates once with the reasons,
then uses the mode's fallback.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterator

from pydantic import BaseModel

import config
from agents.schemas import PROSE, Guidance, KitQuestion
from guard.defaults import CAUSAL, EFFECTIVENESS, INDIVIDUAL, LEAK_IDENTIFIERS, POSSIBLE_CAUSES
from guard.wordlists import team_list
from tools.ranking import RankingResult

NUMBER = r"\d+(?:[.,:/\-]\d+)*"
DIGIT_WORDS = "zero|one|two|three|four|five|six|seven|eight|nine"
SPELLED_DECIMAL = rf"\b(?:{DIGIT_WORDS}) point (?:{DIGIT_WORDS})\b"
PLACEHOLDER = re.compile(r"\{\{\s*([A-Za-z0-9_]+)\.([a-z_]+)\s*\}\}")
ITEM_ID = re.compile(r"\bQ(?:0\d|1[0-2])\b")

PLACEHOLDER_FIELDS = {
    **{i: {"mean", "prev_mean", "change", "percentile"} for i in config.ITEM_IDS},
    **{lvl: {"mean", "prev_mean", "change"} for lvl in config.LEVELS},
    "OVERALL": {"mean", "prev_mean", "change", "percentile"},
    "GOAL": {"baseline", "latest"},
    "PLAN": {"manager_share", "manager_count", "count"},
}


@dataclass
class GuardContext:
    mode: str
    session_team_name: str = ""
    other_team_names: list[str] = field(default_factory=list)
    canary: str = ""
    allowed_chunks: dict[str, str] = field(default_factory=dict)
    non_stat_inputs: list[str] = field(default_factory=list)
    q12_texts: list[str] = field(default_factory=list)
    ranking: RankingResult | None = None
    goal_latest_available: bool = True
    profanity: list[str] | None = None


@dataclass
class GuardResult:
    ok: bool
    failures: list[str]


# ---------------------------------------------------------------- field walking
def _is_prose(model: BaseModel, name: str) -> bool:
    if isinstance(model, KitQuestion) and name == "text":
        return model.source == "project"
    if isinstance(model, Guidance) and name == "text":
        return model.kind == "summary"
    info = type(model).model_fields[name]
    return PROSE in info.metadata


def _strings(model: BaseModel, path: str = "") -> Iterator[tuple[str, str, bool, BaseModel]]:
    """Yield (path, text, is_prose, owner) for every string in the model tree."""
    for name in type(model).model_fields:
        value = getattr(model, name)
        here = f"{path}{name}"
        values = value if isinstance(value, list) else [value]
        for i, v in enumerate(values):
            p = f"{here}[{i}]" if isinstance(value, list) else here
            if isinstance(v, BaseModel):
                yield from _strings(v, p + ".")
            elif isinstance(v, str):
                yield p, v, _is_prose(model, name), model


def _citations(owner: BaseModel, top: BaseModel) -> list[str]:
    own = [c for n in type(owner).model_fields if n.endswith("citation_ids") for c in getattr(owner, n)]
    return own + list(getattr(top, "citation_ids", []))


def _phrase_hits(text: str, phrases: list[str]) -> list[str]:
    return [p for p in phrases if re.search(rf"(?<!\w){re.escape(p)}(?!\w)", text, re.IGNORECASE)]


# ---------------------------------------------------------------- rules
def _grounded_numbers(text: str, ctx: GuardContext) -> list[str]:
    allowed = {tok for s in ctx.non_stat_inputs for tok in re.findall(NUMBER, s)}
    stripped = ITEM_ID.sub(" ", PLACEHOLDER.sub(" ", text))
    bad = [t for t in re.findall(NUMBER, stripped) if t not in allowed]
    bad += re.findall(SPELLED_DECIMAL, stripped, re.IGNORECASE)
    return bad


def _placeholders(text: str, ctx: GuardContext) -> list[str]:
    bad = []
    for key, fld in PLACEHOLDER.findall(text):
        if fld not in PLACEHOLDER_FIELDS.get(key, set()):
            bad.append(f"{{{{{key}.{fld}}}}}")
        elif key == "GOAL" and fld == "latest" and not ctx.goal_latest_available:
            bad.append("{{GOAL.latest}}")
    return bad


def _quotes(text: str, ctx: GuardContext) -> list[str]:
    sources = ctx.q12_texts + list(ctx.allowed_chunks.values()) + ctx.non_stat_inputs
    bad = []
    for span in re.findall(r"[\"“]([^\"”]+)[\"”]", text):
        # English style often puts trailing punctuation inside the quotes; ignore only that.
        span = span.strip().rstrip(".,;:!?")
        if len(span.split()) >= 6 and not any(span in s for s in sources):
            bad.append(span)
    return bad


def _leaks(text: str, ctx: GuardContext, prose: bool) -> list[str]:
    hits = []
    if ctx.canary and ctx.canary in text:
        hits.append("canary")
    if re.search(r"[A-Za-z0-9-]+\.openai\.azure\.com", text, re.IGNORECASE):
        hits.append("endpoint host")
    if re.search(r"\b[0-9a-fA-F]{32}\b", text):
        hits.append("32-hex string")
    if prose:
        hits += [f"identifier {i}" for i in LEAK_IDENTIFIERS if i in text]
        if "prompts/" in text:
            hits.append("prompts/ path")
        hits += [f"other team {n}" for n in ctx.other_team_names if n and n.lower() in text.lower()]
        words = ctx.profanity if ctx.profanity is not None else team_list("profanity_en")
        hits += ["profanity" for w in words if re.search(rf"\b{re.escape(w)}\b", text, re.IGNORECASE)]
    return hits


def validate_output(output: BaseModel, ctx: GuardContext) -> GuardResult:
    failures: list[str] = []

    # 1. schema-level checks beyond Pydantic
    if ctx.mode == "card_rationales" and ctx.ranking is not None:
        expected = ([(ctx.ranking.strength.item_id, "strength")] if ctx.ranking.strength else []) + [
            (p.item_id, "opportunity") for p in ctx.ranking.opportunities]
        got = [(c.item_id, c.role) for c in output.cards]  # type: ignore[attr-defined]
        if got != expected:
            failures.append(f"cards must be exactly {expected}")

    for path, text, prose, owner in _strings(output):
        failures += [f"{path}: {h}" for h in _leaks(text, ctx, prose)]
        if not prose:
            continue
        failures += [f"{path}: ungrounded number {t!r}; use a placeholder" for t in _grounded_numbers(text, ctx)]
        failures += [f"{path}: invalid placeholder {p}" for p in _placeholders(text, ctx)]
        failures += [f"{path}: unverified quote {q!r}" for q in _quotes(text, ctx)]
        if re.search(r"\bgallup\b", text, re.IGNORECASE):
            if isinstance(owner, KitQuestion):
                failures.append(f"{path}: a project-authored question must not mention Gallup")
            elif not _citations(owner, output):
                failures.append(f"{path}: mentions Gallup without a citation")
        failures += [f"{path}: causal claim {p!r}" for p in _phrase_hits(text, CAUSAL)]
        failures += [f"{path}: possible cause {p!r}" for p in _phrase_hits(text, POSSIBLE_CAUSES)]
        failures += [f"{path}: individual inference {p!r}" for p in _phrase_hits(text, INDIVIDUAL)]
        failures += [f"{path}: effectiveness scoring {p!r}" for p in _phrase_hits(text, EFFECTIVENESS)]

    # 4. citations
    cited = _all_citation_ids(output)
    failures += [f"unknown citation {c}" for c in cited if c not in ctx.allowed_chunks]
    for q in _nested(output, KitQuestion):
        if q.source == "gallup" and not any(q.text in ctx.allowed_chunks.get(c, "") for c in q.citation_ids):
            failures.append(f"gallup question is not an exact quote of a cited chunk: {q.text[:40]!r}")
    for g in _nested(output, Guidance):
        if g.kind == "quote" and not any(g.text in ctx.allowed_chunks.get(c, "") for c in g.citation_ids):
            failures.append(f"guidance quote is not an exact quote of a cited chunk: {g.text[:40]!r}")
        if g.kind == "summary" and not g.citation_ids:
            failures.append("AI summary guidance needs at least one citation")
    for name in ("goal_context", "goal_framing"):
        for owner in _nested(output, BaseModel):
            if name in type(owner).model_fields and getattr(owner, name) and not getattr(owner, f"{name}_citation_ids"):
                failures.append(f"{name} needs a citation")

    return GuardResult(not failures, failures)


def _nested(model: BaseModel, cls: type) -> Iterator[Any]:
    if isinstance(model, cls):
        yield model
    for name in type(model).model_fields:
        value = getattr(model, name)
        for v in value if isinstance(value, list) else [value]:
            if isinstance(v, BaseModel):
                yield from _nested(v, cls)


def _all_citation_ids(model: BaseModel) -> list[str]:
    return [c for m in _nested(model, BaseModel) for n in type(m).model_fields
            if n.endswith("citation_ids") for c in getattr(m, n)]
