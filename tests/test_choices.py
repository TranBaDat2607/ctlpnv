"""A spec can only switch on checks that exist and that the project can run."""
import conftest as c


def refusal(project, spec):
    project.write(f"{project.spec}/spec.md", spec)
    answer = project.approve()
    assert answer.get("decision") == "block", answer
    return answer["reason"]


def test_coverage_without_a_command_cannot_be_chosen(project):
    reason = refusal(project, c.spec_with("coverage"))
    assert "coverage" in reason and "not configured" in reason


def test_unknown_check_is_refused_with_the_known_ones(project):
    reason = refusal(project, c.spec_with("flaky, speed"))
    assert "speed" in reason and "checklist, coverage, flaky" in reason
