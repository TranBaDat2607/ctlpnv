import json
import os
import subprocess
import sys

import conftest as c


def test_red_records_the_failing_test(project):
    project.to_red()
    record = project.evidence()[-1]
    assert record["event"] == "red" and record["slice"] == "S1"
    assert record["tests"]["tests/test_shop.py::test_discount"] == "failed"
    assert record["tests"]["tests/test_shop.py::test_total"] == "passed"


def test_red_needs_approval(project):
    assert "approve" in project.gate("red", "S1", ok=False).stderr


def test_red_refuses_a_test_that_already_passes(project):
    project.approve()
    project.write("tests/test_shop.py", c.TESTS_OLD + "\n\ndef test_discount():\n    assert True\n")
    project.can_fail(ok=True)
    run = project.gate("red", "S1", ok=False)
    assert "test_discount" in run.stderr and "already passes" in run.stderr
    assert all(entry["event"] != "red" for entry in project.evidence())


def test_red_refuses_a_test_that_does_not_exist(project):
    project.approve()
    project.can_fail(ok=True)
    assert "test_discount" in project.gate("red", "S1", ok=False).stderr


def test_red_accepts_a_test_that_cannot_be_loaded_but_says_so(project):
    project.write("specs/007-discount/tasks.md", c.TASKS.replace("test_shop.py::test_discount", "test_new.py::test_discount"))
    project.approve()
    project.write("tests/test_new.py", "from shop import discount\n\n\ndef test_discount():\n    assert discount(100) == 90\n")
    project.can_fail(ok=True)
    run = project.gate("red", "S1", ok=True)
    assert project.evidence()[-1]["tests"]["tests/test_new.py::test_discount"] == "error"
    assert "could not run" in run.stdout


def test_new_test_that_cannot_be_loaded_does_not_stop_can_fail_or_ci(project):
    """One command for all tests, as in compiled languages, where one broken test file stops everything."""
    tests = {"slice": c.PYTEST + ["tests"], "all": c.PYTEST + ["tests"]}
    project.git("checkout", "-q", "main")
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, tests=tests)))
    project.git("add", "specs/config.json")
    project.git("commit", "-q", "-m", "one command")
    project.git("checkout", "-q", "discount")
    project.git("merge", "-q", "main")
    project.write("specs/007-discount/tasks.md", c.TASKS.replace("test_shop.py::test_discount", "test_new.py::test_discount"))
    project.approve()
    new = "from shop import discount\n\n\ndef test_discount():\n    assert discount(100) == 90\n"
    project.write("tests/test_new.py", new)
    project.can_fail(ok=True)
    project.gate("red", "S1", ok=True)
    assert project.read("tests/test_new.py") == new
    project.write("src/shop.py", c.SHOP_DONE)
    project.gate("green", "S1", ok=True)
    project.record_break()
    project.gate("done", "S1", ok=True)
    project.commit()
    project.gate("verify", "--base", "main", ok=True)


def test_red_refuses_when_the_test_tool_is_missing(project):
    config = dict(c.CONFIG, tests={"slice": ["no-such-tool", "{report}"], "all": ["no-such-tool", "{report}"]})
    project.write("specs/config.json", json.dumps(config))
    project.approve()
    assert "no-such-tool" in project.can_fail(ok=False).stderr


def test_red_needs_proof_that_the_preserve_test_can_fail(project):
    project.approve()
    project.write("tests/test_shop.py", c.TESTS_NEW)
    assert "can-fail US1/AC2" in project.gate("red", "S1", ok=False).stderr


def test_unknown_slice(project):
    project.approve()
    assert "S9" in project.gate("red", "S9", ok=False).stderr


def test_green_needs_passing_tests(project):
    project.to_red()
    assert "test_discount" in project.gate("green", "S1", ok=False).stderr
    project.write("src/shop.py", c.SHOP_DONE)
    project.gate("green", "S1", ok=True)


def test_green_refuses_changed_tests(project):
    project.to_red()
    project.write("src/shop.py", c.SHOP_DONE)
    project.write("tests/test_shop.py", c.TESTS_NEW.replace("== 90", "> 0"))
    assert "changed" in project.gate("green", "S1", ok=False).stderr


def test_changed_test_is_proven_against_the_code_from_the_start_of_the_slice(project):
    project.to_red()
    project.write("src/shop.py", c.SHOP_DONE)
    project.write("src/extra.py", "x = 1\n")
    project.write("tests/test_shop.py", c.TESTS_NEW + "    assert shop.discount(10) == 9\n")
    project.gate("red", "S1", ok=True)
    assert project.read("src/shop.py") == c.SHOP_DONE
    assert project.read("src/extra.py") == "x = 1\n"
    project.gate("green", "S1", ok=True)


def test_weakened_test_is_refused_even_after_the_code_exists(project):
    project.to_red()
    project.write("src/shop.py", c.SHOP_DONE)
    project.write("tests/test_shop.py", c.TESTS_OLD + "\n\ndef test_discount():\n    assert True\n")
    assert "already passes" in project.gate("red", "S1", ok=False).stderr
    assert project.read("src/shop.py") == c.SHOP_DONE


def test_done_needs_green(project):
    project.to_red()
    assert "green" in project.gate("done", "S1", ok=False).stderr


def test_done_runs_the_whole_suite(project):
    project.write("tests/test_other.py", "import shop\n\n\ndef test_names():\n    assert not hasattr(shop, 'discount')\n")
    project.to_red()
    project.write("src/shop.py", c.SHOP_DONE)
    project.gate("green", "S1", ok=True)
    project.record_break()
    assert "test_names" in project.gate("done", "S1", ok=False).stderr


def test_done_runs_the_linter(project):
    project.write("specs/config.json", json.dumps(dict(c.CONFIG, lint=[sys.executable, "-c", "print('bad style'); raise SystemExit(1)"])))
    project.to_red()
    project.write("src/shop.py", c.SHOP_DONE)
    project.gate("green", "S1", ok=True)
    project.record_break()
    assert "bad style" in project.gate("done", "S1", ok=False).stderr


def test_done_ticks_only_the_lines_of_its_slice(project):
    rest = ("- Decision: keep [ ] as it is (confirmed by the developer)\n\n## S10 - Later\n\n"
            "- [ ] US1/AC1: `tests/test_shop.py::test_discount`\n\n## Notes\n\n- [ ] US1/AC2: ask again\n")
    project.write("specs/007-discount/tasks.md", c.TASKS + rest)
    project.to_done()
    text = project.read("specs/007-discount/tasks.md")
    assert text.startswith(c.TASKS.replace("[ ]", "[x]") + rest)


def test_refused_done_ticks_nothing(project):
    project.to_red()
    project.write("src/shop.py", c.SHOP_DONE)
    project.gate("green", "S1", ok=True)
    project.gate("done", "S1", ok=False)
    assert project.read("specs/007-discount/tasks.md") == c.TASKS


def test_one_slice_at_a_time(project):
    project.write("specs/007-discount/tasks.md", c.TASKS + "\n## S2 - More\n\n- US1/AC1: `tests/test_shop.py::test_more`\n")
    project.to_red()
    assert "S1" in project.gate("red", "S2", ok=False).stderr


def test_refactor_slice_needs_tests_that_pass_before_and_after(project):
    project.to_done()
    project.write("specs/007-discount/tasks.md",
                  c.TASKS + "\n## S2 [refactor] - Tidy up\n\n- US1/AC1: `tests/test_shop.py::test_discount`\n")
    project.gate("red", "S2", ok=True)
    project.gate("green", "S2", ok=True)
    project.gate("done", "S2", ok=True)


def test_can_fail_proves_the_test_and_restores_the_code(project):
    project.approve()
    project.can_fail(ok=True)
    assert project.read("src/shop.py") == c.SHOP
    record = project.evidence()[-1]
    assert record["event"] == "can-fail" and record["what"] == "returns the largest price"


def test_can_fail_refuses_a_test_without_a_real_check(project):
    project.approve()
    project.write("tests/test_shop.py", "import shop\n\n\ndef test_total():\n    shop.total([1, 2])\n")
    assert "still passes" in project.can_fail(ok=False).stderr
    assert project.read("src/shop.py") == c.SHOP
    assert project.evidence() == []


def test_can_fail_refuses_code_that_no_longer_loads(project):
    project.approve()
    run = project.can_fail(("src/shop.py", "sum(prices)", "max(prices"), ok=False)
    assert "could not run" in run.stderr
    assert project.read("src/shop.py") == c.SHOP


def test_can_fail_only_breaks_production_code(project):
    project.approve()
    for file in ("tests/test_shop.py", "src/missing.py", "../outside.py"):
        assert file in project.can_fail((file, "import shop", "import shop as s"), ok=False).stderr


def test_can_fail_needs_text_that_occurs_exactly_once(project):
    project.approve()
    assert "0 times" in project.can_fail(("src/shop.py", "no such text", "x"), ok=False).stderr
    assert "2 times" in project.can_fail(("src/shop.py", "prices", "x"), ok=False).stderr
    assert project.read("src/shop.py") == c.SHOP


def test_can_fail_of_a_same_size_change_is_noticed(project):
    """Python reuses compiled code when time and size of a file match, so the gate must avoid that."""
    project.approve()
    for _ in range(2):
        project.can_fail(("src/shop.py", "sum(prices)", "min(prices)"), ok=True)


def interrupted(project, pid):
    """What an interrupted can-fail leaves behind."""
    project.approve()
    broken = c.SHOP.replace("sum", "max")
    code = "import runpy,sys; g=runpy.run_path(sys.argv[1]); r=g['Repo'](g['pathlib'].Path(sys.argv[2])); g['save_for_restore'](r, {'src/shop.py': sys.argv[3].encode()})"
    subprocess.run([sys.executable, "-c", code, str(c.GATE), str(project.root), broken], check=True)
    state = project.root / "specs/.gate/restore.json"
    data = json.loads(state.read_text())
    data["pid"] = pid
    state.write_text(json.dumps(data))
    project.write("src/shop.py", broken)


def test_interrupted_run_is_restored_by_the_next_command(project):
    interrupted(project, pid=2 ** 22 + 12345)
    project.gate("status", ok=True)
    assert project.read("src/shop.py") == c.SHOP
    assert not (project.root / "specs/.gate/restore.json").exists()


def test_running_check_is_not_disturbed(project):
    interrupted(project, pid=os.getpid())
    assert "A check is running" in project.gate("status", ok=False).stderr
    assert "max" in project.read("src/shop.py")


def test_restore_never_overwrites_newer_work(project):
    interrupted(project, pid=2 ** 22 + 12345)
    project.write("src/shop.py", "# my own work\n")
    run = project.gate("status", ok=False)
    assert "src/shop.py" in run.stderr
    assert project.read("src/shop.py") == "# my own work\n"


def test_status_names_the_next_step(project):
    assert "/ctlpnv:approve 007" in project.gate("status", ok=True).stdout
    project.approve()
    assert "can-fail US1/AC2" in project.gate("status", ok=True).stdout
    project.write("tests/test_shop.py", c.TESTS_NEW)
    project.can_fail(ok=True)
    assert "red S1" in project.gate("status", ok=True).stdout
    project.gate("red", "S1", ok=True)
    assert "green S1" in project.gate("status", ok=True).stdout
    project.write("src/shop.py", c.SHOP_DONE)
    project.gate("green", "S1", ok=True)
    project.record_break()
    assert "done S1" in project.gate("status", ok=True).stdout
    project.gate("done", "S1", ok=True)
    assert "review" in project.gate("status", ok=True).stdout


def test_cites_lists_what_does_not_resolve(project):
    project.write("notes.md", "See `src/shop.py:1-2` and `src/shop.py:2-9`.\n")
    run = project.gate("cites", "notes.md", ok=False)
    assert "src/shop.py:2-9" in run.stderr and "src/shop.py:1-2" not in run.stderr


def test_behaviour_that_an_earlier_slice_already_brought(project):
    """Its test cannot fail any more, so it has to be shown with can-fail instead."""
    project.write("specs/007-discount/tasks.md",
                  c.TASKS + "\n## S2 - Discount on nothing\n\n- [ ] US1/AC1: `tests/test_zero.py::test_free_stays_free`\n")
    project.to_done()
    project.write("tests/test_zero.py", "import shop\n\n\ndef test_free_stays_free():\n    assert shop.discount(0) == 0\n")
    run = project.gate("red", "S2", ok=False)
    assert "earlier slice" in run.stderr and "can-fail US1/AC1" in run.stderr
    project.can_fail(("src/shop.py", "price * 0.9", "price * 0.9 + 1"), scenario="US1/AC1", ok=True)
    project.gate("red", "S2", ok=True)
    project.gate("green", "S2", ok=True)
    project.record_break(("src/shop.py", "price * 0.9", "price * 0.9 + 1"))
    project.gate("done", "S2", ok=True)
    project.commit()
    project.gate("verify", "--base", "main", ok=True)


def test_can_fail_is_not_for_behaviour_that_does_not_exist_yet(project):
    project.approve()
    project.write("tests/test_shop.py", c.TESTS_NEW)
    assert "red" in project.can_fail(scenario="US1/AC1", ok=False).stderr


def test_red_names_every_test_that_is_in_the_way(project):
    project.write("specs/007-discount/tasks.md", c.TASKS.replace(
        "::test_discount`", "::test_discount`, `tests/test_shop.py::test_second`"))
    project.approve()
    project.write("tests/test_shop.py", c.TESTS_OLD + "\n\ndef test_discount():\n    assert True\n\n\ndef test_second():\n    assert True\n")
    project.can_fail(ok=True)
    error = project.gate("red", "S1", ok=False).stderr
    assert "test_discount" in error and "test_second" in error


def test_accepted_findings_do_not_belong_to_a_slice(project):
    """review writes them at the end of tasks.md; they may name scenarios and tests."""
    project.write("specs/007-discount/tasks.md", c.TASKS + "\n## Accepted findings\n\n- US1/AC9 `tests/x.py::test_y` is "
                  "slow. Accepted because it runs once a month\n")
    project.to_done()
    assert "All slices are done" in project.gate("status", ok=True).stdout
