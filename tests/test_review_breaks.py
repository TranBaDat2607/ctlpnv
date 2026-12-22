"""Breaks count only for what they prove, and leave nothing behind."""
import json
import os
import shutil

import pytest

import conftest as c
from test_breaks import assert_refused_without_a_trace, breaks, to_green
from test_breaks_later import first_slice_done, second_slice_green

WITH_RATE = "import rate\n\n\n" + c.SHOP + "\n\ndef discount(price):\n    return price * rate.RATE\n"


def without_file(project, path, test):
    """A finished change up to green that only deletes a file; `test` is the body of its test."""
    project.approve()
    project.write("tests/test_shop.py", "import os\n" + c.TESTS_OLD + "\n\ndef test_discount():\n" + test)
    project.can_fail(ok=True)
    project.gate("red", "S1", ok=True)
    (project.root / path).unlink()
    if path.startswith("src/legacy/"):
        shutil.rmtree(project.root / "src/legacy")
    project.gate("green", "S1", ok=True)
    project.gate("break", "US1/AC1", "--file", path, "--restore", "--what", "the old file is back", ok=True)
    assert not (project.root / path).exists()


def test_break_needs_a_test_that_passes_without_it(project):
    project.to_green()
    wrong = c.SHOP_DONE.replace("price * 0.9", "price * 0.7")
    project.write("src/shop.py", wrong)
    run = project.break_code(("src/shop.py", "price * 0.7", "price * 0.8"), ok=False)
    project.write("src/shop.py", c.SHOP_DONE)
    assert_refused_without_a_trace(project, run, "tests/test_shop.py::test_discount",
                                   "does not pass on the unbroken code")


def test_folder_of_a_restored_file_is_removed_again(project):
    """Loading the module leaves compiled files in the folder, which must not keep it alive."""
    project.on_main({"src/legacy/tool.py": "OLD = True\n"})
    without_file(project, "src/legacy/tool.py", "    try:\n        import legacy.tool\n    except ImportError:\n        pass\n"
                                                "    assert not os.path.exists('src/legacy')\n")
    assert not (project.root / "src/legacy").exists()
    assert (project.root / "src").is_dir()
    project.gate("done", "S1", ok=True)


def test_restored_script_is_executable(project):
    project.write("src/tool.sh", "#!/bin/sh\n").chmod(0o755)
    project.on_main({"src/tool.sh": "#!/bin/sh\n"})
    without_file(project, "src/tool.sh", "    assert not os.access('src/tool.sh', os.X_OK)\n")
    project.gate("done", "S1", ok=True)


def dropped(project):
    """The scenario and its test are gone from the spec."""
    spec, tasks = project.read(f"{project.spec}/spec.md"), project.read(f"{project.spec}/tasks.md")
    start = spec.index("1. [new]")
    project.write(f"{project.spec}/spec.md", spec[:start] + spec[spec.index("2. [preserve]"):])
    project.write(f"{project.spec}/tasks.md", tasks.replace("- [x] US1/AC1: `tests/test_shop.py::test_discount`\n", ""))


def protected(project):
    """The scenario now describes behaviour that stays."""
    spec = project.read(f"{project.spec}/spec.md")
    project.write(f"{project.spec}/spec.md", spec.replace("1. [new]", "1. [preserve]"))


@pytest.mark.parametrize("change", [dropped, protected])
def test_break_of_a_dropped_scenario_can_be_deleted(project, change):
    first_slice_done(project)
    second_slice_green(project)
    change(project)
    assert "is approved" in project.approve().get("systemMessage", "")
    error = project.gate("done", "S2", ok=False).stderr
    line = next("- " + json.dumps(entry) for entry in breaks(project) if entry["scenario"] == "US1/AC1")
    assert "Delete this line under `## Breaks`" in error and line in error
    assert "US1/AC3" not in error
    tasks = project.read(f"{project.spec}/tasks.md")
    project.write(f"{project.spec}/tasks.md", tasks.replace(line + "\n", ""))
    project.gate("done", "S2", ok=True)


def test_personal_git_settings_do_not_matter(project):
    """Two lines move up over three equal ones. By default Git reports the two; `patience` reports the other three.

    The rate stands on line 2, so that it is not next to the lines that `patience` calls deleted.
    """
    project.on_main({"src/rate.py": "# -\n# -\n# -\n# the rate\nRATE = 0.9\n"})
    project.write("src/rate.py", "# the rate\nRATE = 0.9\n# -\n# -\n# -\n# the end\n")
    to_green(project, c.TESTS_NEW, WITH_RATE)
    project.git("config", "diff.algorithm", "patience")
    project.break_code(("src/rate.py", "RATE = 0.9", "RATE = 0.8"), ok=True)
    project.gate("done", "S1", ok=True)


def test_change_of_the_same_size_right_after_a_checkout_is_seen(project):
    """Git tells such a change from an unchanged file only by the time of its index, so a copy must keep that time."""
    rate, index, past = project.root / "src/rate.py", project.root / ".git/index", (1_700_000_000, 1_700_000_000)
    project.on_main({"src/rate.py": "RATE = 0.7\n"})
    project.write("src/rate.py", "RATE = 0.9\n")
    to_green(project, c.TESTS_NEW, WITH_RATE)
    project.git("config", "core.trustctime", "false")
    project.write("src/rate.py", "RATE = 0.7\n")
    os.utime(rate, past)
    project.git("add", "src/rate.py")
    project.write("src/rate.py", "RATE = 0.9\n")
    os.utime(rate, past)
    os.utime(index, past)
    project.break_code(("src/rate.py", "RATE = 0.9", "RATE = 0.8"), ok=True)


def test_new_test_in_a_refactor_slice_needs_a_break(project):
    project.write(f"{project.spec}/tasks.md", c.TASKS + "\n## S2 [refactor] - Tidy up\n\n"
                  "- [ ] US1/AC1: `tests/test_shop.py::test_discount`, `tests/test_free.py::test_free_stays_free`\n")
    project.to_done()
    project.write("tests/test_free.py", "import shop\n\n\ndef test_free_stays_free():\n    assert shop.discount(0) == 0\n")
    more = ("src/shop.py", "price * 0.9", "price * 0.9 + 1")
    project.can_fail(more, scenario="US1/AC1", ok=True)
    project.gate("red", "S2", ok=True)
    project.gate("green", "S2", ok=True)
    error = project.gate("done", "S2", ok=False).stderr
    assert "tests/test_free.py::test_free_stays_free" in error and "test_discount" not in error
    project.break_code(more, ok=True)
    project.gate("done", "S2", ok=True)
