"""How spec and plan carry on what the interview found, and how plan thinks about failure. In spec 001 two reviews in a row
found a gate that stayed blocked after something stopped halfway, and the plan had never asked for it."""
from conftest import ROOT
from test_skills import SKILLS

TEXT = {name: " ".join(text.split()) for name, text in SKILLS.items()}
CRITIC = " ".join((ROOT / "agents" / "spec-critic.md").read_text(encoding="utf-8").split())


def test_spec_keeps_who_is_affected_and_why_an_area_was_left_out():
    assert "Whoever is affected by the change stands in the spec" in TEXT["spec"]
    assert "An area that was left out keeps its reason" in TEXT["spec"]
    assert "Affected and not named" in CRITIC and "Reason that does not hold" in CRITIC


def test_plan_lets_each_step_fail():
    plan = TEXT["plan"]
    assert "What is left behind if it stops right there" in plan and "runs again, or twice at once" in plan
    assert "## Flow and failures" in SKILLS["plan"] and "Failure not followed" in CRITIC


def test_plan_compares_approaches_and_opens_areas_again():
    plan = TEXT["plan"]
    assert "Compare whole approaches first" in plan and "Do not invent a second one" in plan
    assert "each one it departs from" in plan and "the area is open again" in plan


def test_what_a_slice_needs_reaches_the_build():
    """In a trial, the format of a file stood only in the Clarifications, and the build searched all three files for it."""
    plan, build = TEXT["plan"], TEXT["build"]
    assert "`build` is not shown the Clarifications" in plan and CRITIC.count("**Lost answer:**") == 2
    assert "| Decision | Why | Alternatives considered | Slices |" in plan and "- Places:" in plan
    assert "Start at the \"Places\" of the brief" in build and "Slice not named" in CRITIC


def test_build_uses_what_spec_and_plan_hand_over():
    build = TEXT["build"]
    assert 'For each step in "Flow and failures" that this slice builds' in build
    assert "A reason can turn out wrong" in build and "Never pass over it" in build
    assert "whether it can be used as it is now" in build
    assert "A plan made in this conversation counts as agreed" in build


def test_plan_works_without_files():
    assert "write no files" in TEXT["plan"] and "no approval and no proof by the gate" in TEXT["plan"]
