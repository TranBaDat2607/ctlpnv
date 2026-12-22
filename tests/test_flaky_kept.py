"""What stays as it is, whether or not a project offers optional checks."""
import json
import sys

import conftest as c


def test_done_runs_no_check_that_was_not_chosen(project):
    """The settings offer coverage and reruns, but the spec asks for neither."""
    marks = project.root.parent / "marks"

    def leave(mark):
        return [sys.executable, "-c", f"open({str(marks)!r}, 'a').write('{mark}\\n')"]

    project.write("specs/config.json", json.dumps(dict(
        c.CONFIG, lint=leave("linter"), coverage={"command": leave("coverage") + ["{report}"]}, flaky={"reruns": 3})))
    project.write("tests/test_far.py", f"def test_far():\n    open({str(marks)!r}, 'a').write('far test\\n')\n")
    project.approve()
    project.write("tests/test_shop.py", c.TESTS_NEW.replace(
        "    assert shop.discount", f"    open({str(marks)!r}, 'a').write(f'price {{shop.discount(100):.0f}}\\n')\n"
                                    "    assert shop.discount"))
    project.can_fail(ok=True)
    project.gate("red", "S1", ok=True)
    project.write("src/shop.py", c.SHOP_DONE)
    project.gate("green", "S1", ok=True)
    project.record_break()
    marks.write_text("")
    project.gate("done", "S1", ok=True)
    seen = marks.read_text().splitlines()
    assert seen.count("price 90") == 1, "the slice's test ran again on unbroken code"
    assert sorted(mark for mark in seen if not mark.startswith("price")) == ["far test", "linter"]


def test_verify_does_not_rerun(project):
    """The new test stands in a new file, so that only the full suite runs it on the finished code."""
    marks = project.root.parent / "marks"
    project.write(f"{project.spec}/spec.md", c.spec_with("flaky"))
    project.write(f"{project.spec}/tasks.md", c.TASKS.replace("test_shop.py::test_discount", "test_new.py::test_discount"))
    project.approve()
    project.write("tests/test_new.py", "import shop\n\n\ndef test_discount():\n    price = shop.discount(100)\n"
                                       f"    open({str(marks)!r}, 'a').write(f'{{price:.0f}}\\n')\n    assert price == 90\n")
    project.can_fail(ok=True)
    project.gate("red", "S1", ok=True)
    project.write("src/shop.py", c.SHOP_DONE)
    project.gate("green", "S1", ok=True)
    project.record_break()
    project.gate("done", "S1", ok=True)
    marks.write_text("")
    project.verify(ok=True)
    assert marks.read_text().splitlines().count("90") == 1
