"""A command for nearby tests changes when a broken test is found, not whether."""
import conftest as c

BROKEN = "import shop\n\n\ndef test_names():\n    assert not hasattr(shop, 'discount')\n"


def with_nearby_tests(project, broken):
    """`broken` passes on main and fails with the discount."""
    project.on_main({"tests/near/test_near.py": "def test_near():\n    pass\n", broken: BROKEN})
    project.settings(tests=dict(c.CONFIG["tests"], near=c.PYTEST + ["tests/near"]))
    project.to_green()
    project.record_break()


def test_done_refuses_a_broken_nearby_test(project):
    with_nearby_tests(project, "tests/near/test_names.py")
    assert "test_names" in project.gate("done", "S1", ok=False).stderr


def test_verify_finds_a_broken_distant_test(project):
    with_nearby_tests(project, "tests/test_far.py")
    assert "test_names" in project.verify(ok=False)
