"""A complete checklist is no obstacle."""
import conftest as c


def test_complete_checklist_allows_approval(project):
    project.write(f"{project.spec}/spec.md", c.spec_with("checklist", c.EDGE_CASES))
    assert "is approved" in project.approve().get("systemMessage", "")
