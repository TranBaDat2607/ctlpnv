"""Optional checks do not stand in the way when nothing is wrong with them."""
import conftest as c


def test_checklist_and_flaky_need_no_setting(project):
    project.write(f"{project.spec}/spec.md", c.spec_with("checklist, flaky", c.EDGE_CASES))
    assert "is approved" in project.approve().get("systemMessage", "")


def test_changed_choice_closes_the_code_again(project):
    project.write(f"{project.spec}/spec.md", c.spec_with("flaky"))
    project.to_red()
    assert project.edit("src/shop.py")[0] is None
    project.write(f"{project.spec}/spec.md", c.SPEC)
    decision, reason = project.edit("src/shop.py")
    assert decision == "deny" and "approve" in reason
