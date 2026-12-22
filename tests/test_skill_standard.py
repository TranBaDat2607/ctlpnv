"""Anthropic's guidance for writing skills, as far as a script can check it.

Sources: platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices, code.claude.com/docs/en/skills and
code.claude.com/docs/en/sub-agents.
"""
import re

import pytest
import yaml

import conftest as c

SKILLS = sorted(c.ROOT.glob("skills/*/SKILL.md"))
AGENTS = sorted(c.ROOT.glob("agents/*.md"))
REFERENCES = sorted(c.ROOT.glob("references/*.md"))
TEXTS = sorted({*c.ROOT.glob("skills/**/*.md"), *AGENTS, *REFERENCES})

SKILL_FIELDS = {
    "name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation", "user-invocable",
    "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent", "background", "hooks", "paths", "shell",
    "metadata", "license", "compatibility",
}
AGENT_FIELDS = {
    "name", "description", "tools", "disallowedTools", "model", "permissionMode", "mcpServers", "hooks", "maxTurns",
    "skills", "initialPrompt", "memory", "effort", "background", "isolation", "color", "omitClaudeMd",
}
# Every session pays for the descriptions of the skills that Claude may start. Shorten one before raising this.
LISTING_LIMIT = 1_200
# After a conversation is compacted, a skill returns with its first 5,000 tokens only, at about 2.7 characters each.
SKILL_LIMIT = 13_500

FIRST_OR_SECOND_PERSON = re.compile(
    r"^(I|You|We)\b|\b(I can|I will|I'll|you can|you should|we can|use this to)\b", re.I)
SAYS_WHEN = re.compile(r"\b(when|whenever|before|after)\b|\buse (it |this )?(for|on|during|to|if)\b", re.I)
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
DATED = re.compile(rf"\b(before|after|until|by|as of|since) ({MONTHS}) 20\d\d\b")
BACKSLASH_PATH = re.compile(r"(?<![\\\w])[\w.-]+(\\[\w.-]+)+\.(py|md|sh|json|jsonl|txt|yaml|toml)\b")
REFERENCE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/(references/[\w.-]+)")
LINK = re.compile(r"\]\(([^)\s#]+)(?:#[^)]*)?\)")


def relative(path):
    return path.relative_to(c.ROOT).as_posix()


def each(paths):
    return pytest.mark.parametrize("path", paths, ids=relative)


def header(path):
    match = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), flags=re.S)
    assert match, "No frontmatter"
    fields = yaml.safe_load(match[1])
    assert isinstance(fields, dict), "The frontmatter is not a mapping"
    return fields


def listing(path):
    """What Claude reads about a skill or agent before it starts one."""
    fields = header(path)
    return " ".join(str(fields[key]).strip() for key in ("description", "when_to_use") if fields.get(key))


def test_skills_and_agents_are_found():
    assert SKILLS and AGENTS


@each(SKILLS + AGENTS)
def test_frontmatter_has_only_known_fields(path):
    """Claude Code ignores a misspelt field without a message."""
    known = SKILL_FIELDS if path in SKILLS else AGENT_FIELDS
    assert set(header(path)) <= known


@each(SKILLS + AGENTS)
def test_name_is_valid_and_matches_the_file(path):
    name = header(path).get("name")
    assert name == (path.parent.name if path in SKILLS else path.stem)
    assert len(name) <= 64 and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name)
    assert "claude" not in name and "anthropic" not in name, "Reserved word"


@each(SKILLS + AGENTS)
def test_description_is_well_formed(path):
    text = listing(path)
    assert 0 < len(text) <= 1024
    assert not re.search(r"<[A-Za-z/!][^>]*>", text), "Tags are not allowed in a description"
    assert not FIRST_OR_SECOND_PERSON.search(text), "Write it in the third person"


def test_skills_that_claude_may_start_say_when_and_stay_short():
    texts = {relative(path): listing(path) for path in SKILLS if header(path).get("disable-model-invocation") is not True}
    assert texts
    assert [name for name, text in texts.items() if not SAYS_WHEN.search(text)] == []
    assert sum(map(len, texts.values())) <= LISTING_LIMIT


@each(SKILLS + REFERENCES)
def test_skill_is_short_enough(path):
    text = path.read_text(encoding="utf-8")
    assert len(text.splitlines()) < 500 and len(text) <= SKILL_LIMIT


def test_references_are_the_files_that_skills_name():
    """A wrong path fails only when Claude needs the file, and a file that no skill names is never read."""
    named = {name for path in SKILLS for name in REFERENCE.findall(path.read_text(encoding="utf-8"))}
    assert named == {relative(path) for path in REFERENCES}


def test_skills_that_name_a_reference_may_read_it():
    """The plugin lies outside the project, so without this Claude Code asks first, or refuses in a session without a user."""
    naming = [path for path in SKILLS if REFERENCE.search(path.read_text(encoding="utf-8"))]
    assert naming
    for path in naming:
        assert "Read(/${CLAUDE_PLUGIN_ROOT}/references/**)" in header(path)["allowed-tools"], relative(path)


@each(REFERENCES)
def test_reference_leads_to_no_further_file(path):
    """Claude may read a file that it reaches through another one only in part."""
    text = path.read_text(encoding="utf-8")
    assert not LINK.search(text) and "references/" not in text


@each(TEXTS)
def test_text_does_not_go_stale_or_name_windows_paths(path):
    text = path.read_text(encoding="utf-8")
    assert not DATED.search(text), "An instruction tied to a date goes stale"
    assert not BACKSLASH_PATH.search(text), "Write paths with forward slashes"


@each(TEXTS)
def test_relative_links_lead_to_files(path):
    targets = [target for target in LINK.findall(path.read_text(encoding="utf-8"))
               if not re.match(r"[a-z]+:", target) and "<" not in target]
    assert [target for target in targets if not (path.parent / target).exists()] == []
