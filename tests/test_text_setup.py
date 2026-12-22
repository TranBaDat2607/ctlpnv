"""Setup offers every setting that an optional check needs."""
from test_skills import SKILLS


def test_setup_asks_for_the_new_settings():
    setup = " ".join(SKILLS["setup"].split())
    optional = setup[setup.index("## 3. Offer the optional settings"):setup.index("## 4.")]
    for setting in ("`tests.near`", "`{changed}`", "`coverage`", "`floor`", "`flaky`", "`reruns`", "`max`", "`compare`"):
        assert setting in optional, setting
    assert "recommend" in optional.lower() and "AskUserQuestion" in optional
