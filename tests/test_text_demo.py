"""The skill demo runs the product itself, at any time, and proves nothing it has not seen."""
from test_skills import SKILLS

DEMO = " ".join(SKILLS["demo"].split())
HEADER = SKILLS["demo"].split("---")[1]


def test_demo_can_be_called_at_any_time():
    """It needs no spec, no setup and no finished slice, and no other step has to come before it."""
    assert "disable-model-invocation" not in HEADER
    assert "No step has to come before it" in DEMO and "Nothing named" in DEMO
    assert "Not built yet" in DEMO


def test_the_expected_result_does_not_come_from_the_code():
    assert "Never take it from the code" in DEMO and "before you run" in DEMO


def test_automated_tests_do_not_count_as_a_demonstration():
    assert "A passing test is not a demonstration" in DEMO


def test_demo_harms_nothing_and_repairs_nothing():
    assert "Never touch real data" in DEMO and "Change no code" in DEMO
    assert "stop only what you started" in DEMO


def test_what_was_not_tried_is_never_reported_as_working():
    assert all(f"**{result}**" in DEMO for result in ("Works", "Does not work", "Not tried"))
    assert "The developer decides" in DEMO


def test_the_whole_project_has_no_fixed_number_of_scenarios():
    whole = DEMO[DEMO.index("## The whole project"):]
    assert "no fixed number of scenarios" in whole and "List every function first" in whole
    assert "docs/scenarios.md" in whole and "goes on with what has no result" in whole
    assert "Never call the list complete" in whole
