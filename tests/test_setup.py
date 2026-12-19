"""check-setup tells the setup skill whether the settings really work."""
import json

import conftest as c


def test_working_settings(project):
    out = project.gate("check-setup", ok=True).stdout
    assert "1 test" in out
    assert "src/shop.py" in out and "conftest.py" in out  # listed as production code, for the developer to check


def test_suite_that_already_fails(project):
    project.write("tests/test_old.py", "def test_old():\n    assert False\n")
    assert "test_old" in project.gate("check-setup", ok=False).stderr


def test_command_without_a_report(project):
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, tests={"slice": ["true", "{report}"], "all": ["true", "{report}"]})))
    assert "no tests" in project.gate("check-setup", ok=False).stderr


def test_no_file_counts_as_a_test(project):
    files = dict(c.CONFIG["files"], tests=["spec/**"])
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, files=files)))
    assert "files.tests" in project.gate("check-setup", ok=False).stderr
