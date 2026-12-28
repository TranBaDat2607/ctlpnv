"""`brief` prints what one slice needs, so that `build` does not have to read the whole spec folder."""
import conftest as c

SPEC = c.SPEC.replace("### User Story 1", "## Clarifications\n\n- Q: Rounded? → A: no\n\n### User Story 1") + (
    "- **FR-003**: Vouchers are\n  accepted once.\n\n## Assumptions\n\n- Out of scope: taxes.\n")
SPEC = SPEC.replace("(FR-002)\n", "(FR-002)\n3. [new] **Given** a voucher, **When** it is used, **Then** it is gone (FR-003)\n")
PLAN = ("# Plan\n\n## Summary\n\nPrices first.\n\n## Flow and failures\n\n| Save the price | half saved |\n\n## Decisions\n\n| Decision | Why | Alternatives considered |\n|---|---|---|\n"
        "| One function | simple | a class |\n\n## Checked assumptions\n\nThe trial run.\n")
TASKS = c.TASKS + ("- Decision: ten percent (decided while building)\n\n## S2 - Voucher\n\n"
                   "- [ ] US1/AC3: `tests/test_voucher.py::test_voucher`\n- Decision: codes are\n  upper case\n")


def prepare(project):
    for name, text in (("spec.md", SPEC), ("plan.md", PLAN), ("tasks.md", TASKS)):
        project.write(f"{project.spec}/{name}", text)
    project.approve()


def test_brief_shows_the_slice_and_every_decision(project):
    prepare(project)
    text = project.gate("brief", "S1", ok=True).stdout
    assert "US1/AC1: [new] **Given** a price, **When** a discount applies, **Then** the price is lower (FR-001)" in text
    assert "US1/AC2" in text and "FR-002**: Totals" in text and "tests/test_shop.py::test_discount" in text
    for decision in ("Out of scope: taxes", "Prices first.", "| half saved |", "| One function |", "ten percent", "codes are\n  upper case"):
        assert text.count(decision) == 1, decision
    assert "can-fail US1/AC2" in text, "It ends with the next step"


def test_brief_leaves_out_other_slices_and_names_what_is_hidden(project):
    prepare(project)
    text = project.gate("brief", "S1", ok=True).stdout
    assert "voucher" not in text.lower() and "Rounded?" not in text and "The trial run." not in text
    hidden = text.split("Not shown", 1)[1]
    line = SPEC.splitlines().index("## Clarifications") + 1
    assert f"specs/007-discount/spec.md:{line} Clarifications" in hidden and "Current behaviour" in hidden
    assert "plan.md" in hidden and "Checked assumptions" in hidden and "Decisions" not in hidden


def test_brief_keeps_a_requirement_of_several_lines(project):
    prepare(project)
    text = project.gate("brief", "S2", ok=True).stdout
    assert "- **FR-003**: Vouchers are\n  accepted once." in text and "FR-001" not in text


def test_brief_shows_every_decision_without_the_rejected_alternatives(project):
    prepare(project)
    rows = ("| Round \\| cut | cents | floats | S1, S2 |\n| Upper case codes | habit | any case | S2 |\n"
            "| No new library | rule | a parser | all |\n| Ten codes | S9 is wrong here | none |\n")
    project.write(f"{project.spec}/plan.md", "# Plan\n\n## Decisions\n\n| Decision | Why | Alternatives considered | Slices |\n"
                  "|---|---|---|---|\n" + rows)
    project.approve()
    text = project.gate("brief", "S1", ok=True).stdout
    assert "| Round \\| cut | cents | S1, S2 |" in text and "| No new library | rule | all |" in text
    assert "| Upper case codes | habit | S2 |" in text and "floats" not in text and "a parser" not in text
    assert "| Ten codes | S9 is wrong here | none |" in text, "A row in another form stays whole"


def test_brief_in_the_small_lane_needs_no_plan(project):
    (project.root / project.spec / "plan.md").unlink()
    project.write(f"{project.spec}/spec.md", c.SPEC.replace("**Lane**: full", "**Lane**: small"))
    project.approve()
    assert "US1/AC1" in project.gate("brief", "S1", ok=True).stdout


def test_brief_refuses_without_an_approval_or_a_slice(project):
    assert "not approved" in project.gate("brief", "S1", ok=False).stderr
    project.approve()
    assert "no slice S9" in project.gate("brief", "S9", ok=False).stderr
