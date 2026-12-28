"""How grill keeps an overview of what has been looked at, and why it needs no file for that."""
import re

from test_skills import SKILLS

RAW = SKILLS["grill"]
GRILL = " ".join(RAW.split())


def part(start, end):
    return GRILL[GRILL.index(start):GRILL.index(end)]


def test_every_change_is_examined_in_all_areas():
    table = RAW[RAW.index("| Area |"):RAW.index("Each area has a state")]
    assert len(re.findall(r"^\| (?!Area|---)", table, flags=re.M)) == 8
    assert "whatever its size" in part("## 2.", "## 3.")


def test_an_answer_can_open_a_closed_area_again():
    """An area is closed for a reason. When an answer ends the reason, the area is open."""
    areas = part("## 2.", "## 3.")
    assert "what that state rests on" in areas and "After every round of answers" in areas
    assert "makes its area open again" in areas and "names another feature or system, read that part" in areas
    assert "no area is open and the last answers opened none" in areas


def test_the_interview_needs_no_file():
    """Files are notes for long work. A small change goes through the same interview without them."""
    assert "leaving them out shortens no step" in GRILL
    assert "Skip this step if the developer builds right away" in part("## 4.", "## 5.")
    assert "spec.md" not in part("## 2.", "## 3.")


def test_building_right_away_is_chosen_and_still_starts_with_a_test():
    finish = GRILL[GRILL.index("## 5."):]
    assert "only if the developer chose it" in finish and "see it fail" in finish and "no proof by the gate" in finish
