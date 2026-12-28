"""What grill does about a bug. The reasons are measured with evals/distant-cause."""
import re

from test_skills import SKILLS

GRILL = " ".join(SKILLS["grill"].split())


def test_a_request_to_fix_something_is_no_reason_to_skip_the_interview():
    description = re.search(r"description: (.*?) argument-hint:", GRILL)[1]
    assert '"Please fix it" is not a request to skip it' in description


def test_grill_looks_for_everything_else_the_cause_of_a_bug_harms():
    reading = GRILL[GRILL.index("## 1. Read before asking"):GRILL.index("## 2. Keep track of eight areas")]
    assert "follow its cause forward" in reading and "wrong today" in reading
