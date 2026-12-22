"""CI tries every break in tasks.md again and does not trust what the developer's machine recorded."""
import conftest as c
from test_verify import verify


def with_break(project, old, new):
    """A finished change whose recorded break was altered afterwards."""
    project.to_done()
    path = f"{project.spec}/tasks.md"
    project.write(path, project.read(path).replace(old, new))


def test_missing_break_fails(project):
    project.to_done()
    project.write(f"{project.spec}/tasks.md", c.TASKS)
    out = verify(project, ok=False)
    assert "tests/test_shop.py::test_discount" in out and "break US1/AC1" in out


def test_break_that_nobody_notices_fails(project):
    """0.90 is the same discount, so nothing is broken."""
    with_break(project, "price * 0.8", "price * 0.90")
    out = verify(project, ok=False)
    assert "US1/AC1" in out and "noticed this break (the discount is wrong)" in out
    assert project.read("src/shop.py") == c.SHOP_DONE


def test_break_of_an_unchanged_line_fails(project):
    with_break(project, '"old": "price * 0.9", "new": "price * 0.8"', '"old": "sum(prices)", "new": "max(prices)"')
    assert "line 2 of src/shop.py" in verify(project, ok=False)


def test_break_that_no_longer_applies_fails(project):
    with_break(project, "price * 0.9", "price * 0.7")
    out = verify(project, ok=False)
    assert "0 times" in out and "Record it again" in out
