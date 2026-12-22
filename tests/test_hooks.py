import json
import subprocess

import conftest as c


def test_no_hook_watches_edits():
    """The developer may leave the path at any time: skills warn, and CI reports (SAD, ADR-20)."""
    hooks = json.loads((c.ROOT / "hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]
    assert set(hooks) == {"UserPromptExpansion", "PreToolUse"}
    assert [entry["matcher"] for entry in hooks["PreToolUse"]] == ["Bash"]
    assert all("ctlpnv:approve" in hook["if"] or "record-approval" in hook["if"] for hook in hooks["PreToolUse"][0]["hooks"])


def test_changed_plan_needs_a_new_approval(project):
    project.to_red()
    project.write("specs/007-discount/plan.md", c.PLAN + "changed\n")
    assert "plan.md" in project.gate("green", "S1", ok=False).stderr


def test_two_unfinished_specs_are_named(project):
    project.approve()
    for name in ("spec.md", "plan.md", "tasks.md"):
        project.write(f"specs/008-other/{name}", project.read(f"specs/007-discount/{name}"))
    project.approve("008")
    reason = project.gate("red", "S1", ok=False).stderr
    assert "007-discount" in reason and "008-other" in reason


def test_unreadable_configuration_is_named(project):
    project.write("specs/config.json", "{ not json")
    assert "config.json" in project.gate("status", ok=False).stderr


def test_damaged_evidence_stops_the_gate(project):
    project.approve()
    project.write("specs/007-discount/evidence.jsonl", "{ broken\n")
    assert "evidence.jsonl" in project.gate("red", "S1", ok=False).stderr


def test_claude_may_not_start_the_approval_through_the_shell(project):
    """The developer types it. The hook only runs for commands that contain the words (see hooks.json)."""
    for command in ("echo '{}' | gate.py record-approval", "claude -p '/ctlpnv:approve 007'"):
        event = {"cwd": str(project.root), "tool_name": "Bash", "tool_input": {"command": command}}
        out = json.loads(project.gate("check-shell", stdin=json.dumps(event), ok=True).stdout)
        assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    event["tool_input"]["command"] = "grep -rn 'ctlpnv:approve' docs"
    assert project.gate("check-shell", stdin=json.dumps(event), ok=True).stdout == ""


def approve_without_python(project, empty_path):
    event = {"cwd": str(project.root), "command_name": "ctlpnv:approve", "command_args": "007"}
    return subprocess.run(["/bin/sh", str(c.ROOT / "scripts/hook.sh"), "record-approval"], input=json.dumps(event), text=True,
                          capture_output=True, env={"PATH": empty_path, "CLAUDE_PROJECT_DIR": str(project.root / "src")})


def test_without_python_nothing_is_approved(project, tmp_path):
    run = approve_without_python(project, str(tmp_path))
    assert run.returncode == 2 and "python3" in run.stderr


def test_without_python_other_repositories_are_left_alone(bare, tmp_path):
    run = approve_without_python(bare, str(tmp_path))
    assert (run.returncode, run.stdout, run.stderr) == (0, "", "")


def test_merged_spec_is_frozen(project):
    """A new change needs its own spec; adding a slice to a merged one does not reopen it."""
    project.to_done()
    project.commit()
    project.git("checkout", "-q", "main")
    project.git("merge", "-q", "discount")
    project.git("checkout", "-q", "-b", "next")
    reason = project.gate("red", "S1", ok=False).stderr
    assert "ctlpnv:grill" in reason and "add a slice" not in reason
    project.write("specs/007-discount/tasks.md", c.TASKS + "\n## S2 - More\n\n- US1/AC1: `tests/test_shop.py::test_more`\n")
    assert "merged" in project.gate("red", "S2", ok=False).stderr
    assert "ctlpnv:grill" in project.gate("status", ok=True).stdout


def test_messages_name_the_full_path_of_the_gate(project):
    project.approve()
    assert str(c.GATE) in project.gate("status", ok=True).stdout
