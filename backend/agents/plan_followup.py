"""Plan & Follow-up Agent (SPEC 7.4). Database access stays in core.dispatch; this module only builds the mode input
and applies the agent's own output contract after the shared runner (schema + output guard + one retry).

extract_notes contract (SPEC 7.4, 9.2 rule 1), on top of the guard's exact-quote checks:
- focus_items: 0 to 3, all from this cycle's items; commitment item ids are this cycle's items (or None);
- a suggested commitment (is_suggestion) quotes the notes in answers_quote;
- every possible_names entry occurs in the notes.
The contract runs inside the shared output guard (`GuardContext.extra_checks`), so a failure gets the runner's one
regeneration with the reasons (SPEC 9.2); it is checked again afterwards as a safety net. A final failure returns
source "fallback" with "GUARD_FAILED: ..."; the caller then builds the draft from the carried-over commitments only
(SPEC 7.4 "Draft and fallback").

review_summary receives only statuses, the two answers, KPI evidence status and direction, Q12 evidence item ids
and the goal label (SPEC 7.4); never display values.
"""

from __future__ import annotations

import dataclasses
import re

from agents.schemas import ActionIdeas, ActionNames, AssistantReply, Invite, MeetingDraft, PlanCheckText, ReviewSummary
from core.agent_runner import ModeCall, ModeResult
from guard.output import GuardContext

AGENT = "plan_followup"
MAX_FOCUS_ITEMS = 3


MAX_NAME_WORDS = 6


def contract_failures(draft: MeetingDraft, notes: str, cycle_item_ids: set[str]) -> list[str]:
    failures = []
    if len(draft.focus_items) > MAX_FOCUS_ITEMS:
        failures.append("more than 3 focus items")
    failures += [f"focus item {i} is not one of this cycle's items" for i in draft.focus_items if i not in cycle_item_ids]
    for c in draft.commitments:
        if c.item_id is not None and c.item_id not in cycle_item_ids:
            failures.append(f"commitment item {c.item_id} is not one of this cycle's items")
        if c.is_suggestion and not c.answers_quote:
            failures.append("a suggested commitment must quote the notes in answers_quote")
        if c.name and len(c.name.split()) > MAX_NAME_WORDS:
            failures.append(f"commitment name {c.name!r} has more than {MAX_NAME_WORDS} words")
    for name in draft.possible_names:
        if not name.strip() or not re.search(rf"(?<!\w){re.escape(name.strip())}(?!\w)", notes, re.IGNORECASE):
            failures.append(f"possible name {name!r} does not occur in the notes")
    return failures


# #75 (evaluation 2026-11-15, 8 of 9 runs): the model made "Team member will collect examples" or "Assign an owner" a
# second agreed commitment next to the one agreement. An agreed commitment must come from a sentence of the notes that
# says something was agreed ("The team agreed to A and to B" covers both); otherwise it is an AI suggestion the
# manager accepts or deletes (SPEC 7.4: an action not clearly agreed is at most a suggestion). "Not agreed" is not.
AGREEMENT = re.compile(r"\b(?:agree[ds]?|agreement|decided|decide[sd]?|decision|commit(?:ted|s)?|commitment|"
                       r"settled on|signed up)\b", re.IGNORECASE)
NOT_AGREED = re.compile(r"\b(?:not|no|never|without|nor)\b[^.;]*\b(?:agree|decid|commit)|n't\s+(?:agree|decid|commit)",
                        re.IGNORECASE)


def _sentences_with(notes: str, quote: str) -> str:
    """The sentence(s) of the notes that contain the quote (the quote itself when it cannot be placed)."""
    at = notes.find(quote)
    if at < 0:
        return quote
    start = max(notes.rfind(".", 0, at), notes.rfind("\n", 0, at)) + 1
    tail = at + max(len(quote) - 1, 0)  # a quote that ends with its own full stop ends its sentence there
    ends = [i for i in (notes.find(".", tail), notes.find("\n", tail)) if i >= 0]
    return notes[start:min(ends) + 1 if ends else len(notes)]


def agreed_or_suggestion(draft: MeetingDraft, notes: str) -> MeetingDraft:
    """An agreed commitment whose sentence in the notes states no agreement becomes a suggestion (quote kept)."""
    def agreed(quote: str) -> bool:
        sentence = _sentences_with(notes, quote)
        return bool(AGREEMENT.search(sentence)) and not NOT_AGREED.search(sentence)

    fixed = [c.model_copy(update={"is_suggestion": True})
             if not c.is_suggestion and c.answers_quote and not agreed(c.answers_quote) else c
             for c in draft.commitments]
    return draft.model_copy(update={"commitments": fixed})


# #86 (evaluation, B-S15): "Taylor", not on the team list, was not listed under "These words may be names", so it was
# stored. Code adds a capitalized word that does what people do in notes ("Taylor suggested ...") or that stands in
# the middle of a sentence, unless it is a known word. The manager checks the list before confirming (SPEC 7.4).
KNOWN_WORDS = set("""I Team Member Manager Gallup Q12 KPI AI HR OK Monday Tuesday Wednesday Thursday Friday Saturday
Sunday January February March April May June July August September October November December Basic Needs
Individual Contribution Teamwork Growth State Conversation Outline Review The A An We Our Next No Yes""".split())
PERSON_VERB = r"(?:said|says|suggested|suggests|asked|asks|proposed|mentioned|thinks|thought|will|agreed|offered|noted)"


def possible_names_in(notes: str) -> list[str]:
    found: list[str] = []
    for m in re.finditer(rf"\b([A-Z][a-z]{{2,}})\b(?=\s+{PERSON_VERB}\b)|(?<=[a-z,;] )([A-Z][a-z]{{2,}})\b", notes):
        word = m.group(1) or m.group(2)
        if word not in KNOWN_WORDS and word not in found:
            found.append(word)
    return found


# User request 2026-11-17: the list was mostly noise (Center, Room, Thursdays, Everyone, Commitments, Also). Words a
# meeting's notes use that are not people. The check still leans to listing too much: a real name missed is worse.
NOT_NAMES = set("""Everyone Everybody Someone Nobody Also However Then Next First Second Third Finally Today Tomorrow
Yesterday Goal Goals Agenda Notes Present Absent Date Room Center Centre Office Floor Building Team Teams Shift Evening
Morning Afternoon Night Day Commitment Commitments Action Actions Owner Owners Due Review Follow Steps Questions Topics
Discussion Summary Decision Decisions Item Items Opportunity Opportunities Strength Survey Results Customer Customers
Support Sales Service Services Product Products Project Projects Meeting Meetings Huddle Huddles""".split())
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def clean_possible_names(names: list[str], notes: str) -> list[str]:
    """The names to check, without plural weekdays, common meeting-notes words and words the notes also use in lower
    case ("Room B" ... "the room"): those are ordinary words, not people."""
    lower = set(re.findall(r"\b[a-z]+\b", notes))
    keep: list[str] = []
    for n in names:
        if n in KNOWN_WORDS or n in NOT_NAMES or n.rstrip("s") in WEEKDAYS or n.lower() in lower or n in keep:
            continue
        keep.append(n)
    return keep


def sensible_dates(draft: MeetingDraft, meeting_date: str) -> MeetingDraft:
    """#76 (evaluation): the AI once suggested 4494-11-11. An AI-suggested due date before the meeting or more than a
    year after it is dropped (the manager sets one); a date the notes state is kept as it is."""
    from datetime import date, timedelta

    start = date.fromisoformat(meeting_date)
    fixed = [c.model_copy(update={"due_date": None, "due_date_is_suggestion": False})
             if c.due_date and c.due_date_is_suggestion and not start <= c.due_date <= start + timedelta(days=366) else c
             for c in draft.commitments]
    return draft.model_copy(update={"commitments": fixed})


def extract_notes(call: ModeCall, *, meeting_date: str, notes: str, cycle_items: list[dict],
                  kit: dict | None, carryovers: list[dict], ctx: GuardContext) -> ModeResult:
    """`notes` must already have names replaced (code, before this call). `carryovers` = commitments brought at
    step 1: [{"text", "item_id", "due_date"}] (no owners)."""
    item_ids = {i["item_id"] for i in cycle_items if i.get("item_id")}

    def check(output) -> list[str]:
        return contract_failures(output, notes, item_ids) if isinstance(output, MeetingDraft) else []

    guarded = dataclasses.replace(ctx, extra_checks=[*ctx.extra_checks, check]) if hasattr(ctx, "extra_checks") else ctx
    result = call(AGENT, "extract_notes", MeetingDraft, {
        "meeting_date": meeting_date, "notes": f"<notes>{notes}</notes>",
        "cycle_items": cycle_items, "kit": kit,
        "carryovers": [{k: c.get(k) for k in ("text", "item_id", "due_date")} for c in carryovers],
    }, guarded)
    if result.source != "model" or not isinstance(result.output, MeetingDraft):
        return result
    failures = check(result.output)
    if failures:
        return ModeResult(None, "fallback", "GUARD_FAILED: " + "; ".join(failures))
    out = sensible_dates(agreed_or_suggestion(result.output, notes), meeting_date)
    found = [n for n in possible_names_in(notes) if n not in out.possible_names]
    names = clean_possible_names(out.possible_names + found, notes)
    return dataclasses.replace(result, output=out.model_copy(update={"possible_names": names}))


IDEAS_PER_ITEM = 2  # judges: fewer, more relevant ideas
IDEA_MAX_WORDS = 15
WHY_MAX_WORDS = 12


def action_ideas(call: ModeCall, *, focus_items: list[dict], chunks: list[dict], ctx: GuardContext,
                 goal_label: str | None = None) -> ModeResult:
    """Step 5 (2026-11-16): ideas from the Gallup handouts for the focus items, options in each commitment's Action
    field. `focus_items` = [{"item_id", "short_name"}]; `chunks` = passages retrieved by code (each with its
    `item_ids`). An idea must cite a passage about its item; the manager adds only what the team agreed."""
    by_id = {c["chunk_id"]: c for c in chunks}
    wanted = {i["item_id"] for i in focus_items}

    def check(output) -> list[str]:
        if not isinstance(output, ActionIdeas):
            return []
        failures, per_item = [], {}
        for n, idea in enumerate(output.ideas):
            per_item[idea.item_id] = per_item.get(idea.item_id, 0) + 1
            if idea.item_id not in wanted:
                failures.append(f"idea {n}: {idea.item_id} is not a focus item")
            if not idea.citation_ids or not all(idea.item_id in by_id.get(c, {}).get("item_ids", [idea.item_id])
                                                for c in idea.citation_ids if c in by_id):
                failures.append(f"idea {n}: cite a passage about {idea.item_id}")
            if len(idea.text.split()) > IDEA_MAX_WORDS:
                failures.append(f"idea {n}: at most {IDEA_MAX_WORDS} words")
            if len(idea.why.split()) > WHY_MAX_WORDS or "score" in idea.why.lower():
                failures.append(f"idea {n}: a why of at most {WHY_MAX_WORDS} words, with no promise about a score")
        failures += [f"at most {IDEAS_PER_ITEM} ideas for {i}" for i, k in per_item.items() if k > IDEAS_PER_ITEM]
        return failures

    guarded = dataclasses.replace(ctx, extra_checks=[*ctx.extra_checks, check]) if hasattr(ctx, "extra_checks") else ctx
    result = call(AGENT, "action_ideas", ActionIdeas, {
        "focus_items": focus_items, "max_per_item": IDEAS_PER_ITEM, "goal": goal_label,
        "chunks": [{k: c.get(k) for k in ("chunk_id", "doc", "title", "page_or_section", "text")} for c in chunks],
    }, guarded)
    if result.source == "model" and isinstance(result.output, ActionIdeas) and check(result.output):
        return ModeResult(None, "fallback", "GUARD_FAILED: " + "; ".join(check(result.output)))
    return result


NAME_OPTIONS = 2


def action_names(call: ModeCall, *, commitments: list[str], ctx: GuardContext) -> ModeResult:
    """Step 5, Suggest names (user request 2026-11-22): up to `NAME_OPTIONS` short names (2 to 6 words) for each
    commitment, so the manager chooses instead of writing one. `commitments` = their words, names already replaced."""
    def check(output) -> list[str]:
        if not isinstance(output, ActionNames):
            return []
        failures = []
        for n in output.names:
            if not 0 <= n.index < len(commitments):
                failures.append(f"name for commitment {n.index}, which does not exist")
            if not 1 <= len(n.options) <= NAME_OPTIONS:
                failures.append(f"commitment {n.index}: 1 to {NAME_OPTIONS} names")
            for o in n.options:
                if not 2 <= len(o.split()) <= MAX_NAME_WORDS or re.search(r"\d", o):
                    failures.append(f"name {o!r}: 2 to {MAX_NAME_WORDS} words, no numbers")
        return failures

    guarded = dataclasses.replace(ctx, extra_checks=[*ctx.extra_checks, check]) if hasattr(ctx, "extra_checks") else ctx
    result = call(AGENT, "action_names", ActionNames,
                  {"commitments": [{"index": i, "text": t} for i, t in enumerate(commitments)], "max_names": NAME_OPTIONS}, guarded)
    if result.source == "model" and isinstance(result.output, ActionNames) and check(result.output):
        return ModeResult(None, "fallback", "GUARD_FAILED: " + "; ".join(check(result.output)))
    return result


def review_summary(call: ModeCall, *, statuses: list[dict], answers: dict, kpi_evidence: dict | None,
                   q12_items: list[str], goal_label: str | None, ctx: GuardContext) -> ModeResult:
    """`kpi_evidence` = {"status", "direction"} only (tools.evidence.model_view); `q12_items` = item ids only."""
    if kpi_evidence is not None and set(kpi_evidence) - {"status", "direction"}:
        raise ValueError("review_summary receives only KPI evidence status and direction (SPEC 7.4)")
    return call(AGENT, "review_summary", ReviewSummary, {
        "statuses": [{"text": s.get("text"), "status": s.get("status")} for s in statuses],
        "answers": {"did_we_do_it": answers.get("did_we_do_it", ""), "did_it_help": answers.get("did_it_help", "")},
        "evidence": {"kpi": kpi_evidence, "q12_items": list(q12_items)},
        "goal_label": goal_label,
    }, ctx)


def invite_template(*, meeting_date: str, start_time: str, length_min: int, location: str | None) -> dict:
    """SPEC 15.2 fallback: a template invitation. Only the meeting date, time and length appear; no survey numbers."""
    where = f" in {location.strip()}" if location and location.strip() else ""
    return {"subject": f"Team conversation on {meeting_date}",
            "body": (f"Hello team,\n\nLet's meet on {meeting_date} at {start_time} for {length_min} minutes{where} to talk "
                     "about how we work together and what we want to try next. There is nothing to prepare. If you "
                     "like, add a question beforehand through the team's anonymous form.\n\nThank you"),
            "citation_ids": []}


def invite_message(call: ModeCall, *, meeting_date: str, start_time: str, length_min: int, location: str | None,
                   ctx: GuardContext) -> ModeResult:
    """Step 3 `invite_message` (SPEC 15.2): `Invite {subject, body, citation_ids}`. The input has no survey data at all,
    so the text can hold no survey numbers; the guard allows only the date, time and length (ctx.non_stat_inputs).
    Fallback (source "fallback"): the caller uses `invite_template`."""
    return call(AGENT, "invite_message", Invite, {"meeting_date": meeting_date, "start_time": start_time,
                                                   "length_min": length_min, "location": location or None}, ctx)


def plan_check_text(call: ModeCall, *, flags: list[dict], chunks: list[dict], ctx: GuardContext) -> ModeResult:
    """SPEC 15.3 `plan_check_text`: explain only the flags code found (`flags` = [{"code", "message"}]), with d04
    passages. One suggestion per flag. Fallback: the caller keeps the template texts."""
    def check(output) -> list[str]:
        if isinstance(output, PlanCheckText) and len(output.suggestions) != len(flags):
            return [f"give exactly {len(flags)} suggestions, one per flag"]
        return []

    guarded = dataclasses.replace(ctx, extra_checks=[*ctx.extra_checks, check]) if hasattr(ctx, "extra_checks") else ctx
    result = call(AGENT, "plan_check_text", PlanCheckText, {
        "flags": flags, "chunks": [{k: c.get(k) for k in ("chunk_id", "doc", "title", "page_or_section", "text")} for c in chunks],
    }, guarded)
    if result.source == "model" and check(result.output):
        return ModeResult(None, "fallback", "GUARD_FAILED: " + "; ".join(check(result.output)))
    return result


ASSISTANT_REQUESTS = ("unstick", "prep_review", "update")


def assistant_reply(call: ModeCall, *, request: str, question: str, history: list[dict], commitments: list[dict],
                    next_review_date: str | None, ctx: GuardContext) -> ModeResult:
    """SPEC 15.3 `assistant_unstick` / `assistant_prep_review` / `assistant_update` (chat hand-off; one prompt,
    `request` says which). `commitments` = [{"text", "item_id", "status", "due_date"}], never owners. The ideas are
    options to take back to the team, never a new commitment; with no Gallup passage they are project-authored."""
    if request not in ASSISTANT_REQUESTS:
        raise ValueError(f"request must be one of {ASSISTANT_REQUESTS}")
    if any(set(c) - {"text", "item_id", "status", "due_date"} for c in commitments):
        raise ValueError("the assistant receives no owners (AGENTS rule 20)")
    return call(AGENT, "assistant", AssistantReply, {
        "request": request, "question": question, "history": history[-6:], "commitments": commitments,
        "next_review_date": next_review_date}, ctx)
