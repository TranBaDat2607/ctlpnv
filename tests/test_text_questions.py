"""What the skills ask the developer about. Measured in real sessions: after about 20 questions, answers became clicks on the
recommendation, so a question has to earn its place, and the skills list what they decided. How many it takes is up to Claude."""
import re

from test_skills import SKILLS

TEXT = {name: " ".join(text.split()) for name, text in SKILLS.items()}


def part(name, start, end):
    text = TEXT[name]
    return text[text.index(start):text.index(end)]


def test_the_first_question_carries_the_overview():
    """Text before a dialog gets lost: 103 of 113 dialogs in real sessions had almost none before them."""
    overview = part("grill", "**Round one always settles the frame:**", "**Later rounds")
    assert "in the question itself" in overview and "not in a file" in overview
    assert all(line in overview for line in ("Today:", "Change:", "Difficult part:", "Left out:", "Stays:"))


def test_a_chosen_option_needs_no_second_confirmation():
    """In a trial, Claude asked for a typed sentence of acceptance and stopped the work until it came."""
    assert "One answer is enough" in part("grill", "## 3. Ask in rounds", "**Think first.**")


def test_a_question_has_to_earn_its_place():
    rule = part("grill", "**A question has to earn its place.**", "A round contains")
    assert "changes what the user gets, or is hard to undo" in rule and "could reasonably choose differently" in rule
    for name in ("grill", "spec", "plan"):
        assert "loses data, money, security or privacy when it is wrong is always a question" in TEXT[name], name


def test_an_open_question_is_written_down_before_it_is_asked():
    """The gate refuses an approval while the marker is there."""
    for name in ("grill", "spec", "plan"):
        assert re.search(r"Before you ask,.{0,40} write each question into `spec.md`", TEXT[name]), name


def test_the_developer_thinks_first_about_the_most_important_decisions():
    rule = part("grill", "**Think first.**", "## 4.")
    assert "learns most about this system" in rule and "without a recommendation" in rule


def test_no_skill_fixes_how_many_questions_or_options_there_are():
    """That is up to Claude (ADR-26). One question at a time is an order, not a number."""
    number = r"(?:one|two|three|four|five|six|seven|eight|\d+)"
    fixed = re.compile(rf"\b(?:{number} (?:to|or) {number}|(?:at most|up to|at least) {number}|two|three|four|five|six|seven|eight)"
                       r"(?: \w+)? (?:questions?|options?|answers?|designs)\b", re.I)
    assert {name: fixed.findall(text) for name, text in TEXT.items() if fixed.search(text)} == {}


def test_what_claude_decides_is_recorded_and_shown():
    for name in ("grill", "spec", "plan"):
        assert "(decided for the developer)" in TEXT[name], name
    for name in ("spec", "plan"):
        assert "**Decided for you**: a numbered list of at most seven" in TEXT[name], name


def test_build_stops_only_for_decisions_that_matter():
    rule = part("build", "**A missing decision", "**When a `GATE` command refuses")
    assert "changes what the user gets" in rule and "hard to undo" in rule and "(decided while building)" in rule


def test_review_ends():
    review = TEXT["review"]
    assert "Minor findings are not questions" in review and "five most useful" in review
    assert "After three reviews" in review and "rethink the approach" in review
    assert "covers only what changed since the last review" in review
    assert "every other place with the same mistake" in review
