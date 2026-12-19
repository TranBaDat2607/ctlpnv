"""`status` always names the one command that really comes next."""
import conftest as c


def following(project):
    return project.gate("status", ok=True).stdout.rsplit("Next: ", 1)[1]


def test_next_step_from_design_to_pull_request(project):
    folder = project.root / "specs/007-discount"
    plan = (folder / "plan.md").read_text()
    for name in ("spec.md", "plan.md", "tasks.md"):
        (folder / name).unlink()
    project.write("specs/007-discount/design.md", "# Design\n")
    assert following(project).startswith("/ctlpnv:grill")
    project.write("specs/007-discount/spec.md", "# Discount\n\n**Lane**: full\n")
    assert following(project).startswith("/ctlpnv:spec 007")
    project.write("specs/007-discount/spec.md", c.SPEC)
    assert following(project).startswith("/ctlpnv:plan 007")
    project.write("specs/007-discount/plan.md", plan)
    project.write("specs/007-discount/tasks.md", c.TASKS)
    assert "/ctlpnv:approve 007" in following(project)
    project.to_done()
    assert following(project).startswith("/ctlpnv:review 007")
    project.write("specs/007-discount/summary.md", "# Summary\n")
    assert following(project).startswith("/ctlpnv:explain 007")


def test_small_lane_has_no_plan(project):
    (project.root / "specs/007-discount/tasks.md").unlink()
    project.write("specs/007-discount/spec.md", c.SPEC.replace("**Lane**: full", "**Lane**: small"))
    assert following(project).startswith("/ctlpnv:spec 007")
