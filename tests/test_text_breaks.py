"""What the instructions say about breaks of the new code."""
from test_skills import SKILLS


def test_build_and_review_describe_breaks():
    build, review = (" ".join(SKILLS[name].split()) for name in ("build", "review"))
    assert "GATE break US1/AC1 --file" in build
    assert "scripts/gate.py break *)" in build, "the command must be permitted"
    assert "makes the result wrong instead of crashing" in build
    assert "List every break" in review and "what it changed" in review
