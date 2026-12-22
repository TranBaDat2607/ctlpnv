"""`done` runs the tests near the change; the full suite waits for verify."""
import json
import sys

import pytest

import conftest as c

EMPTY = '<testsuites><testsuite name="near" tests="0"/></testsuites>'
SCRIPT = """import json, sys
marks, report, text, *changed = sys.argv[1:]
open(marks, 'a').write('near ' + json.dumps(changed) + '\\n')
if text:
    open(report, 'w').write(text)
"""


@pytest.fixture
def marks(project):
    """Who ran: a test far away, the linter or the command for nearby tests."""
    file = project.root.parent / "marks"
    project.on_main({"tests/test_far.py": f"def test_far():\n    open({str(file)!r}, 'a').write('far\\n')\n"})
    return file


def with_nearby_command(project, marks, report):
    near = [sys.executable, "-c", SCRIPT, str(marks), "{report}", report, "{changed}"]
    lint = [sys.executable, "-c", f"open({str(marks)!r}, 'a').write('linter\\n')"]
    project.settings(tests=dict(c.CONFIG["tests"], near=near), lint=lint)


ONE = '<testsuites><testsuite name="near"><testcase classname="near" name="test_near"/></testsuite></testsuites>'


def test_done_runs_nearby_tests_only(project, marks):
    with_nearby_command(project, marks, ONE)
    project.to_green()
    project.break_code(ok=True)
    marks.write_text("")
    out = project.gate("done", "S1", ok=True).stdout
    assert [line.split()[0] for line in marks.read_text().splitlines()] == ["near", "linter"]
    assert "the full suite runs at review" in out


def test_nearby_command_receives_the_changed_files(project, marks):
    project.on_main({"src/gone.py": "x = 1\n", "src/same.py": "x = 1\n"})
    with_nearby_command(project, marks, ONE)
    project.to_green()
    (project.root / "src/gone.py").unlink()
    project.write("src/extra.py", "x = 1\n")
    project.break_code(ok=True)
    marks.write_text("")
    project.gate("done", "S1", ok=True)
    changed = json.loads(marks.read_text().splitlines()[0].removeprefix("near "))
    assert sorted(changed) == ["src/extra.py", "src/shop.py", "tests/test_shop.py"]


def test_no_nearby_tests_is_noted(project, marks):
    with_nearby_command(project, marks, EMPTY)
    project.to_green()
    project.break_code(ok=True)
    assert "there are no nearby tests" in project.gate("done", "S1", ok=True).stdout


def test_missing_nearby_report_is_refused(project, marks):
    with_nearby_command(project, marks, "")
    project.to_green()
    project.break_code(ok=True)
    assert "report is missing" in project.gate("done", "S1", ok=False).stderr
