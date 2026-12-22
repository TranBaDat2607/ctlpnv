"""Breaks recorded in an earlier slice stay valid while later slices change the code or the tests."""
import conftest as c
from test_breaks import breaks

SPEC = c.SPEC.replace("\n## Requirements", "3. [new] **Given** a price, **When** tax is added, **Then** it is higher (FR-001)\n"
                                           "\n## Requirements")
TASKS = c.TASKS + "\n## S2 - Tax\n\n- [ ] US1/AC3: `tests/test_tax.py::test_tax`\n"
TAX = "def tax(price):\n    return price * 1.5\n"
SHOP_LATER = c.SHOP_DONE.replace("price * 0.9", "price * 90 / 100")


def first_slice_done(project):
    project.write(f"{project.spec}/spec.md", SPEC)
    project.write(f"{project.spec}/tasks.md", TASKS)
    project.to_done()


def second_slice_green(project):
    """Its code stands in a file of its own; its break is recorded."""
    project.write("tests/test_tax.py", "def test_tax():\n    import tax\n    assert tax.tax(100) == 150\n")
    project.gate("red", "S2", ok=True)
    project.write("src/tax.py", TAX)
    project.gate("green", "S2", ok=True)
    project.break_code(("src/tax.py", "price * 1.5", "price * 1.6"), scenario="US1/AC3", ok=True)


def test_done_refuses_an_outdated_break_of_an_earlier_slice(project):
    first_slice_done(project)
    second_slice_green(project)
    project.write("src/shop.py", SHOP_LATER)
    error = project.gate("done", "S2", ok=False).stderr
    assert "break US1/AC1" in error and "again" in error
    assert "US1/AC3" not in error


def test_break_of_an_earlier_slice_is_recorded_again(project):
    first_slice_done(project)
    second_slice_green(project)
    project.write("src/shop.py", SHOP_LATER)
    project.break_code(("src/shop.py", "price * 90", "price * 80"), ok=True)
    assert [(entry["scenario"], entry["old"]) for entry in breaks(project)] == [
        ("US1/AC3", "price * 1.5"), ("US1/AC1", "price * 90")]
    project.gate("done", "S2", ok=True)


def test_weakened_test_of_an_earlier_slice_is_noticed(project):
    first_slice_done(project)
    project.write("tests/test_shop.py", c.TESTS_OLD + "\n\ndef test_discount():\n    shop.discount(100)\n")
    second_slice_green(project)
    error = project.gate("done", "S2", ok=False).stderr
    assert "US1/AC1" in error and "US1/AC3" not in error


def test_break_is_repaired_when_all_slices_are_done(project):
    """The target branch brings the same text a second time, so it no longer says which place to break."""
    project.to_done()
    project.commit()
    project.on_main({"src/shop.py": "def member(price):\n    return price * 0.9\n\n\n" + c.SHOP})
    merged = project.read("src/shop.py")
    assert merged.count("price * 0.9") == 2
    old = "def discount(price):\n    return price * 0.9"
    project.break_code(("src/shop.py", old, old.replace("0.9", "0.8")), ok=True)
    assert [entry["old"] for entry in breaks(project)] == [old]
    assert project.read("src/shop.py") == merged
    assert "All slices are done" in project.gate("status", ok=True).stdout


def test_done_says_what_it_replayed(project):
    first_slice_done(project)
    second_slice_green(project)
    out = project.gate("done", "S2", ok=True).stdout
    assert "1 break was replayed" in out and "1 is unchanged and waits for review" in out
