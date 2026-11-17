"""Portable Conversation Coach tests: no database or live model."""

import pytest

from agents import coach
from agents.schemas import AgendaItem, Kit, KitQuestion
from core.agent_runner import ModeResult
from guard.output import GuardContext


def kit():
    return Kit(goal_framing=None, goal_framing_citation_ids=[],
               agenda=[AgendaItem(title="Strength", minutes=5, purpose="Discuss strengths"),
                       AgendaItem(title="Opportunities", minutes=15, purpose="Explore opportunities")],
               self_reflection=[KitQuestion(item_id="Q04", text="How do I give recognition?", source="project",
                                            citation_ids=[])],
               questions_to_explore=[KitQuestion(
                   item_id="Q04", text="What helps?", source="gallup", citation_ids=["d01-p1-1"])],
               follow_ups=[], guidance=[], citation_ids=["d01-p1-1"])


@pytest.mark.parametrize("minutes", [20, 30, 45, 60])
def test_success_passes_contract_and_scales_agenda(minutes):
    calls = []
    original = kit()
    items = [{"item_id": "Q04", "manager_driven": True, "role": "strength"}]
    chunks = [{"chunk_id": "d01-p1-1", "text": "What helps?"}]
    ctx = GuardContext(mode="generate_kit", allowed_chunks={"d01-p1-1": "What helps?"})

    def call(*args):
        calls.append(args)
        return ModeResult(original, "model")

    result = coach.generate_kit(call, goal_label="Goal", linked_items=items, chunks=chunks,
                                total_minutes=minutes, ctx=ctx)
    agent, mode, schema, payload, passed_ctx = calls[0]
    assert (agent, mode, schema) == ("coach", "generate_kit", Kit)
    assert passed_ctx.allowed_chunks == ctx.allowed_chunks and len(passed_ctx.extra_checks) == 1
    assert payload == {"goal": "Goal", "linked_items": items, "ticked_items": ["Q04"], "chunks": chunks,
                       "total_minutes": minutes, "last_time": []}
    assert result.source == "model" and sum(a.minutes for a in result.output.agenda) == minutes
    assert [a.minutes for a in result.output.agenda] == {20: [5, 15], 30: [8, 22], 45: [11, 34], 60: [15, 45]}[minutes]
    assert result.output.questions_to_explore[0].citation_ids == ["d01-p1-1"]
    assert original.agenda[0].minutes == 5  # do not mutate shared input/output


@pytest.mark.parametrize("minutes", [20, 30, 45, 60])
@pytest.mark.parametrize("error", ["MODEL_UNAVAILABLE", "GUARD_FAILED"])
def test_fallback(minutes, error):
    result = coach.generate_kit(lambda *args: ModeResult(None, "fallback", error), goal_label=None,
                                linked_items=[], chunks=[], total_minutes=minutes,
                                ctx=GuardContext(mode="generate_kit"))
    assert result.source == "fallback" and result.error == error
    assert sum(a.minutes for a in result.output.agenda) == minutes
    assert [a.title for a in result.output.agenda] == ["Goal and purpose", "What's working (strength)",
                                                       "Opportunities", "Commitments and next review"]
    assert not result.output.self_reflection and not result.output.questions_to_explore
    assert not result.output.guidance and not result.output.citation_ids


def test_invalid_duration_does_not_call_model():
    def call(*args):
        pytest.fail("invalid duration reached model")
    with pytest.raises(ValueError):
        coach.generate_kit(call, goal_label=None, linked_items=[], chunks=[], total_minutes=25,
                           ctx=GuardContext(mode="generate_kit"))


def test_unusable_model_agenda_uses_fallback():
    invalid = kit().model_copy(update={"agenda": []})
    result = coach.generate_kit(lambda *args: ModeResult(invalid, "model"), goal_label=None,
                                linked_items=[], chunks=[], total_minutes=30,
                                ctx=GuardContext(mode="generate_kit"))
    assert result.source == "fallback" and sum(a.minutes for a in result.output.agenda) == 30


@pytest.mark.parametrize("minutes", [20, 30, 45, 60])
@pytest.mark.parametrize("error", ["MODEL_UNAVAILABLE", "GUARD_FAILED", None])
def test_runner_fallback_discards_valid_kit(minutes, error):
    result = coach.generate_kit(lambda *args: ModeResult(kit(), "fallback", error), goal_label=None,
                                linked_items=[], chunks=[], total_minutes=minutes,
                                ctx=GuardContext(mode="generate_kit"))
    assert result.source == "fallback" and result.error == error
    assert result.output == coach._fallback(minutes)
    assert sum(item.minutes for item in result.output.agenda) == minutes
    assert not result.output.questions_to_explore and not result.output.citation_ids


def _call(kit_obj):
    return lambda *args: ModeResult(kit_obj, "model")


ITEMS = [{"item_id": "Q12", "role": "strength", "manager_driven": False},
         {"item_id": "Q07", "role": "opportunity", "manager_driven": False},
         {"item_id": "Q04", "role": "opportunity", "manager_driven": True}]


def test_sixty_minutes_is_allowed_and_options_come_from_config():
    assert 60 in coach.minutes_options()
    result = coach.generate_kit(_call(kit()), goal_label=None, linked_items=ITEMS, chunks=[], total_minutes=60,
                                ctx=GuardContext(mode="generate_kit"), ticked_items=["Q04"])
    assert sum(a.minutes for a in result.output.agenda) == 60


def test_self_reflection_dropped_when_no_ticked_item_is_manager_driven():
    result = coach.generate_kit(_call(kit()), goal_label=None, linked_items=ITEMS, chunks=[], total_minutes=30,
                                ctx=GuardContext(mode="generate_kit"), ticked_items=["Q07"])
    assert result.source == "model" and result.output.self_reflection == []
    assert result.output.questions_to_explore == []  # the Q04 question is not on a ticked topic


def test_missing_self_reflection_for_a_ticked_manager_driven_item_falls_back():
    no_reflection = kit().model_copy(update={"self_reflection": []})
    result = coach.generate_kit(_call(no_reflection), goal_label=None, linked_items=ITEMS, chunks=[],
                                total_minutes=30, ctx=GuardContext(mode="generate_kit"), ticked_items=["Q04"])
    assert result.source == "fallback" and result.error.startswith("GUARD_FAILED")


def test_the_strength_is_a_topic_only_when_ticked_and_chunks_are_trimmed():
    """OPEN_ITEMS #67 (user decision 2026-11-02): the strength may be left out of the meeting."""
    calls = []

    def call(*args):
        calls.append(args)
        return ModeResult(kit(), "model")

    chunk = {"chunk_id": "d01-p1-1", "doc": "d01", "title": "T", "page_or_section": 1, "text": "What helps?",
             "score": 3.2, "item_ids": ["Q04"]}
    coach.generate_kit(call, goal_label=None, linked_items=ITEMS, chunks=[chunk], total_minutes=30,
                       ctx=GuardContext(mode="generate_kit"), ticked_items=["Q04"])
    payload = calls[0][3]
    assert payload["ticked_items"] == ["Q04"]
    assert set(payload["chunks"][0]) == {"chunk_id", "doc", "title", "page_or_section", "text"}


def test_spec_agenda_examples():
    agenda = [AgendaItem(title=f"Part {i}", minutes=10, purpose="p") for i in range(4)]
    assert [a.minutes for a in coach._scale_agenda(agenda, 30)] == [8, 8, 7, 7]  # SPEC 13.1 test 8
    assert [a.minutes for a in coach._scale_agenda(agenda, 60)] == [15, 15, 15, 15]
    uneven = [AgendaItem(title=f"Part {i}", minutes=m, purpose="p") for i, m in enumerate([1, 1, 1, 30])]
    assert [a.minutes for a in coach._scale_agenda(uneven, 20)] == [1, 1, 1, 17]  # overshoot rule


def test_only_generate_kit_and_adjust_kit_modes():
    modes = {n for n in dir(coach) if n.endswith("_kit") and callable(getattr(coach, n))}
    assert modes == {"generate_kit", "adjust_kit"}


def test_kit_chunks_follow_spec_7_3():
    calls = []

    def search(query, item_id=None, doc=None, k=3, **kw):
        calls.append((query, item_id, doc, k))
        return [{"chunk_id": f"{doc or 'd01'}-p1-{item_id}", "text": "x", "score": 1.0}]

    # the strength is searched when it is ticked (the app ticks it unless the manager leaves it out, OPEN_ITEMS #67)
    chunks = coach.kit_chunks(ITEMS, ["Q12", "Q07"], search, {"Q12": "Learn and grow", "Q07": "Opinions count"})
    assert calls == [("Learn and grow", "Q12", None, 3), ("Opinions count", "Q07", None, 3),
                     ("state of the team conversation agenda", None, "d03", 2)]
    assert [c["chunk_id"] for c in chunks] == ["d01-p1-Q12", "d01-p1-Q07", "d03-p1-None"]
    assert all("score" not in c for c in chunks)


def test_follow_ups_keep_one_question_per_given_row():
    from agents.schemas import FollowUp

    seen = {}

    def call(agent, mode, model, payload, ctx):
        seen.update(payload)
        out = kit().model_copy(update={"follow_ups": [FollowUp(ref=0, text="What happened since?"),
                                                      FollowUp(ref=0, text="A second one"),
                                                      FollowUp(ref=5, text="No such row")]})
        return ModeResult(out, "model")

    rows = [{"kind": "decision", "item_id": "Q07", "decision_summary": "Weekly idea time"}]
    result = coach.generate_kit(call, goal_label=None, linked_items=ITEMS, chunks=[], total_minutes=30,
                                ctx=GuardContext(mode="generate_kit"), ticked_items=["Q07"], last_time=rows)
    assert seen["last_time"] == [{"ref": 0, **rows[0]}]
    assert [(f.ref, f.text) for f in result.output.follow_ups] == [(0, "What happened since?")]


def test_the_template_agenda_has_no_strength_part_when_it_is_left_out():
    titles = [a.title for a in coach._fallback(30, strength=False).agenda]
    assert "What's working (strength)" not in titles and sum(a.minutes for a in coach._fallback(30, strength=False).agenda) == 30


def test_every_agenda_part_says_what_it_is_for():
    """User request 2026-11-17: a small tag per agenda part (open, discuss, reflect, plan) so the agenda scans."""
    import pydantic
    from agents.schemas import AgendaItem

    template = coach._fallback(30, strength=True).agenda
    assert [a.kind for a in template] == ["open", "discuss", "discuss", "plan"]
    assert AgendaItem(title="t", minutes=5, purpose="p").kind == "discuss"  # a kit saved before the tag still reads
    with pytest.raises(pydantic.ValidationError):
        AgendaItem(title="t", minutes=5, purpose="p", kind="lecture")


def test_a_question_that_only_repeats_an_item_statement_is_dropped():
    """User request 2026-11-17: a Q12 statement copied from a passage is not a question to ask."""
    statement = "In the last seven days, I have received recognition or praise for doing good work."
    repeats = kit().model_copy(update={"questions_to_explore": [
        KitQuestion(item_id="Q04", text=f"Q04 {statement}", source="gallup", citation_ids=[]),
        KitQuestion(item_id="Q04", text=statement, source="gallup", citation_ids=[]),
        KitQuestion(item_id="Q04", text="What helps?", source="project", citation_ids=[])]})
    result = coach.generate_kit(_call(repeats), goal_label=None, linked_items=ITEMS, chunks=[], total_minutes=30,
                                ctx=GuardContext(mode="generate_kit"), ticked_items=["Q04"],
                                item_texts={"Q04": statement})
    assert [q.text for q in result.output.questions_to_explore] == ["What helps?"]

