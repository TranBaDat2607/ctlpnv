"""The search for missing tests copes with unusual changes and unusual test tools."""
import shutil
import subprocess
import sys

import pytest

import conftest as c
from test_missing_tests import GONE, KEEP, failures, finished

STAY = "def test_stay():\n    pass\n"
CASES = "import pytest\n\n\n@pytest.mark.parametrize('text', {})\ndef test_x(text):\n    pass\n"

# Reports every file as one test that is named by the path of the file.
BY_PATH = """import sys
report, *files = sys.argv[1:]
cases = ''.join(f'<testcase name="{file}"/>' for file in files)
open(report, 'w').write(f'<testsuite>{cases}</testsuite>')
"""

# Leaves files that cannot be loaded out of its report, and writes none if nothing is left.
SILENT = """import pathlib, sys
report, *files = sys.argv[1:]
good = [file for file in files if 'nowhere' not in pathlib.Path(file).read_text()]
cases = ''.join(f'<testcase classname="{file[:-3].replace("/", ".")}" name="test_keep"/>' for file in good)
if good:
    open(report, 'w').write(f'<testsuite>{cases}</testsuite>')
sys.exit(len(good) < len(files))
"""


def tool(script):
    """Settings whose slice command is this script; the full run stays with pytest."""
    return dict(c.CONFIG["tests"], slice=[sys.executable, "-c", script, "{report}", "{files}"])


def without_spec(project, before, after, **settings):
    """A branch that only changes test files and has no spec."""
    project.on_main(before)
    if settings:
        project.settings(**settings)
    shutil.rmtree(project.root / project.spec)
    for path, text in after.items():
        if text is None:
            (project.root / path).unlink()
        else:
            project.write(path, text)


@pytest.mark.parametrize("before, after", [
    ({"src/data": "x\n"}, {"src/data": None, "src/data/x.txt": "x\n"}),
    ({"src/data/x.txt": "x\n"}, {"src/data/x.txt": None, "src/data": "x\n"})], ids=["to a folder", "to a file"])
def test_file_that_became_a_folder(project, before, after):
    project.on_main(before)
    for path, text in after.items():
        if text is None:
            (project.root / path).unlink()
            if path == "src/data/x.txt":
                (project.root / "src/data").rmdir()
        else:
            project.write(path, text)
    project.to_done()
    assert "PASSED" in project.verify(ok=True)
    assert "All slices are done" in project.gate("status", ok=True).stdout


def test_moved_submodule(project):
    library = project.root / "vendor/lib"

    def in_library(*args):
        subprocess.run(["git", "-c", "user.name=Dev", "-c", "user.email=dev@example.com", *args], cwd=library, check=True,
                       capture_output=True)

    library.mkdir(parents=True)
    in_library("init", "-q", "-b", "main")
    in_library("commit", "-q", "--allow-empty", "-m", "one")
    project.git("checkout", "-q", "main")
    project.git("add", "vendor/lib")
    project.git("commit", "-q", "-m", "a library")
    project.git("checkout", "-q", "discount")
    project.git("merge", "-q", "main")
    in_library("commit", "-q", "--allow-empty", "-m", "two")
    project.to_done()
    assert "PASSED" in project.verify(ok=True)
    assert "All slices are done" in project.gate("status", ok=True).stdout


def test_command_that_runs_folders(project):
    project.settings(tests=dict(c.CONFIG["tests"], slice=c.PYTEST + ["{dirs}"]),
                     files=dict(c.CONFIG["files"], tests=["tests/**", "more/**"]))
    finished(project, {"more/test_old.py": KEEP, "more/test_other.py": STAY}, {"more/test_old.py": None},
             "`more/test_old.py::test_keep` - not needed")
    out = project.verify(ok=True)
    assert "more.test_old::test_keep - not needed" in out and "test_stay" not in out


def test_repaired_test_file_without_spec_follows_missing_spec(project):
    without_spec(project, {"tests/test_bad.py": "import nowhere\n"}, {"tests/test_bad.py": KEEP})
    out = project.verify(ok=True)
    assert any(line.startswith("warning: tests/test_bad.py could not be compared") for line in out.splitlines())
    project.settings(missing_spec="block")
    project.write("docs/note.md", "One more commit.\n")
    assert "tests/test_bad.py could not be compared" in failures(project.verify(ok=False))


def test_listed_file_that_cannot_be_compared(project):
    finished(project, {"tests/test_bad.py": "import nowhere\n"}, {"tests/test_bad.py": KEEP},
             "`tests/test_bad.py` - it never ran before")
    assert "tests/test_bad.py - it never ran before" in project.verify(ok=True)


def test_deleted_test_named_by_its_path(project):
    without_spec(project, {"tests/test_old.py": KEEP}, {"tests/test_old.py": None}, tests=tool(BY_PATH),
                 missing_spec="block")
    assert "tests/test_old.py ran before this change" in failures(project.verify(ok=False))


def test_file_left_out_of_the_joint_report(project):
    without_spec(project, {"tests/test_bad.py": "import nowhere\n", "tests/test_old.py": KEEP + GONE},
                 {"tests/test_bad.py": KEEP, "tests/test_old.py": KEEP}, tests=tool(SILENT), missing_spec="block")
    failed = failures(project.verify(ok=False))
    assert "tests/test_bad.py could not be compared" in failed and failed.count("FAILED") == 1


def test_case_with_colons_in_its_name(project):
    finished(project, {"tests/test_old.py": CASES.format(["a::b", "c"])}, {"tests/test_old.py": KEEP},
             "`tests/test_old.py::test_x[a::b]` - not needed")
    failed = failures(project.verify(ok=False))
    assert "test_x[c]" in failed and "test_x[a::b]" not in failed
    project.write("tests/test_old.py", CASES.format(["c"]))
    assert "test_x[a::b] - not needed" in project.verify(ok=True)
