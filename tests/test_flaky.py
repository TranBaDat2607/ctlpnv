"""`done` runs the tests of the slice again to find those that pass by chance."""
import json

import conftest as c


def ready_for_done(project, flaky=None):
    """The test fails on its second run only, counted from the moment the counter is set to 0."""
    counter = project.root.parent / "counter"
    counter.write_text("100")
    project.write(f"{project.spec}/spec.md", c.spec_with("flaky"))
    if flaky:
        project.write("specs/config.json", json.dumps(dict(c.CONFIG, flaky=flaky)))
    project.approve()
    project.write("tests/test_shop.py", "import pathlib\n" + c.TESTS_OLD + f"""

def test_discount():
    counter = pathlib.Path({str(counter)!r})
    counter.write_text(str(int(counter.read_text()) + 1))
    assert counter.read_text() != "2"
    assert shop.discount(100) == 90
""")
    project.can_fail(ok=True)
    project.gate("red", "S1", ok=True)
    project.write("src/shop.py", c.SHOP_DONE)
    project.gate("green", "S1", ok=True)
    project.break_code(ok=True)
    counter.write_text("0")
    return counter


def test_mixed_results_are_reported(project):
    ready_for_done(project)
    out = project.gate("done", "S1", ok=True).stdout
    assert "tests/test_shop.py::test_discount" in out and "passed 3 of 4 times" in out
    done = next(entry for entry in project.evidence() if entry["event"] == "done")
    assert done["flaky"] == {"tests/test_shop.py::test_discount": "3 of 4"}


def test_number_of_reruns_comes_from_the_settings(project):
    ready_for_done(project, {"reruns": 5})
    assert "passed 5 of 6 times" in project.gate("done", "S1", ok=True).stdout


def test_more_flaky_tests_than_allowed_block_done(project):
    counter = ready_for_done(project, {"max": 0})
    assert "passed 3 of 4 times" in project.gate("done", "S1", ok=False).stderr
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, flaky={"max": 1})))
    counter.write_text("0")
    assert "passed 3 of 4 times" in project.gate("done", "S1", ok=True).stdout
