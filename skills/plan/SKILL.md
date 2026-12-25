---
name: plan
description: Plans an agreed spec by trying out risky assumptions, making the technical decisions and showing them to the developer, and cutting the work into thin slices with named tests. Full lane only. Run after /ctlpnv:spec.
argument-hint: "[spec number, such as 007]"
disable-model-invocation: true
allowed-tools:
  - 'Bash("${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py cites *)'
  - 'Read(/${CLAUDE_PLUGIN_ROOT}/references/**)'
---

# Plan the change

Spec: $ARGUMENTS (if empty, the newest one that is not approved)

!`"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status || true`

If the spec is in the small lane, it needs no plan: say so and stop. If there is no `spec.md`, or it still has open
questions or no scenarios, say what is missing and what you would have to guess. Then ask whether to go back to
`/ctlpnv:grill` or `/ctlpnv:spec` (Recommended) or to settle the gaps here, and record the answers in `spec.md`.

**Diagrams follow the C4 model, in Mermaid's C4 syntax.** `C4Context` shows the system and what surrounds it,
`C4Container` its applications and data stores, `C4Component` the inside of one container, `C4Deployment` where it runs.
In arc42 these are the context, the building blocks of level 1 and 2, and the deployment view. One level per diagram, at
most nine elements, and a `title`. Every element has a name, its technology and a short description; every `Rel` has a
verb and the technology. A flow over time is a `sequenceDiagram`. Each diagram is a `mermaid` block of its own, not inside
a list or a quote.

**Files in English, conversation in the developer's language.** A language setting applies only to what you say to the
developer. Every file you write is in English, code comments and commit messages too; translate the developer's answers
when you record them. Exceptions: texts the product shows, and a project rule that asks for another language.

**Ask with the AskUserQuestion tool**, never as a question in your reply. One call holds at most four questions with two
to four options each. Put your recommendation first and end its label with "(Recommended)"; its description says why.
The developer can always choose "Other" and answer in their own words. While the dialog is open, your text above it may
be hidden, so each question stands on its own. The question comes first, then two or three short sentences of context:
what happens today, and what depends on the answer. Each option says what it means as behaviour. If the tool is not
available, ask the same questions as plain text, and wait.

## 1. Understand

Read `spec.md`, `.specify/memory/constitution.md`, the rules in the project's architecture document if it has one, such as
`docs/architecture.md`, and the code the spec cites. Find how the project already solves similar problems; the existing
way is the default, and leaving it is a decision with a reason. If the change makes a shared document wrong, list its
correction under "Decisions", so that `build` does it in the last slice.

## 2. Try out what could be wrong

Name the assumptions on which your approach stands and that could turn out false: a library's behaviour, a limit, the
shape of real data, speed. Try at most three, the most dangerous first, with a small throwaway program.

- It lives in a new temporary folder outside the repository, and you delete it afterwards.
- It never touches production systems or real customer data.
- Reading documentation is not trying it out. Run something.

If an assumption fails, change the approach. If the failure changes what the user gets, ask the developer.

## 3. Decide, and ask what matters

Collect every technical choice that has a real alternative: structure, libraries, storage, behaviour under failure, and
the **boundaries** at which tests are written. A boundary is a public interface, as close to the user as is practical.
Prefer existing ones, and few.

If the change touches a public interface, stored data or messages between services, read
`${CLAUDE_PLUGIN_ROOT}/references/compatibility.md` first. Who depends on it, how the old and the new version work side by
side, and whether the release can be taken back are then decisions too, and belong into `plan.md`.

Decide them yourself, and write each into the Decisions of `plan.md`, with "(decided for the developer)" at the end of its
reason. How files are split or named, which command runs, and where a helper lives are never questions.

Ask only if the answer changes what the user gets or is hard to undo, and the developer could reasonably choose
differently: in one AskUserQuestion call, the hardest to reverse first. Everything before the approval has at most 8
questions, `/ctlpnv:grill` and `/ctlpnv:spec` included; count the `- Q:` lines under Clarifications. Go over it only for
a choice that loses data, money, security or privacy when it is wrong. Each option says what it means for flow, rules
and later changes, in plain words. The description of your recommendation mentions the result if you tried it out.

Before you ask, here and in every later step, write each question into
`spec.md` under Clarifications as `- [NEEDS CLARIFICATION: <question>]`; the answer replaces it as
`- Q: <question> → A: <answer>`. This way nobody can approve past an open question. Wait for the answers.

## 4. Write `plan.md`

```markdown
# Implementation Plan: <name>

## Summary

<The approach in three to five sentences: flow first, then the rules, then why this way.>

## Before and after

<Only when three or more parts interact: one small C4 diagram. Otherwise leave this section out.>

## Decisions

| Decision | Why | Alternatives considered |
|---|---|---|
| <choice> | <reason, with a citation where the code is the reason> | <alternative: why not> |

## Test boundaries

| Boundary | What its tests notice | What they miss |
|---|---|---|
| <public interface the tests use> | <faults found here> | <faults not found here> |

## Checked assumptions

| Assumption | What was run | Result |
|---|---|---|
| <what could be wrong> | <command or script, in words> | <holds or fails, with the number or message that shows it> |
```

Every decision has a reason and an alternative, each in one or two sentences: `build` reads all of them for every slice. Statements about the code carry a citation with a line number. Check the
result against each principle of the constitution; a conflict goes to the developer.

## 5. Write `tasks.md`

```markdown
# Tasks: <name>

## S1 - <behaviour this slice adds>

- [ ] US1/AC1: `tests/test_new_thing.py::test_name_of_the_behaviour`
- [ ] US1/AC2: `tests/test_existing_thing.py::test_what_must_stay`

## S2 [refactor] - <what becomes simpler, with no change in behaviour>

- [ ] US1/AC1: `tests/test_new_thing.py::test_name_of_the_behaviour`
```

- A slice goes through all layers and adds behaviour that can be tested alone. The first one is the thinnest version of
  the main path.
- Every scenario appears with at least one test, written as `file::test name`. The name describes the behaviour.
- Put tests for `[new]` scenarios into other files than tests for `[preserve]` scenarios: a new test often cannot load
  before the code exists, and would stop the others.
- A `[new]` scenario belongs to the first slice whose code will make it true, even if it looks like a detail of a later
  one. In a later slice its test would already pass and could not go red.
- A `[preserve]` scenario belongs to the first slice that could break it.
- Work that changes no behaviour is a slice of its own, marked `[refactor]`. Its tests must already pass.
- Cut slices by behaviour, not by size.

## 6. Review and check

Start the `ctlpnv:spec-critic` agent with the stage "plan" and the paths of the spec folder and the constitution. Give it
no summary of the conversation. Wait for its report. Correct what is only text; treat decisions as in step 3, and wait for any answers
before step 7.

Run `"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status`, in exactly this form and with nothing before or after it: only this form is
already permitted. Resolve what it lists, until only the approval is left.

## 7. Show

Tell the developer, without code:

- the flow after the change, and the diagram if there is one
- **Decided for you**: a numbered list of at most seven choices marked "(decided for the developer)", those the developer
  would notice or that are hard to undo, each in one line with its reason. Leave out what `/ctlpnv:spec` has already
  shown. Then say how many smaller ones stand in the two files, and that they can ask "why 3?" or change any of them now
- the slices in order, each as "after this, the system can …"
- what you tried out and what came of it
- what the critic found and what became of it

Then: "Please read `spec.md` and `plan.md`. If you agree, type `/ctlpnv:approve` with the number." Only the developer can
do that. Write no production code or tests before.
