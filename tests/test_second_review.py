"""Findings of the second review: breaks that were impossible, names of tests, and files with the same name."""
import os

import pytest

import conftest as c
from test_breaks import breaks, to_green
from test_coverage import HALF, MORE, SHOP, coverage, finished as finished_with_coverage
from test_missing_tests import KEEP, finished
from test_review_missing import tool

# Runs pytest and reports one test by a title, as tools for other languages do.
TITLES = """import pathlib, subprocess, sys
report, *files = sys.argv[1:]
code = subprocess.call([sys.executable, '-m', 'pytest', '-q', '-p', 'no:cacheprovider', '--junitxml=' + report, *files])
file = pathlib.Path(report)
file.write_text(file.read_text().replace('test_handles', 'handles [a::b] well'))
sys.exit(code)
"""
HANDLES = "\n\ndef test_handles():\n    pass\n"
TOOLS_SRC = "a = 1\nb = 2\nc = 3\n"
TOOLS_LIB = "a = 1\n\nc = 3\nd = 4\n"


def restore(project, path, ok):
    return project.gate("break", "US1/AC1", "--file", path, "--restore", "--what", "the old version is back", ok=ok)


def to_red(project, body):
    """Up to red; `body` is the body of the test for the new behaviour."""
    project.approve()
    project.write("tests/test_shop.py", "import os\n" + c.TESTS_OLD + "\n\ndef test_discount():\n" + body)
    project.can_fail(ok=True)
    project.gate("red", "S1", ok=True)


def test_file_of_a_folder_that_is_a_file_now_is_refused(project):
    project.on_main({"src/data/x.txt": "old\n"})
    to_red(project, "    assert os.path.isfile('src/data')\n")
    (project.root / "src/data/x.txt").unlink()
    (project.root / "src/data").rmdir()
    project.write("src/data", "new\n")
    project.gate("green", "S1", ok=True)
    error = restore(project, "src/data/x.txt", ok=False).stderr
    assert error.startswith("ctlpnv: src/data/x.txt") and "cannot be brought back" in error
    assert project.read("src/data") == "new\n"
    assert breaks(project) == []
    assert "S1: green" in project.gate("status", ok=True).stdout


def test_break_in_a_file_that_git_treats_as_binary(project):
    project.on_main({".gitattributes": "src/shop.py binary\n"})
    project.to_green()
    project.break_code(ok=True)
    assert [entry["old"] for entry in breaks(project)] == ["price * 0.9"]
    project.gate("done", "S1", ok=True)


def test_changed_file_mode_is_broken_by_the_old_version(project):
    project.on_main({"src/tool.sh": "#!/bin/sh\n"})
    to_red(project, "    assert os.access('src/tool.sh', os.X_OK)\n")
    (project.root / "src/tool.sh").chmod(0o755)
    project.gate("green", "S1", ok=True)
    assert "src/shop.py" in restore(project, "src/shop.py", ok=False).stderr  # this spec did not change it
    restore(project, "src/tool.sh", ok=True)
    assert os.access(project.root / "src/tool.sh", os.X_OK)
    project.gate("done", "S1", ok=True)
    assert os.access(project.root / "src/tool.sh", os.X_OK)
    assert "PASSED" in project.verify(ok=True)


def test_break_after_a_commit_on_the_target_branch(project):
    project.git("checkout", "-q", "main")
    project.to_green()
    project.commit()
    assert "line 2 of src/shop.py" in project.break_code(c.BREAK, ok=False).stderr
    project.break_code(ok=True)
    project.gate("done", "S1", ok=True)


def test_tests_in_a_class_are_found_at_every_step(project):
    project.on_main({"tests/test_old.py": KEEP + "\n\nclass TestOld:\n    def test_gone(self):\n        pass\n"})
    project.write("tests/test_old.py", KEEP)
    project.write(f"{project.spec}/spec.md",
                  c.SPEC + "\n## Removed tests\n\n- `tests/test_old.py::TestOld::test_gone` - not needed\n")
    project.write(f"{project.spec}/tasks.md", c.TASKS.replace("::test_discount`", "::TestDiscount::test_discount`"))
    to_green(project, c.TESTS_OLD + "\n\nclass TestDiscount:\n    def test_discount(self):\n"
                                    "        assert shop.discount(100) == 90\n")
    assert "tests/test_shop.py::TestDiscount::test_discount" in project.break_code(ok=True).stdout
    project.gate("done", "S1", ok=True)
    assert "tests.test_old.TestOld::test_gone - not needed" in project.verify(ok=True)


def test_title_with_colons_in_the_middle(project):
    project.settings(tests=tool(TITLES))
    finished(project, {"tests/test_old.py": KEEP + HANDLES}, {"tests/test_old.py": KEEP},
             "`tests/test_old.py::handles [a::b] well` - not needed")
    assert "handles [a::b] well - not needed" in project.verify(ok=True)


def two_folders(first, second):
    """A report that names `tools.py` twice, without saying which source folder is meant, and other files once."""
    classes = "".join(f'<class filename="{name}"><lines>'
                      + "".join(f'<line number="{number}" hits="{hits}"/>' for number, hits in lines.items())
                      + "</lines></class>" for name, lines in (("tools.py", first), ("tools.py", second), ("more.py", HALF),
                                                                      *SHOP.items()))
    return ("<coverage><sources><source>src</source><source>lib</source></sources><packages><package><classes>"
            f"{classes}</classes></package></packages></coverage>")


@pytest.mark.parametrize("second, total", [
    ({1: 1, 3: 0, 4: 0}, "10 of 16 changed lines covered (62%)"),
    ({1: 1, 3: 0}, "10 of 15 changed lines covered (66%)")], ids=["fits one", "the other is settled"])
def test_same_name_in_two_source_folders(project, second, total):
    """Line 2 of lib/tools.py is blank, and src/tools.py has no line 4."""
    finished_with_coverage(project, coverage(two_folders(second, {1: 1, 2: 1, 3: 1})),
                           {"src/tools.py": TOOLS_SRC, "lib/tools.py": TOOLS_LIB, "src/more.py": MORE})
    out = project.verify(ok=True)
    assert total in out and "not measured" not in out
    assert "lib/tools.py: 3" in out and "in src/tools.py" not in out


def test_same_name_that_fits_both_is_not_measured(project):
    finished_with_coverage(project, coverage(two_folders({1: 1, 3: 0}, {1: 1, 3: 1})),
                           {"src/tools.py": TOOLS_SRC, "lib/tools.py": TOOLS_LIB, "src/more.py": MORE})
    out = project.verify(ok=True)
    assert "6 of 10 changed lines covered (60%)" in out
    assert "not measured: lib/tools.py, src/tools.py" in out
