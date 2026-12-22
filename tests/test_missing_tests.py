"""verify compares the changed test files with the merge base, so that no test disappears unseen."""
import json
import shutil

import conftest as c

KEEP = "def test_keep():\n    pass\n"
GONE = "\n\ndef test_gone():\n    pass\n"
CASES = "import pytest\n\n\n@pytest.mark.parametrize('n', [1, 2])\ndef test_x(n):\n    pass\n"
SKIPPED = "\n\n@pytest.mark.skip\ndef test_gone():\n    pass\n"


def finished(project, before, after, removed=""):
    """A finished change that also turned the test files `before` into `after`; None deletes a file."""
    project.on_main(before)
    if removed:
        project.write(f"{project.spec}/spec.md", c.SPEC + f"\n## Removed tests\n\n- {removed}\n")
    for path, text in after.items():
        if text is None:
            (project.root / path).unlink()
        else:
            project.write(path, text)
    project.to_done()


def failures(out):
    return "\n".join(line for line in out.splitlines() if line.startswith("FAILED"))


def test_deleted_test_fails(project):
    finished(project, {"tests/test_old.py": KEEP + GONE}, {"tests/test_old.py": KEEP})
    failed = failures(project.verify(ok=False))
    assert "tests.test_old::test_gone" in failed and "test_keep" not in failed


def test_deleted_test_outside_the_full_run_is_reported_alone(project):
    """Slow tests are not part of the full command, so only the comparison can miss them."""
    project.settings(tests=dict(c.CONFIG["tests"], all=c.PYTEST + ["tests"]),
                     files=dict(c.CONFIG["files"], tests=["tests/**", "slow/**"]))
    finished(project, {"slow/test_slow.py": KEEP + GONE}, {"slow/test_slow.py": KEEP})
    failed = failures(project.verify(ok=False))
    assert "slow.test_slow::test_gone" in failed and failed.count("FAILED") == 1


def test_newly_skipped_test_fails(project):
    finished(project, {"tests/test_old.py": KEEP + GONE}, {"tests/test_old.py": "import pytest\n\n\n" + KEEP + SKIPPED})
    assert "tests.test_old::test_gone" in failures(project.verify(ok=False))


def test_deleted_failing_test_fails(project):
    finished(project, {"tests/test_old.py": KEEP + GONE.replace("pass", "assert False")}, {"tests/test_old.py": KEEP})
    assert "tests.test_old::test_gone" in failures(project.verify(ok=False))


def test_renamed_test_is_reported_by_its_old_name(project):
    finished(project, {"tests/test_old.py": GONE}, {"tests/test_old.py": GONE.replace("gone", "renamed")})
    failed = failures(project.verify(ok=False))
    assert "tests.test_old::test_gone" in failed and "test_renamed" not in failed


def test_listed_removal_passes_and_shows_its_reason(project):
    finished(project, {"tests/test_old.py": KEEP + GONE}, {"tests/test_old.py": None},
             "`tests/test_old.py::test_gone` - replaced by test_total_rounding\n"
             "- `tests/test_old.py::test_keep` - no longer needed")
    out = project.verify(ok=True)
    assert "tests.test_old::test_gone" in out and "replaced by test_total_rounding" in out


def test_entry_does_not_excuse_a_twin_in_another_file(project):
    finished(project, {"tests/test_old.py": KEEP + GONE, "tests/test_twin.py": KEEP + GONE},
             {"tests/test_old.py": KEEP, "tests/test_twin.py": KEEP}, "`tests/test_old.py::test_gone` - not needed")
    failed = failures(project.verify(ok=False))
    assert "tests.test_twin::test_gone" in failed and "tests.test_old::test_gone" not in failed


def test_removal_without_reason_blocks_approval(project):
    project.write(f"{project.spec}/spec.md", c.SPEC + "\n## Removed tests\n\n- `tests/test_old.py::test_gone`\n")
    answer = project.approve()
    assert answer.get("decision") == "block", answer
    assert "tests/test_old.py::test_gone" in answer["reason"] and "reason" in answer["reason"]


def test_branch_without_spec_follows_missing_spec(project):
    project.on_main({"tests/test_old.py": KEEP + GONE})
    shutil.rmtree(project.root / project.spec)
    project.write("tests/test_old.py", KEEP)
    out = project.verify(ok=True)
    assert "warning" in out and "tests.test_old::test_gone" in out
    project.settings(missing_spec="block")
    project.write("docs/note.md", "One more commit.\n")
    assert "tests.test_old::test_gone" in failures(project.verify(ok=False))


def test_switched_off_comparison_is_announced(project):
    project.settings(verify={"compare": False})
    finished(project, {"tests/test_old.py": KEEP + GONE}, {"tests/test_old.py": KEEP})
    out = project.verify(ok=True)
    assert "the missing-test check did not run" in out and "test_gone" not in out


def test_listed_skip_passes_and_shows_its_reason(project):
    finished(project, {"tests/test_old.py": KEEP + GONE}, {"tests/test_old.py": "import pytest\n\n\n" + KEEP + SKIPPED},
             "`tests/test_old.py::test_gone` - service is down until March")
    out = project.verify(ok=True)
    assert "tests.test_old::test_gone" in out and "service is down until March" in out


def test_entry_covers_all_cases_or_one(project):
    finished(project, {"tests/test_old.py": CASES + "\n\n" + KEEP}, {"tests/test_old.py": KEEP},
             "`tests/test_old.py::test_x[1]` - not needed")
    failed = failures(project.verify(ok=False))
    assert "test_x[2]" in failed and "test_x[1]" not in failed
    project.write(f"{project.spec}/spec.md", project.read(f"{project.spec}/spec.md").replace("test_x[1]", "test_x"))
    project.approve()
    project.verify(ok=True)


def test_broken_comparison_fails(project):
    finished(project, {"tests/test_old.py": "import os\n\nos._exit(3)\n"}, {"tests/test_old.py": KEEP})
    failed = failures(project.verify(ok=False))
    assert "could not be compared with the merge base" in failed and "tests/test_old.py" in failed


def test_file_broken_on_the_merge_base_does_not_hide_the_others(project):
    finished(project, {"tests/test_bad.py": "import nowhere\n", "tests/test_old.py": KEEP + GONE},
             {"tests/test_bad.py": KEEP, "tests/test_old.py": KEEP})
    failed = failures(project.verify(ok=False))
    assert "could not be compared with the merge base" in failed and "tests/test_bad.py" in failed
    assert "tests.test_old::test_gone" in failed


def test_only_changed_test_files_run_on_the_merge_base(project):
    marks = project.root.parent / "marks"
    texts = {f"tests/test_{name}.py": "import shop\n\n\ndef test_it():\n    kind = 'new' if hasattr(shop, 'discount') else 'old'\n"
                                      f"    open({str(marks)!r}, 'a').write('{name} ' + kind + '\\n')\n"
             for name in ("one", "two", "three")}
    finished(project, texts, {"tests/test_one.py": texts["tests/test_one.py"] + "    assert True\n"})
    marks.write_text("")
    project.verify(ok=True)
    seen = marks.read_text().splitlines()
    assert "one old" in seen
    assert "two old" not in seen and "three old" not in seen


def test_helper_without_tests_is_only_named(project):
    finished(project, {"tests/helper.py": "x = 1\n", "tests/data.json": json.dumps([1])},
             {"tests/helper.py": "x = 2\n", "tests/data.json": json.dumps([2])})
    out = project.verify(ok=True)
    named = next(line for line in out.splitlines() if "holds no tests" in line or "hold no tests" in line)
    assert "tests/helper.py" in named and "tests/data.json" in named
