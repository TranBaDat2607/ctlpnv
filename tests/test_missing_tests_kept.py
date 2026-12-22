"""What the comparison with the merge base must not report."""
import conftest as c

OLD = "import pytest\n\n\n@pytest.mark.skip\ndef test_waits():\n    pass\n\n\ndef test_runs():\n    pass\n"


def test_test_skipped_before_is_not_reported(project):
    project.on_main({"tests/test_old.py": OLD})
    project.to_done()
    project.write("tests/test_old.py", OLD + "\n\ndef test_more():\n    pass\n")
    assert "test_waits" not in project.verify(ok=True)


def test_test_added_to_the_target_later_is_not_reported(project):
    project.to_done()
    project.commit()
    project.git("checkout", "-q", "main")
    project.write("src/later.py", "x = 1\n")
    project.write("tests/test_shop.py", c.TESTS_OLD + "\n\ndef test_later():\n    pass\n")
    project.commit("work of someone else")
    project.git("checkout", "-q", "discount")
    project.write("docs/note.md", "One more commit.\n")
    assert "later" not in project.verify(ok=True)
