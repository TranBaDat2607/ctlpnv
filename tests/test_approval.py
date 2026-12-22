import json

import conftest as c


def refused(project, *words):
    answer = project.approve()
    assert answer["decision"] == "block"
    for word in words:
        assert word in answer["reason"]
    assert not (project.root / project.spec / "approval.json").exists()


def test_approval_records_who_and_what(project):
    assert "decision" not in project.approve()
    record = json.loads(project.read("specs/007-discount/approval.json"))
    assert record["by"] == "Dev <dev@example.com>"
    assert set(record["fingerprints"]) == {"spec.md", "plan.md"}


def test_open_question_blocks_approval(project):
    project.write("specs/007-discount/spec.md", c.SPEC + "\n- [NEEDS CLARIFICATION: how much?]\n")
    refused(project, "how much?")


def test_broken_citation_blocks_approval(project):
    project.write("specs/007-discount/spec.md", c.SPEC.replace("shop.py:1", "shop.py:99"))
    refused(project, "src/shop.py:99")


def test_citation_to_a_missing_file_in_the_top_folder_blocks_approval(project):
    project.write("specs/007-discount/spec.md", c.SPEC.replace("src/shop.py:1", "setup.py:1"))
    refused(project, "setup.py:1")


def test_citations_in_code_examples_and_ports_are_ignored(project):
    project.write("specs/007-discount/plan.md",
                  c.PLAN + "\nRuns on `localhost:8080` or `127.0.0.1:80`.\n\n```\n`src/none.py:5`\n```\n")
    assert "decision" not in project.approve()


def test_full_lane_needs_a_plan(project):
    (project.root / "specs/007-discount/plan.md").unlink()
    refused(project, "plan.md")


def test_small_lane_needs_no_plan(project):
    (project.root / "specs/007-discount/plan.md").unlink()
    project.write("specs/007-discount/spec.md", c.SPEC.replace("**Lane**: full", "**Lane**: small"))
    assert "decision" not in project.approve()
    assert set(json.loads(project.read("specs/007-discount/approval.json"))["fingerprints"]) == {"spec.md"}


def test_lane_must_be_stated(project):
    project.write("specs/007-discount/spec.md", c.SPEC.replace("**Lane**: full", ""))
    refused(project, "Lane")


def test_requirement_without_scenario(project):
    project.write("specs/007-discount/spec.md", c.SPEC + "- **FR-003**: Never tested.\n")
    refused(project, "FR-003")


def test_scenario_without_test(project):
    project.write("specs/007-discount/tasks.md", c.TASKS.replace("- [ ] US1/AC2: `tests/test_shop.py::test_total`\n", ""))
    refused(project, "US1/AC2")


def test_scenario_must_say_new_or_preserve(project):
    project.write("specs/007-discount/spec.md", c.SPEC.replace("2. [preserve] ", "2. "))
    refused(project, "US1/AC2", "[new]")


def test_unknown_number(project):
    assert "008" in project.approve("008")["reason"]


def test_number_is_required(project):
    assert "007-discount" in project.approve("")["reason"]


def test_repository_not_set_up(bare):
    assert "setup" in bare.approve()["reason"]


def test_windows_line_endings_do_not_change_the_fingerprint(project):
    project.approve()
    path = project.root / "specs/007-discount/spec.md"
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert "changed" not in project.gate("status", ok=True).stdout
