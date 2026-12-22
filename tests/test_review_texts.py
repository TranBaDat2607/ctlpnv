"""What the instructions say since the first review."""
from test_skills import SKILLS


def test_build_allows_deleting_an_orphaned_break():
    build = " ".join(SKILLS["build"].split())
    assert "Delete a line there only when the gate asks for it, and change nothing else there" in build


def test_setup_asks_for_commands_that_always_run():
    setup = " ".join(SKILLS["setup"].split())
    commands = setup[setup.index("## 2. Write"):setup.index("## 3.")]
    assert "really run the tests every time instead of repeating a stored result" in commands
    assert "`--rerun-tasks`" in commands
