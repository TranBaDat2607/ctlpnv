"""How a spec comes to its optional checks."""
from test_skills import SKILLS


def test_grill_asks_for_the_optional_checks_in_round_one():
    grill = " ".join(SKILLS["grill"].split())
    round_one = grill[grill.index("**Round one always settles the frame:**"):grill.index("**Later rounds")]
    assert all(word in round_one for word in ("optional checks", "`checklist`", "`coverage`", "`flaky`", "risk"))
    assert "**Checks**:" in round_one
