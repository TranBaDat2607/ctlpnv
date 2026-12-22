"""What grill does about behaviour that nobody tests yet."""
from test_skills import SKILLS


def test_grill_protects_untested_behaviour():
    grill = " ".join(SKILLS["grill"].split())
    assert "existing behaviour that will change has no test, propose a `[preserve]` scenario" in grill
