"""Conversation Coach (SPEC 7.3). Code supplies inputs and saves any draft.

Entry points used by `core.dispatch.write_kit`:
    kit_chunks(linked_items, ticked_items, search, item_text, k_item=3, k_agenda=2) -> list[dict]
    generate_kit(call, *, goal_label, linked_items, chunks, total_minutes, ctx, ticked_items=None, last_time=None, item_texts=None) -> ModeResult

- `linked_items`: this cycle's three items, each {"item_id", "role", "manager_driven", ...}.
- `ticked_items`: the topics the manager ticked (the strength by default, but it may be left out). None = every linked item.
- `total_minutes` must be one of config.KIT_MINUTES_OPTIONS (SPEC 2.4: 20, 30, 45, 60).
- `last_time`: the "Last time on {item}" rows (Decision History, names already replaced). The model may write one
  follow-up question per row (`follow_ups`, by row index); code keeps the first valid one per row.

Contract (SPEC 7.3, 6.6):
- inside the shared output guard (`GuardContext.extra_checks`, so the runner regenerates once with the reasons):
  a ticked manager-driven item requires a non-empty `self_reflection`;
- then code: the agenda is scaled to the chosen length (`_scale_agenda`); questions about an item that is not ticked
  are dropped; `self_reflection` is emptied when no ticked item is manager-driven; the required-reflection rule is
  checked again as a safety net.
Fallback: the template agenda scaled to the length; no questions, follow-ups or guidance.

Gallup questions are answered by the Orchestrator chat (SPEC 6.1).
"""

from __future__ import annotations

import dataclasses
import re

from agents.schemas import AgendaItem, FollowUp, FormThemes, Kit, KitQuestion
from core.agent_runner import ModeCall, ModeResult
from guard.output import GuardContext

AGENT = "coach"
DEFAULT_MINUTES_OPTIONS = (20, 30, 45, 60)
MANAGER_DRIVEN = {"Q04", "Q05", "Q06", "Q11"}  # SPEC 2.1; used when an item carries no manager_driven flag
CHUNK_FIELDS = ("chunk_id", "doc", "title", "page_or_section", "text")


def minutes_options() -> tuple[int, ...]:
    try:
        import config
        return tuple(getattr(config, "KIT_MINUTES_OPTIONS", DEFAULT_MINUTES_OPTIONS))
    except ImportError:  # pragma: no cover
        return DEFAULT_MINUTES_OPTIONS


def _scale_agenda(agenda: list[AgendaItem], total: int) -> list[AgendaItem]:
    """SPEC 7.3: floor; at least 1; hand out the rest by largest fractional part (ties: earlier item); if step 2 made
    the total too large, take back from the smallest fractional part with more than 1 minute (ties: later item)."""
    weights = [item.minutes for item in agenda]
    denominator = sum(weights)
    allocated = [max(1, total * weight // denominator) for weight in weights]
    remainders = [total * weight % denominator for weight in weights]
    while sum(allocated) > total:
        i = min((i for i, n in enumerate(allocated) if n > 1), key=lambda i: (remainders[i], -i))
        allocated[i] -= 1
    for i in sorted(range(len(agenda)), key=lambda i: (-remainders[i], i))[:total - sum(allocated)]:
        allocated[i] += 1
    return [item.model_copy(update={"minutes": minutes}) for item, minutes in zip(agenda, allocated)]


def _fallback(total_minutes: int, strength: bool = True, reflect_on: list[str] | None = None) -> Kit:
    """The template kit. It keeps "For you, before" for every ticked manager-driven item (#83: the template had none,
    though a kit is never without it then)."""
    from core.messages import msg

    agenda = [
        AgendaItem(title="Goal and purpose", minutes=5, purpose="Set the purpose of the conversation.", kind="open"),
        *([AgendaItem(title="What's working (strength)", minutes=5, purpose="Discuss what is working.", kind="discuss")] if strength else []),
        AgendaItem(title="Opportunities", minutes=15, purpose="Discuss opportunities together.", kind="discuss"),
        AgendaItem(title="Commitments and next review", minutes=5, purpose="Discuss next steps and review.", kind="plan"),
    ]
    reflection = [KitQuestion(item_id=i, text=msg("KIT_SELF_REFLECTION_TEMPLATE").replace("{item}", i),
                              source="project", citation_ids=[]) for i in reflect_on or []]
    return Kit(goal_framing=None, goal_framing_citation_ids=[], agenda=_scale_agenda(agenda, total_minutes),
               self_reflection=reflection, questions_to_explore=[], follow_ups=[], guidance=[], citation_ids=[])


STRENGTH_WORDS = re.compile(r"\bstrength|what'?s working|what is working|going well", re.IGNORECASE)


def strength_first(agenda: list[AgendaItem], strength_id: str | None) -> list[AgendaItem]:
    """F-07 (evaluation 2026-11-15): the AI agenda sometimes opened with a generic item and the strength came second.
    The conversation opens with what works (SPEC 7.3), so the first agenda item about the strength moves to the top."""
    def about_strength(a: AgendaItem) -> bool:
        text = f"{a.title} {a.purpose}"
        return bool(STRENGTH_WORDS.search(text) or (strength_id and re.search(rf"\b{strength_id}\b", text)))

    at = next((n for n, a in enumerate(agenda) if about_strength(a)), None)
    return agenda if not at else [agenda[at], *agenda[:at], *agenda[at + 1:]]


def _ticked(linked_items: list[dict], ticked_items: list[str] | None) -> set[str]:
    ids = {i.get("item_id") for i in linked_items if i.get("item_id")}
    if ticked_items is None:
        return ids
    return set(ticked_items) & ids  # the strength only when ticked (OPEN_ITEMS #67)


def self_reflection_required(linked_items: list[dict], ticked: set[str]) -> bool:
    return any(i.get("item_id") in ticked and i.get("manager_driven", i.get("item_id") in MANAGER_DRIVEN)
               for i in linked_items)


def kit_chunks(linked_items: list[dict], ticked_items: list[str] | None, search, item_text: dict[str, str],
               k_item: int = 3, k_agenda: int = 2) -> list[dict]:
    """SPEC 7.3 retrieval: per ticked topic search(query=<item text>, item_id=<id>, k=RAG_K_KIT_ITEM) (the SPEC 11
    fallback is inside the retriever), plus search(query="state of the team conversation agenda", doc="d03",
    k=RAG_K_KIT_AGENDA). Duplicates dropped; only the fields a model may see."""
    ticked = _ticked(linked_items, ticked_items)
    found: list[dict] = []
    for item in linked_items:
        if item.get("item_id") in ticked:
            found += list(search(query=item_text.get(item["item_id"], item["item_id"]), item_id=item["item_id"],
                                 k=k_item) or [])[:k_item]
    found += list(search(query="state of the team conversation agenda", doc="d03", k=k_agenda) or [])[:k_agenda]
    seen: dict[str, dict] = {}
    for c in found:
        if c.get("chunk_id") and c.get("text") and c["chunk_id"] not in seen:
            seen[c["chunk_id"]] = {k: c.get(k) for k in CHUNK_FIELDS}
    return list(seen.values())


def _bare(text: str) -> str:
    return re.sub(r"^Q\d{2}\s+", "", text).strip().lower()


def generate_kit(call: ModeCall, *, goal_label: str | None, linked_items: list[dict], chunks: list[dict],
                 total_minutes: int, ctx: GuardContext, ticked_items: list[str] | None = None,
                 last_time: list[dict] | None = None, mode: str = "generate_kit", extra: dict | None = None,
                 item_texts: dict[str, str] | None = None) -> ModeResult:
    """Generate an editable kit from application-prepared inputs, or return the template fallback. `adjust_kit` runs
    the same contract with the current kit and the manager's instruction added (`mode`, `extra`)."""
    options = minutes_options()
    if total_minutes not in options:
        raise ValueError(f"Meeting length must be one of {options} minutes")
    ticked = _ticked(linked_items, ticked_items)
    # the template keeps its strength part unless the manager left the strength out
    has_strength = ticked_items is None or any(i.get("role") == "strength" and i.get("item_id") in ticked for i in linked_items)
    payload = {"goal": goal_label, "linked_items": linked_items, "ticked_items": sorted(ticked),
               "chunks": [{k: c[k] for k in CHUNK_FIELDS if k in c} for c in chunks],
               "total_minutes": total_minutes,
               "last_time": [{"ref": i, **row} for i, row in enumerate(last_time or [])], **(extra or {})}
    required = self_reflection_required(linked_items, ticked)
    reflect_on = [i["item_id"] for i in linked_items if i.get("item_id") in ticked
                  and i.get("manager_driven", i.get("item_id") in MANAGER_DRIVEN)]
    strength_id = next((i["item_id"] for i in linked_items if i.get("role") == "strength" and i.get("item_id") in ticked), None)

    def check(output) -> list[str]:
        if required and isinstance(output, Kit) and not [q for q in output.self_reflection
                                                         if q.item_id is None or q.item_id in ticked]:
            return ["self_reflection is required for a ticked manager-driven item"]
        return []

    guarded = dataclasses.replace(ctx, extra_checks=[*ctx.extra_checks, check]) if hasattr(ctx, "extra_checks") else ctx
    result = call(AGENT, mode, Kit, payload, guarded)
    if result.source != "model":
        return ModeResult(_fallback(total_minutes, has_strength, reflect_on), "fallback", result.error)
    kit = result.output
    if not isinstance(kit, Kit) or not kit.agenda or len(kit.agenda) > total_minutes or any(
        item.minutes <= 0 for item in kit.agenda
    ):
        return ModeResult(_fallback(total_minutes, has_strength, reflect_on), "fallback", result.error or "GUARD_FAILED")

    # a Q12 statement (with or without its ID) is not a question: drop it even when the model copies it from a passage
    statements = {_bare(t) for t in (item_texts or {}).values()}

    def on_ticked(questions):
        return [q for q in questions if (q.item_id is None or q.item_id in ticked) and _bare(q.text) not in statements]

    questions = on_ticked(kit.questions_to_explore)
    follow_ups: dict[int, FollowUp] = {}
    for f in kit.follow_ups:  # one per row, and only for a row that was given
        if 0 <= f.ref < len(last_time or []):
            follow_ups.setdefault(f.ref, f)
    reflection = on_ticked(kit.self_reflection) if required else []
    if check(kit):
        return ModeResult(_fallback(total_minutes, has_strength, reflect_on), "fallback",
                          "GUARD_FAILED: self_reflection is required for a ticked manager-driven item")
    fixed = kit.model_copy(update={"agenda": _scale_agenda(strength_first(kit.agenda, strength_id), total_minutes),
                                   "questions_to_explore": questions, "self_reflection": reflection,
                                   "follow_ups": [follow_ups[i] for i in sorted(follow_ups)]})
    return ModeResult(fixed, result.source, result.error)


def form_theme_failures(themes: FormThemes, n_questions: int, topic_ids: set[str] | None = None) -> list[str]:
    """Each theme lists valid question indexes; a question is in at most one theme; no empty theme; a theme's topic
    is one of the meeting's topics."""
    seen: set[int] = set()
    failures = []
    for t in themes.themes:
        if t.item_id is not None and topic_ids is not None and t.item_id not in topic_ids:
            failures.append(f"{t.item_id} is not a topic of this meeting")
        if not t.question_indexes:
            failures.append(f"theme {t.title!r} has no questions")
        for i in t.question_indexes:
            if not 0 <= i < n_questions:
                failures.append(f"question index {i} does not exist")
            elif i in seen:
                failures.append(f"question {i} is in two themes")
            seen.add(i)
    return failures


def form_themes(call: ModeCall, *, questions: list[str], topics: list[dict] | None = None, ctx: GuardContext) -> ModeResult:
    """Step 4 `form_themes` (SPEC 15.2): group the team's anonymous questions into `FormThemes`, under the meeting's
    topics (`{item_id, short_name}`, the ones the team voted on) where a question is about one (user request
    2026-11-17). It never guesses who asked or why. Fallback: none here; the page lists the questions as they are."""
    topics = topics or []
    ids = {t["item_id"] for t in topics}

    def check(output) -> list[str]:
        return form_theme_failures(output, len(questions), ids) if isinstance(output, FormThemes) else []

    guarded = dataclasses.replace(ctx, extra_checks=[*ctx.extra_checks, check])
    result = call(AGENT, "form_themes", FormThemes,
                  {"topics": [{"item_id": t["item_id"], "short_name": t["short_name"]} for t in topics],
                   "questions": [{"index": i, "text": q} for i, q in enumerate(questions)]}, guarded)
    if result.source == "model" and isinstance(result.output, FormThemes) and check(result.output):
        return ModeResult(None, "fallback", "GUARD_FAILED")
    return result


def adjust_kit(call: ModeCall, *, current_kit: dict, instruction: str, **kit_inputs) -> ModeResult:
    """SPEC 15.3 Coach `adjust_kit` (chat hand-off): the current kit, the manager's instruction and the passages it may
    cite -> a new `Kit` draft under the same contract as generate_kit. The caller keeps the current kit on fallback."""
    keep = {k: current_kit.get(k) for k in ("goal_framing", "agenda", "self_reflection", "questions_to_explore", "guidance")}
    return generate_kit(call, mode="adjust_kit", extra={"current_kit": keep, "instruction": instruction}, **kit_inputs)
