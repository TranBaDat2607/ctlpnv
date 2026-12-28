"""How spec and plan carry on what the interview found, and how plan thinks about failure. In spec 001 two reviews in a row
found a gate that stayed blocked after something stopped halfway, and the plan had never asked for it."""
import re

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


def test_review_traces_the_impact_before_it_reads_the_prediction():
    impact = " ".join((ROOT / "references" / "impact.md").read_text(encoding="utf-8").split())
    assert "before you look at what was predicted" in impact and "Trace the impact yourself first" in TEXT["review"]
    assert "Read the diff first and the spec after step 1" in CRITIC
    assert all(word in impact for word in ("**Merge:**", "**Fix first:**", "**Ask first:**"))


def test_grill_and_review_use_the_same_areas():
    areas = [re.findall(r"^\| ([A-Z][a-z ]+) \|", text[text.index("| Area |"):], flags=re.M)[1:9]
             for text in (SKILLS["grill"], (ROOT / "references" / "impact.md").read_text(encoding="utf-8"))]
    assert areas[0] == areas[1] and len(areas[0]) == 8


def test_a_review_without_a_spec_does_not_take_the_purpose_from_the_code():
    general = " ".join((ROOT / "references" / "general-review.md").read_text(encoding="utf-8").split())
    assert "Never from the diff" in general and "not an agreed spec" in general
    assert "Give it none of your findings" in general and "which answer would settle it" in general
    assert "## Brief" in (ROOT / "agents" / "spec-critic.md").read_text(encoding="utf-8")


def test_plan_works_without_files():
    assert "write no files" in TEXT["plan"] and "no approval and no proof by the gate" in TEXT["plan"]
