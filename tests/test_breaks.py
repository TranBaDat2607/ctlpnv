"""Every new test must notice a break of the new code before its slice is done."""
import json

import conftest as c

TEST = "tests/test_shop.py::test_discount"


def breaks(project):
    """The breaks written into tasks.md."""
    _, _, section = project.read(f"{project.spec}/tasks.md").partition("\n## Breaks\n")
    return [json.loads(line[2:]) for line in section.splitlines() if line.startswith("- ")]


def to_green(project, tests, shop=c.SHOP_DONE):
    """Up to green, with other tests or other code than the usual ones."""
    project.approve()
    project.write("tests/test_shop.py", tests)
    project.can_fail(ok=True)
    project.gate("red", "S1", ok=True)
    project.write("src/shop.py", shop)
    project.gate("green", "S1", ok=True)


def assert_refused_without_a_trace(project, run, *words):
    assert run.returncode != 0, run.stdout
    assert all(word in run.stderr for word in words), run.stderr
    assert project.read("src/shop.py") == c.SHOP_DONE
    assert "Breaks" not in project.read(f"{project.spec}/tasks.md")


def test_done_asks_for_a_break(project):
    project.to_green()
    error = project.gate("done", "S1", ok=False).stderr
    assert TEST in error and "break US1/AC1" in error


def test_done_names_the_test_that_noticed_nothing(project):
    project.write(f"{project.spec}/tasks.md", c.TASKS.replace(
        "::test_discount`", "::test_discount`, `tests/test_shop.py::test_free_stays_free`"))
    to_green(project, c.TESTS_NEW + "\n\ndef test_free_stays_free():\n    assert shop.discount(0) == 0\n")
    project.break_code(ok=True)
    error = project.gate("done", "S1", ok=False).stderr
    assert "test_free_stays_free" in error and "test_discount" not in error


def test_noticed_break_is_written_and_the_code_restored(project):
    project.to_green()
    project.break_code(ok=True)
    assert breaks(project) == [{"scenario": "US1/AC1", "file": "src/shop.py", "old": "price * 0.9",
                                "new": "price * 0.8", "what": "the discount is wrong"}]
    assert project.read(f"{project.spec}/tasks.md").startswith(c.TASKS)
    assert project.read("src/shop.py") == c.SHOP_DONE
    project.gate("done", "S1", ok=True)


def test_break_in_a_new_file_that_git_does_not_know(project):
    project.approve()
    project.write("tests/test_shop.py", c.TESTS_OLD + "\n\ndef test_discount():\n    import cut\n    assert cut.discount(100) == 90\n")
    project.can_fail(ok=True)
    project.gate("red", "S1", ok=True)
    project.write("src/cut.py", "def discount(price):\n    return price * 0.9\n")
    project.gate("green", "S1", ok=True)
    project.break_code(("src/cut.py", "price * 0.9", "price"), ok=True)
    assert project.read("src/cut.py") == "def discount(price):\n    return price * 0.9\n"
    project.gate("done", "S1", ok=True)


def test_text_inside_a_break_is_not_read_as_a_question(project):
    """Code may contain what would stop an approval in a spec: a marker or something like a citation."""
    line = "    return price * 0.9  # [NEEDS CLARIFICATION: `src/none.py:99`]"
    to_green(project, c.TESTS_NEW, c.SHOP_DONE.replace("    return price * 0.9", line))
    project.break_code(("src/shop.py", line, line.replace("0.9", "0.8")), ok=True)
    assert breaks(project)[0]["old"] == line
    project.approve()
    project.gate("done", "S1", ok=True)


def test_test_without_assertion_is_exposed(project):
    to_green(project, c.TESTS_OLD + "\n\ndef test_discount():\n    shop.discount(100)\n")
    assert_refused_without_a_trace(project, project.break_code(), "US1/AC1", "noticed")


def test_break_that_stops_loading_is_refused(project):
    project.to_green()
    run = project.break_code(("src/shop.py", "price * 0.9", "price * (0.9"))
    assert_refused_without_a_trace(project, run, "could not run")


def test_break_of_an_unchanged_line_is_refused(project):
    """The text starts on line 2, which was there before; lines 3 to 5 are new."""
    project.to_green()
    run = project.break_code(("src/shop.py", "sum(prices)\n\n\ndef discount(price):", "0\n\n\ndef discount(price):"))
    assert_refused_without_a_trace(project, run, "line 2 of src/shop.py")
    assert "line 3" not in run.stderr


def test_deleted_check_is_put_back_next_to_the_deletion(project):
    check = "    if not prices:\n        raise ValueError('empty')\n"
    project.on_main({"src/shop.py": c.SHOP.replace("    return", check + "    return")})
    to_green(project, c.TESTS_OLD + "\n\ndef test_discount():\n    assert shop.total([]) == 0\n", c.SHOP)
    project.break_code(("src/shop.py", "    return sum(prices)", check + "    return sum(prices)"), ok=True)
    assert project.read("src/shop.py") == c.SHOP
    project.gate("done", "S1", ok=True)


def test_break_belongs_after_green(project):
    project.write(f"{project.spec}/tasks.md", c.TASKS + "\n## S2 - More\n\n- US1/AC1: `tests/test_more.py::test_more`\n")
    project.to_red()
    project.write("src/shop.py", c.SHOP_DONE)
    assert_refused_without_a_trace(project, project.break_code(), "after green")
    project.gate("green", "S1", ok=True)
    project.gate("red", "S1", ok=True)
    assert_refused_without_a_trace(project, project.break_code(), "after green")
    project.gate("green", "S1", ok=True)
    project.break_code(ok=True)
    project.gate("done", "S1", ok=True)
    assert "after green" in project.break_code(ok=False).stderr


def test_weakened_test_no_longer_notices_its_break(project):
    project.to_green()
    project.break_code(ok=True)
    project.write("tests/test_shop.py", c.TESTS_OLD + "\n\ndef test_discount():\n    shop.discount(100)\n")
    project.gate("red", "S1", ok=True)
    project.gate("green", "S1", ok=True)
    error = project.gate("done", "S1", ok=False).stderr
    assert "US1/AC1" in error and "the discount is wrong" in error
    assert project.read("src/shop.py") == c.SHOP_DONE


def test_deleted_file_is_brought_back(project):
    project.on_main({"src/legacy.py": "OLD = True\n"})
    project.approve()
    project.write("tests/test_shop.py", "import importlib.util\n" + c.TESTS_OLD
                  + "\n\ndef test_discount():\n    assert importlib.util.find_spec('legacy') is None\n")
    project.can_fail(ok=True)
    project.gate("red", "S1", ok=True)
    (project.root / "src/legacy.py").unlink()
    project.gate("green", "S1", ok=True)
    project.gate("break", "US1/AC1", "--file", "src/legacy.py", "--restore", "--what", "the old module is back", ok=True)
    assert breaks(project) == [{"scenario": "US1/AC1", "file": "src/legacy.py", "restore": True,
                                "what": "the old module is back"}]
    assert not (project.root / "src/legacy.py").exists()
    project.gate("done", "S1", ok=True)
