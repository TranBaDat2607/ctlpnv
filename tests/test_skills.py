"""The skills must load in every permission mode and may never give away the approval."""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILLS = {path.parent.name: path.read_text(encoding="utf-8") for path in ROOT.glob("skills/*/SKILL.md")}
STATUS = '"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status'


def test_live_commands_are_only_the_permitted_status():
    """Anything else, such as `cat` on a plugin file, stops the skill outside auto mode."""
    for name, text in SKILLS.items():
        commands = re.findall(r"!`([^`]+)`", text)
        assert all(command == STATUS + " || true" for command in commands), name
        assert not commands or f"Bash({STATUS})" in text, name


def test_no_skill_is_permitted_to_approve():
    for name, text in SKILLS.items():
        header = text.split("---")[1]
        assert "record-approval" not in header and "gate.py *" not in header, name


def test_both_copies_of_the_task_form_are_the_same():
    form = {name: re.search(r"```markdown\n(# Tasks.*?)\n```", SKILLS[name], flags=re.S)[1] for name in ("spec", "plan")}
    assert form["spec"] == form["plan"]


def test_every_skill_that_writes_files_has_the_same_language_rule():
    """The gate looks for English words such as NEEDS CLARIFICATION; a translated one would let an open question pass."""
    rules = {name: re.search(r"^\*\*Files in English.*?(?=\n\n)", SKILLS[name], flags=re.S | re.M)
             for name in ("setup", "design", "grill", "spec", "plan", "build", "review")}
    assert all(rules.values()), rules
    assert len({rule[0] for rule in rules.values()}) == 1
