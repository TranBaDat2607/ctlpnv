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
             for name in ("setup", "analyse", "design", "diagram", "grill", "spec", "plan", "build", "review", "demo")}
    assert all(rules.values()), rules
    assert len({rule[0] for rule in rules.values()}) == 1


def test_how_claude_asks_stands_in_one_place():
    """hooks/asking.ts says it for the whole session, and a setting switches it off. A copy in a skill would not follow it."""
    rule = (ROOT / "hooks/asking.ts").read_text(encoding="utf-8")
    assert "AskUserQuestion" in rule and "If a skill fits the request, start it before you ask anything" in rule
    texts = {**SKILLS, **{path.name: path.read_text(encoding="utf-8") for path in ROOT.glob("references/*.md")}}
    assert [name for name, text in texts.items() if "AskUserQuestion" in text] == []


def test_every_skill_that_draws_has_the_same_diagram_rule():
    rules = {name: re.search(r"^\*\*Diagrams follow the C4 model.*?(?=\n\n)", text, flags=re.S | re.M)
             for name, text in SKILLS.items() if re.search(r"\bC4 diagram|[Mm]ermaid", text)}
    assert set(rules) == {"analyse", "design", "diagram", "plan"} and all(rules.values()), rules
    assert len({rule[0] for rule in rules.values()}) == 1


def test_skills_that_may_not_give_an_answer_away_say_so():
    """The question tool asks Claude to put its recommendation first and to mark it, which would give away the quiz."""
    assert "none marked and none recommended" in " ".join(SKILLS["explain"].split())
    assert "Until the developer has proposed, recommend nothing" in " ".join(SKILLS["design"].split())


def test_no_emoji_in_what_the_plugin_tells_claude():
    emoji = re.compile("[\U0001F000-\U0001FFFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F]")
    for path in [*ROOT.glob("skills/*/SKILL.md"), *ROOT.glob("agents/*.md"), ROOT / "README.md"]:
        assert not emoji.search(path.read_text(encoding="utf-8")), path
