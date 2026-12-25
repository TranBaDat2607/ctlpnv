"""The examples that the skill `diagram` works from must come out complete in the terminal."""
import json
import re
import shutil
import subprocess

import pytest

import conftest as c

GUIDE = (c.ROOT / "references" / "diagrams.md").read_text(encoding="utf-8")
SKILL = (c.ROOT / "skills" / "diagram" / "SKILL.md").read_text(encoding="utf-8")
EXAMPLES = dict(re.findall(r"^## (\w+)\n(?:(?!## ).*\n)*?```mermaid\n((?:.*\n)*?)```$", GUIDE, flags=re.M))
KINDS = dict(re.findall(r"^\| `(\w+)` \|[^|]*\| `([\w-]+)[^|]*\|", SKILL, flags=re.M))
DRAW = """
import { drawC4, isC4 } from './hooks/c4.ts'
import { render } from './hooks/vendor/grok-mermaid/index.js'
const source = process.argv[1]
if (isC4(source)) {
  const { title, rows, notes } = drawC4(source, 110)
  console.log(JSON.stringify({ lines: [title, ...rows.map(row => row.map(({ text }) => text).join('')), ...notes], warnings: [] }))
} else {
  const { plain, warnings } = render(source)
  console.log(JSON.stringify({ lines: plain, warnings }))
}
"""


def words(source):
    """What a reader has to see: titles, and the text in quotes, brackets and braces, on arrows, and after a colon."""
    if source.startswith("erDiagram"):
        return set(re.findall(r"[A-Za-z]\w+", source)) - {"erDiagram"}
    texts = re.findall(r'"([^"]+)"|\[([^\[\]"*]+)\]|\{([^{}"\n]+)\}|\|([^|"\n]+)\||: ([^"\n]+)$|title (.+)|(?:alt|else) (.+)',
                       source, flags=re.M)
    return {word for groups in texts for text in groups for word in re.findall(r"\w+", text)}


def test_every_kind_has_an_example_in_its_own_syntax():
    assert list(KINDS) == ["context", "container", "data", "flow", "sequence", "state"] == list(EXAMPLES)
    assert {kind: source.split()[0] for kind, source in EXAMPLES.items()} == KINDS


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
@pytest.mark.parametrize("kind", EXAMPLES)
def test_example_is_drawn_without_losing_a_word(kind):
    run = subprocess.run(["node", "--input-type=module", "--no-warnings", "-e", DRAW, EXAMPLES[kind]],
                         cwd=c.ROOT, capture_output=True, text=True, check=True)
    drawing = json.loads(run.stdout)
    assert drawing["warnings"] == []
    expected = words(EXAMPLES[kind])
    assert len(expected) > 3
    assert expected - set(re.findall(r"\w+", "\n".join(drawing["lines"]))) == set()
