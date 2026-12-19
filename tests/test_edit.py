import json
import os
import subprocess
import time

import conftest as c


def test_repository_not_set_up_gets_no_opinion(bare):
    assert bare.edit("src/shop.py") == (None, "")


def test_file_outside_the_repository_gets_no_opinion(project):
    assert project.edit("../experiment.py") == (None, "")


def test_approval_and_evidence_are_never_editable(project):
    for name in ("approval.json", "evidence.jsonl"):
        assert project.edit(f"specs/007-discount/{name}")[0] == "deny"
    assert project.edit("src/../specs/007-discount/approval.json")[0] == "deny"
    assert project.edit("specs/.gate/restore.json")[0] == "deny"


def test_link_to_the_approval_is_not_a_way_around(project):
    (project.root / "docs").mkdir()
    (project.root / "docs/notes.md").symlink_to(project.root / "specs/007-discount/approval.json")
    assert project.edit("docs/notes.md")[0] == "deny"


def test_rules_files_ask(project):
    assert project.edit("specs/config.json")[0] == "ask"
    assert project.edit(".specify/memory/constitution.md")[0] == "ask"


def test_drafts_and_exempt_files_are_free(project):
    assert project.edit("specs/007-discount/spec.md")[0] is None
    assert project.edit("docs/guide.txt")[0] is None
    assert project.edit("src/README.md")[0] is None


def test_code_and_tests_wait_for_approval(project):
    decision, reason = project.edit("src/shop.py")
    assert decision == "deny" and "/ctlpnv:approve 007" in reason
    assert project.edit("tests/test_shop.py")[0] == "deny"
    assert project.edit("src/analysis.ipynb", tool="NotebookEdit")[0] == "deny"


def test_after_approval_only_tests_are_free(project):
    project.approve()
    assert project.edit("tests/test_shop.py")[0] is None
    decision, reason = project.edit("src/shop.py")
    assert decision == "deny" and "write the tests of S1" in reason


def test_dependency_file_asks(project):
    project.approve()
    assert project.edit("requirements.txt")[0] == "ask"


def test_red_opens_the_code_and_protects_the_tests(project):
    project.to_red()
    assert project.edit("src/shop.py")[0] is None
    assert project.edit("tests/test_shop.py")[0] == "ask"


def test_changed_plan_closes_the_code_again(project):
    project.to_red()
    project.write("specs/007-discount/plan.md", c.PLAN + "changed\n")
    decision, reason = project.edit("src/shop.py")
    assert decision == "deny" and "plan.md" in reason


def test_after_the_last_slice_the_code_is_closed(project):
    project.to_done()
    decision, reason = project.edit("src/shop.py")
    assert decision == "deny" and "slice" in reason


def test_two_unfinished_specs_are_named(project):
    project.approve()
    for name in ("spec.md", "plan.md", "tasks.md"):
        project.write(f"specs/008-other/{name}", project.read(f"specs/007-discount/{name}"))
    project.approve("008")
    decision, reason = project.edit("src/shop.py")
    assert decision == "deny" and "007-discount" in reason and "008-other" in reason


def test_unreadable_configuration_denies(project):
    project.write("specs/config.json", "{ not json")
    decision, reason = project.edit("src/shop.py")
    assert decision == "deny" and "config.json" in reason


def test_damaged_evidence_denies(project):
    project.approve()
    project.write("specs/007-discount/evidence.jsonl", "{ broken\n")
    assert project.edit("src/shop.py")[0] == "deny"


def test_answer_is_fast(project):
    project.approve()
    times = []
    for _ in range(20):
        start = time.perf_counter()
        project.edit("src/shop.py")
        times.append(time.perf_counter() - start)
    assert sorted(times)[18] < (1 if os.environ.get("CI") else 0.2)  # shared CI machines are slow


def test_claude_may_not_start_the_approval_through_the_shell(project):
    """The developer types it. The hook only runs for commands that contain the words (see hooks.json)."""
    for command in ("echo '{}' | gate.py record-approval", "claude -p '/ctlpnv:approve 007'"):
        event = {"cwd": str(project.root), "tool_name": "Bash", "tool_input": {"command": command}}
        out = json.loads(project.gate("check-shell", stdin=json.dumps(event), ok=True).stdout)
        assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    event["tool_input"]["command"] = "grep -rn 'ctlpnv:approve' docs"
    assert project.gate("check-shell", stdin=json.dumps(event), ok=True).stdout == ""


def hook(project, env_path):
    event = {"cwd": str(project.root), "tool_name": "Write", "tool_input": {"file_path": str(project.root / "src/shop.py")}}
    return subprocess.run(["/bin/sh", str(c.ROOT / "scripts/hook.sh"), "check-edit"], input=json.dumps(event), text=True,
                          capture_output=True, env={"PATH": env_path, "CLAUDE_PROJECT_DIR": str(project.root / "src")})


def test_without_python_a_project_that_is_set_up_is_blocked(project, tmp_path):
    run = hook(project, str(tmp_path))
    assert run.returncode == 2 and "python3" in run.stderr


def test_without_python_other_repositories_are_left_alone(bare, tmp_path):
    run = hook(bare, str(tmp_path))
    assert (run.returncode, run.stdout, run.stderr) == (0, "", "")


def test_merged_spec_is_frozen(project):
    """A new change needs its own spec; adding a slice to a merged one does not open the code."""
    project.to_done()
    project.commit()
    project.git("checkout", "-q", "main")
    project.git("merge", "-q", "discount")
    project.git("checkout", "-q", "-b", "next")
    decision, reason = project.edit("src/shop.py")
    assert decision == "deny" and "ctlpnv:grill" in reason and "add a slice" not in reason
    project.write("specs/007-discount/tasks.md", c.TASKS + "\n## S2 - More\n\n- US1/AC1: `tests/test_shop.py::test_more`\n")
    decision, reason = project.edit("tests/test_shop.py")
    assert decision == "deny" and "merged" in reason
    assert "ctlpnv:grill" in project.gate("status", ok=True).stdout


def test_messages_name_the_full_path_of_the_gate(project):
    project.approve()
    assert str(c.GATE) in project.edit("src/shop.py")[1]
