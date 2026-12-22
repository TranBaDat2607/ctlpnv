"""The checklist asks for an answer to each of the seven cases people forget."""
import conftest as c
from test_choices import refusal


def test_missing_dimension_blocks_approval(project):
    cases = {name: answer for name, answer in c.EDGE_CASES.items() if name != "no permission"}
    reason = refusal(project, c.spec_with("checklist", cases))
    assert "no permission" in reason and "old data" not in reason


def test_unknown_scenario_blocks_approval(project):
    reason = refusal(project, c.spec_with("checklist", dict(c.EDGE_CASES, **{"old data": "US1/AC1, US1/AC9"})))
    assert "old data" in reason and "US1/AC9" in reason


def test_does_not_apply_needs_a_reason(project):
    for answer in ("does not apply", "does not apply -"):
        reason = refusal(project, c.spec_with("checklist", dict(c.EDGE_CASES, **{"old data": answer})))
        assert "old data" in reason and "reason" in reason
