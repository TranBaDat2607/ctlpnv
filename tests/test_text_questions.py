"""How much the skills ask of the developer. Measured in real sessions: after about 20 questions, answers became clicks on
the recommendation, so the skills ask less, explain with each question, and list what they decided."""
from test_skills import SKILLS

TEXT = {name: " ".join(text.split()) for name, text in SKILLS.items()}


def part(name, start, end):
    text = TEXT[name]
    return text[text.index(start):text.index(end)]


def test_every_question_brings_its_own_short_context():
    rule = part("grill", "**Ask with the AskUserQuestion tool**", "## 1.")
    assert "The question comes first, then two or three short sentences of context" in rule


def test_the_first_question_carries_the_overview():
    """Text before a dialog gets lost: 103 of 113 dialogs in real sessions had almost none before them."""
    overview = part("grill", "**Round one always settles the frame:**", "**Later rounds")
    assert "in the question itself" in overview and "not in a file" in overview
    assert all(line in overview for line in ("Today:", "Change:", "Difficult part:", "Left out:", "Stays:"))


def test_a_chosen_option_needs_no_second_confirmation():
    """In a trial, Claude asked for a typed sentence of acceptance and stopped the work until it came."""
    assert "One answer is enough" in part("grill", "## 3. Ask in rounds", "**Think first.**")


def test_questions_before_the_approval_have_one_shared_limit():
    limit = part("grill", "**Few questions.**", "- `header`")
    assert "4 questions in the small lane and 8 in the full lane" in limit
    assert "together with `spec` and `plan`" in limit and "Count the `- Q:` lines" in limit
    assert "loses data, money, security or privacy" in limit, "a dangerous choice may go over the limit"
    for name in ("spec", "plan"):
        assert "4 questions in the small lane and 8 in the full lane" in TEXT[name] or "8 questions" in TEXT[name], name


def test_the_developer_thinks_first_about_the_most_important_decisions():
    assert "at most two" in part("grill", "**Think first.**", "## 4.")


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
