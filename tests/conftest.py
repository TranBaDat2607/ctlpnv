"""A small demo project in a temporary Git repository, driven through gate.py as a user would."""
import json
import os
import pathlib
import subprocess
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GATE = ROOT / "scripts" / "gate.py"

SPEC = """# Feature Specification: Discount

**Lane**: full

## Current behaviour

- Totals are summed in `total`, see `src/shop.py:1`.

### User Story 1 - Discount (Priority: P1)

**Acceptance Scenarios**:

1. [new] **Given** a price, **When** a discount applies,
   **Then** the price is lower (FR-001)
2. [preserve] **Given** several prices, **When** they are summed, **Then** the total is right (FR-002)

## Requirements

- **FR-001**: Discounts reduce the price.
- **FR-002**: Totals stay correct.
"""
PLAN = "# Plan\n\n## Decisions\n\n| Decision | Why | Alternatives considered |\n|---|---|---|\n"
TASKS = """# Tasks

## S1 - Discount

- [ ] US1/AC1: `tests/test_shop.py::test_discount`
- [ ] US1/AC2: `tests/test_shop.py::test_total`
"""
SHOP = "def total(prices):\n    return sum(prices)\n"
SHOP_DONE = SHOP + "\n\ndef discount(price):\n    return price * 0.9\n"
TESTS_OLD = "import shop\n\n\ndef test_total():\n    assert shop.total([1, 2]) == 3\n"
TESTS_NEW = TESTS_OLD + "\n\ndef test_discount():\n    assert shop.discount(100) == 90\n"
BREAK = ("src/shop.py", "sum(prices)", "max(prices)")
PYTEST = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml={report}"]
CONFIG = {
    "tests": {"slice": PYTEST + ["{files}"], "all": PYTEST},
    "files": {"tests": ["tests/**"], "exempt": ["docs/**", "*.md"], "dependencies": ["requirements.txt"]},
    "target": "main",
}


class Project:
    def __init__(self, root):
        self.root = root
        self.spec = "specs/007-discount"

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return target

    def read(self, path):
        return (self.root / path).read_text(encoding="utf-8")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, text=True).stdout

    def commit(self, message="change"):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def gate(self, *args, stdin="", ok=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith("PYTEST")}
        run = subprocess.run([sys.executable, "-I", str(GATE), *args], cwd=self.root, input=stdin,
                             capture_output=True, text=True, env=env)
        if ok is not None:
            assert (run.returncode == 0) == ok, run.stdout + run.stderr
        return run

    def approve(self, number="007"):
        event = {"cwd": str(self.root), "command_name": "ctlpnv:approve", "command_args": number}
        out = self.gate("record-approval", stdin=json.dumps(event), ok=True).stdout
        return json.loads(out)

    def edit(self, path, tool="Write"):
        """The gate's decision for an edit: None means no opinion."""
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        event = {"cwd": str(self.root), "tool_name": tool, "tool_input": {key: str(self.root / path)}}
        out = self.gate("check-edit", stdin=json.dumps(event), ok=True).stdout
        if not out.strip():
            return None, ""
        answer = json.loads(out)["hookSpecificOutput"]
        return answer["permissionDecision"], answer["permissionDecisionReason"]

    def evidence(self):
        path = self.root / self.spec / "evidence.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def can_fail(self, change=BREAK, scenario="US1/AC2", ok=None):
        file, old, new = change
        return self.gate("can-fail", scenario, "--file", file, "--old", old, "--new", new,
                         "--what", "returns the largest price", ok=ok)

    def to_red(self):
        self.approve()
        self.write("tests/test_shop.py", TESTS_NEW)
        self.can_fail(ok=True)
        return self.gate("red", "S1", ok=True)

    def to_done(self):
        self.to_red()
        self.write("src/shop.py", SHOP_DONE)
        self.gate("green", "S1", ok=True)
        return self.gate("done", "S1", ok=True)


def create(root):
    project = Project(root)
    root.mkdir()
    project.git("init", "-q", "-b", "main")
    project.git("config", "user.name", "Dev")
    project.git("config", "user.email", "dev@example.com")
    return project


@pytest.fixture
def bare(tmp_path):
    """A repository that has not been set up."""
    project = create(tmp_path / "repo")
    project.write("src/shop.py", SHOP)
    project.commit()
    return project


@pytest.fixture
def project(bare):
    """Set up on main; on a branch with a spec that waits for approval."""
    bare.write("conftest.py", "import sys\nsys.path.insert(0, 'src')\n")
    bare.write(".gitignore", "__pycache__/\n")
    bare.write("tests/test_shop.py", TESTS_OLD)
    bare.write("specs/config.json", json.dumps(CONFIG))
    bare.commit("set up")
    bare.git("checkout", "-q", "-b", "discount")
    bare.write("specs/007-discount/spec.md", SPEC)
    bare.write("specs/007-discount/plan.md", PLAN)
    bare.write("specs/007-discount/tasks.md", TASKS)
    return bare
