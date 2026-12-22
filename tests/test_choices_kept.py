"""Optional checks do not stand in the way when nothing is wrong with them."""
import conftest as c


def test_checklist_and_flaky_need_no_setting(project):
    project.write(f"{project.spec}/spec.md", c.spec_with("checklist, flaky", c.EDGE_CASES))
    assert "is approved" in project.approve().get("systemMessage", "")


def test_changed_choice_needs_a_new_approval(project):
    project.write(f"{project.spec}/spec.md", c.spec_with("flaky"))
    project.to_red()
    project.write(f"{project.spec}/spec.md", c.SPEC)
    assert "approves again" in project.gate("green", "S1", ok=False).stderr
