---
name: spec
description: Writes the spec of a change from the answers of the grilling, with numbered requirements and testable scenarios, and has it reviewed. Run after /ctlpnv:grill.
argument-hint: "[spec number, such as 007]"
disable-model-invocation: true
allowed-tools:
  - 'Bash("${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py cites *)'
---

# Write the spec

Spec: $ARGUMENTS (if empty, the newest one that is not approved)

!`"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status || true`

Work from `spec.md` as the grilling left it. This is writing, not interviewing: everything you need is in
Clarifications and Assumptions. Fill a gap you find now by the rule in "Review" below, never silently.

**If there was no grilling**, or it left out what you need, do not refuse. Say in a few lines what is missing, and ask
whether to run `/ctlpnv:grill` first (Recommended) or to settle the gaps here. If here, create the spec folder if there
is none, as `specs/<next number, three digits>-<short-name>/spec.md`, ask the questions whose answers change what gets
built, and record them under Clarifications.

**Files in English, conversation in the developer's language.** A language setting applies only to what you say to the
developer. Every file you write is in English, code comments and commit messages too; translate the developer's answers
when you record them. Exceptions: texts the product shows, and a project rule that asks for another language.

**Ask with the AskUserQuestion tool**, never as a question in your reply. One call holds at most four questions with two
to four options each. Put your recommendation first and end its label with "(Recommended)"; its description says why.
The developer can always choose "Other" and answer in their own words. While the dialog is open, your text above it may
be hidden, so each question stands on its own. The question comes first, then two or three short sentences of context:
what happens today, and what depends on the answer. Each option says what it means as behaviour. If the tool is not
available, ask the same questions as plain text, and wait.

## 1. Complete `spec.md`

Keep what is there and add the missing parts of this form. Leave out sections that do not apply.

```markdown
# Feature Specification: <name>

**Lane**: <small or full>

## Current behaviour

- <where the change lands, one line each, ending in a citation such as `src/orders/repo.py:58`>
- <how the flow goes today>
- Existing test: <what it protects>, see `tests/test_orders.py:12`.

## Clarifications

### Session <YYYY-MM-DD>

- Q: <question> → A: <answer>

### User Story 1 - <name> (Priority: P1)

<Who wants what, and why, in one or two sentences.>

**Acceptance Scenarios**:

1. [new] **Given** <situation>, **When** <action>, **Then** <result with a concrete value> (FR-001)
2. [preserve] **Given** <situation>, **When** <action>, **Then** <what must stay as it is> (FR-002)

## Requirements

- **FR-001**: <what the system must do>
- **FR-002**: <what the system must keep doing>

## Assumptions

- Out of scope: <what is left out>. (confirmed by the developer)
- <choice>, because <reason>. (decided for the developer)
```

- **Stories** are ordered by importance, and each is useful alone.
- **Scenarios** are the heart: each becomes a test. One situation, one action, one result that can be observed from
  outside. Write concrete values: "the file contains 3 rows", not "the export is correct". The test will take its
  expected value from here.
- Mark every scenario. `[new]`: does not happen today. `[preserve]`: happens today and must not change.
- **More than about 12 scenarios** are usually two changes. If the stories are useful apart, propose to keep the first ones
  and to give the others a spec of their own later. The developer decides; this counts as a question.
- **Requirements** say what, not how. Each is named in at least one scenario, in brackets at its end.
- Every answer in Clarifications that affects behaviour appears in a scenario, a requirement or an assumption: `build` is
  not shown the Clarifications.
- What must be fast, large or secure gets a number.
- **Optional checks** stand under the lane if the developer switched any on: `**Checks**: checklist, coverage, flaky`.
- **With `checklist` on**, add `## Edge cases` with exactly these seven lines, each with a scenario or a reason:

  ```markdown
  ## Edge cases

  - boundary values: US1/AC3
  - empty, one and many: US1/AC4, US1/AC5
  - invalid input: US1/AC6
  - failure halfway: does not apply - nothing is written
  - no permission: does not apply - <reason>
  - done twice or at the same time: US1/AC7
  - old data: does not apply - <reason>
  ```

- **A test that this change deletes, renames or skips on purpose** is listed under `## Removed tests`, one per line:
  ``- `tests/test_orders.py::test_total` - replaced by test_total_rounding``. Review and CI fail for every other test that
  disappears. A changed test file that does not run on the old code is listed there by its path alone, with a reason.

In the **small lane** also write `tasks.md` with a single slice, S1. The form is the same as in the full lane; leave out
its S2 here:

```markdown
# Tasks: <name>

## S1 - <behaviour this slice adds>

- [ ] US1/AC1: `tests/test_new_thing.py::test_name_of_the_behaviour`
- [ ] US1/AC2: `tests/test_existing_thing.py::test_what_must_stay`

## S2 [refactor] - <what becomes simpler, with no change in behaviour>

- [ ] US1/AC1: `tests/test_new_thing.py::test_name_of_the_behaviour`
```

Each line is a scenario and its tests as `file::test name`. Put tests for `[new]` scenarios into other files than tests
for `[preserve]` scenarios: a new test often cannot load before the code exists, and would stop the others.

## 2. Review

Start the `ctlpnv:spec-critic` agent with the stage "draft spec" and the paths of the spec folder and the constitution.
Give it no summary of the conversation. Wait for its report.

- Text that only needs correcting: correct it.
- A gap in what the user gets: decide it yourself, the way the project already does it or the simplest way that is safe,
  and record it under Assumptions: `- <choice>, because <reason>. (decided for the developer)`.
- Ask only if the answer changes what the user gets or is hard to undo, and the developer could reasonably choose
  differently. The limit is 4 questions in the small lane and 8 in the full lane for everything before the approval, two
  of the 8 kept for `/ctlpnv:plan`; count the `- Q:` lines under Clarifications. Go over it only for a choice that
  loses data, money, security or privacy when it is wrong. Before you ask, write each question into `spec.md` under Clarifications as
  `- [NEEDS CLARIFICATION: <question>]`; the answer replaces it. This way nobody can approve past an open question.
- Questions about how it is built, such as libraries, interfaces or error types, wait for `/ctlpnv:plan`.

## 3. Check

Run `"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status`, in exactly this form and with nothing before or after it: only this form is
already permitted. It lists what stands in the way of an approval. Resolve all of it;
in the full lane, a missing `plan.md` and `tasks.md` are normal at this point.

## 4. Show

Tell the developer, without file names or code:

- what will be different, as a short story of the flow
- each scenario in one plain sentence, first the new ones, then what stays
- what the critic found and what became of it
- **Decided for you**: a numbered list of at most seven choices marked "(decided for the developer)", those the developer
  would notice or that are hard to undo, each in one line with its reason. Then say how many smaller ones stand in
  `spec.md`, and that they can ask "why 3?" or change any of them before the approval.

Next step: `/ctlpnv:plan` in the full lane. In the small lane the developer reads `spec.md` and types `/ctlpnv:approve` with
the number.
