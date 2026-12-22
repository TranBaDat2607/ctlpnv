"""Coverage says exactly what is wrong with a report, and setup tries the command out."""
import json
import sys

import conftest as c
from test_coverage import MORE, SHOP, coverage, finished, report


def test_file_with_comments_only_does_not_count(project):
    most = {number: int(number <= 8) for number in range(1, 11)}
    finished(project, coverage(report({**SHOP, "more.py": most, "notes.py": {}}), floor=80),
             {"src/more.py": MORE, "src/notes.py": "# one\n# two\n"})
    out = project.verify(ok=True)
    assert "8 of 10 changed lines covered (80%)" in out and "notes.py:" not in out


def test_report_without_project_files_is_named_as_such(project):
    finished(project, coverage(report({"elsewhere.py": {1: 1}})), {"src/more.py": MORE})
    out = project.verify(ok=False)
    assert "the coverage report names no file of this project" in out and "report is missing" not in out


def test_setup_check_tries_the_coverage_command(project):
    script = "print('the coverage tool is not installed'); raise SystemExit(3)"
    broken = {"command": [sys.executable, "-c", script, "{report}"]}
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, coverage=broken)))
    error = project.gate("check-setup", ok=False).stderr
    assert "code 3" in error and "the coverage tool is not installed" in error
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, coverage=coverage(report(SHOP)))))
    project.gate("check-setup", ok=True)
