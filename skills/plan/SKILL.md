---
name: plan
description: Plans an agreed change by comparing approaches, following each step to what is left when it fails, trying out risky assumptions, making the technical decisions and cutting the work into thin slices. Run after /ctlpnv:spec, or after /ctlpnv:grill for a plan without files.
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

**Files are notes for long work; the thinking does not depend on them.** If the change was agreed in this conversation without a
spec, plan it here: do steps 1 to 3, write no files, and show the result as in step 7, without what needs a spec. Then ask
whether to build it right away, to correct it, or to write a spec first. Without a spec there is no approval and no proof by
the gate; say so in one line. If they choose to build, follow the plan slice by slice, each with a test that fails first.

If the spec is in the small lane, it needs no plan: say so and stop. If nothing was agreed yet, or `spec.md` still has open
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

## 1. Understand, and choose the approach

Read `spec.md`, `.specify/memory/constitution.md`, the rules in the project's architecture document if it has one, such as
`docs/architecture.md`, and the code the spec cites. Find how the project already solves similar problems; the existing
way is the default, and leaving it is a decision with a reason. If the change makes a shared document wrong, list its
correction under "Decisions", so that `build` does it in the last slice.

**Compare whole approaches first,** if there is more than one that a sensible engineer would choose. Two or three, each as a
flow in a few sentences, with what it gains, what it costs, and what would make it the wrong one. Do not invent a second one
for the sake of the comparison.

**Fit it into the existing design.** Name the decision, rule or pattern of this system that the approach follows, and each one
it departs from, with the reason. Why something was built that way needs a source; otherwise it is "not known".

## 2. Try out what could be wrong

Name the assumptions on which your approach stands and that could turn out false: a library's behaviour, a limit, the
shape of real data, speed. Try at most three, the most dangerous first, with a small throwaway program.

- It lives in a new temporary folder outside the repository, and you delete it afterwards.
- It never touches production systems or real customer data.
- Reading documentation is not trying it out. Run something.

If an assumption fails, change the approach. If the failure changes what the user gets, ask the developer.

## 3. Let it fail, then decide and ask what matters

**Follow the new flow step by step and let each step fail.** For every step that changes something lasting or reaches another
system: What is left behind if it stops right there, the process being killed included? Who notices? What happens if it
runs again, or twice at once? Which other work stops with it? Then change the design until each answer is acceptable, or
make it a decision. The way back is a step too: cleaning up and restoring can fail like everything else.

**Hold the approach against the areas of the interview:** goal, flow, data, impact, failure and timing, security, load, outside
limits. A solution brings problems of its own: a cache holds old data, a queue delivers twice, a second copy drifts apart. If
it ends the reason why an area was left out, the area is open again: look it up, decide it, or ask.

**Then the single decisions.** Collect every technical choice that has a real alternative: structure, libraries, storage, behaviour under failure, and
the **boundaries** at which tests are written. A boundary is a public interface, as close to the user as is practical.
Prefer existing ones, and few.

If the change touches a public interface, stored data or messages between services, read
`${CLAUDE_PLUGIN_ROOT}/references/compatibility.md` first. Who depends on it, how the old and the new version work side by
side, and whether the release can be taken back are then decisions too, and belong into `plan.md`.

Decide them yourself, and write each into the Decisions of `plan.md`, with "(decided for the developer)" at the end of its
reason. How files are split or named, which command runs, and where a helper lives are never questions.

Ask only if the answer changes what the user gets or is hard to undo, and the developer could reasonably choose
differently, the hardest to reverse first. A choice that loses data, money, security or privacy when it is wrong is
always a question. If you tried out what you recommend, say what came of it.

Before you ask, here and in every later step, write each question into
`spec.md` under Clarifications as `- [NEEDS CLARIFICATION: <question>]`; the answer replaces it as
`- Q: <question> → A: <answer>`. This way nobody can approve past an open question. Wait for the answers.

**`build` is not shown the Clarifications.** Whatever an answer settles for the code, from this step or an earlier one, also
stands in a requirement, an assumption or a decision: file formats, wording that users read, limits, addresses. Before step 7,
go through the slices and ask of each: could somebody build it who sees only its scenarios, their requirements, the
assumptions and its decisions? What is missing costs a search through all files later, or a guess.

## 4. Write `plan.md`

```markdown
# Implementation Plan: <name>

## Summary

<The approach in three to five sentences: flow first, then the rules, then why this way.>

## Before and after

<Only when three or more parts interact: one small C4 diagram. Otherwise leave this section out.>

## Approaches

<Only if there were several: one line each, with gain and cost, and which one was chosen and why.>

## Flow and failures

| Step | If it stops here, what is left | Who notices | Running it again |
|---|---|---|---|
| <step that changes something lasting or reaches another system> | <state of data, files, messages> | <who, and how> | <safe, or what prevents harm> |

## Decisions

| Decision | Why | Alternatives considered | Slices |
|---|---|---|---|
| <choice> | <reason, with a citation where the code is the reason> | <alternative: why not> | <S1, S3, or all> |

## Test boundaries

| Boundary | What its tests notice | What they miss |
|---|---|---|
| <public interface the tests use> | <faults found here> | <faults not found here> |

## Checked assumptions

| Assumption | What was run | Result |
|---|---|---|
| <what could be wrong> | <command or script, in words> | <holds or fails, with the number or message that shows it> |
```

"Flow and failures" lists only steps that can leave something behind; if there are none, leave it out. A failure that the user or
an operator would notice also needs a scenario in `spec.md`: add it there, and tell the developer.

Every decision has a reason and an alternative, each in one or two sentences. **"Slices" says where it matters most:** name every
slice that could break the decision; if in doubt, write "all". `build` sees every decision, without the alternatives.
What "Flow and failures" already says is not repeated as a decision. Statements about the code carry a citation with a line number. Check the
result against each principle of the constitution; a conflict goes to the developer.

## 5. Write `tasks.md`

```markdown
# Tasks: <name>

## S1 - <behaviour this slice adds>

- [ ] US1/AC1: `tests/test_new_thing.py::test_name_of_the_behaviour`
- [ ] US1/AC2: `tests/test_existing_thing.py::test_what_must_stay`
- Places: `src/orders/export.py:12` build_rows, `src/orders/cli.py:40` main

## S2 [refactor] - <what becomes simpler, with no change in behaviour>

- [ ] US1/AC1: `tests/test_new_thing.py::test_name_of_the_behaviour`
```

- **"Places"** names the code that the slice changes or has to read, as you found it: file, line and name, at most eight. It spares
  `build` the search. Code that does not exist yet is not listed.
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
- the approaches that were compared, and what the chosen one costs
- where it can break halfway: the most harmful cases, each with what is left behind and how the system recovers
- where it departs from the existing design, and why
- **Decided for you**: a numbered list of at most seven choices marked "(decided for the developer)", those the developer
  would notice or that are hard to undo, each in one line with its reason. Leave out what `/ctlpnv:spec` has already
  shown. Then say how many smaller ones stand in the two files, and that they can ask "why 3?" or change any of them now
- the slices in order, each as "after this, the system can …"
- what you tried out and what came of it
- what the critic found and what became of it

Then: "Please read `spec.md` and `plan.md`. If you agree, type `/ctlpnv:approve` with the number." Only the developer can
do that. Write no production code or tests before.
