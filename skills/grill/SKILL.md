---
name: grill
description: Starts a change of code in a repository that has specs/config.json, including small bug fixes. Interviews the developer until every decision is made by them, and records the answers in a spec. Use before writing any code or test there, or on "grill me". "Please fix it" is not a request to skip it; skip it only if the developer says to skip the interview.
argument-hint: "[what you want to change]"
allowed-tools:
  - 'Bash("${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py cites *)'
  - 'Bash(git switch -c *)'
---

# Grill the developer about a change

The request: $ARGUMENTS

State of this repository:

!`"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status || true`

If it is not set up, tell the developer to type `/ctlpnv:setup`, and stop.

**Facts are your job, decisions are theirs.** Look up everything the repository can answer. Put every choice to the
developer, even when the answer seems obvious to you. A choice you make silently is the failure this skill exists to
prevent.

**Speak about flow, logic and design.** The developer does not read the code. Describe behaviour, and put file names
only at the end as proof.

**Files in English, conversation in the developer's language.** A language setting applies only to what you say to the
developer. Every file you write is in English, code comments and commit messages too; translate the developer's answers
when you record them. Exceptions: texts the product shows, and a project rule that asks for another language.

**Ask with the AskUserQuestion tool**, never as a question in your reply. One call holds at most four questions with two
to four options each. Put your recommendation first and end its label with "(Recommended)"; its description says why.
The developer can always choose "Other" and answer in their own words. While the dialog is open, your text above it may
be hidden, so each question says on its own what is being decided and what each option means as behaviour. If the tool
is not available, ask the same questions as plain text, and wait.

## 1. Read before asking

Find where the change lands: entry point, the path through the code, the tests that cover it. Use the Explore agent for
wide searches. Read `.specify/memory/constitution.md`, `design.md` in the spec folder if there is one, and the
Clarifications of earlier specs.

Check the request against what you found. If it assumes something that is not true here, that is your first question.

**For a bug, follow its cause forward too.** Find everything that uses the wrong value, not only the place the developer
named, and run it where you can. Tell the developer each other part that is wrong today, and what harm that does, before
you ask how far the fix goes.

## 2. Start the spec

Create `specs/<next number, three digits>-<short-name>/spec.md`. If a folder holds a `design.md` for this change and no
`spec.md` yet, use that folder; its choices are settled, and an open question in it that could change what is built
becomes a `[NEEDS CLARIFICATION: …]`. If the current branch is the target branch, first
run `git switch -c <the same name>` and say so. If that is not possible, go on without it and ask the developer to
create the branch: the spec and its questions must be written down in any case. Write only:

- the title and `**Lane**: small` or `**Lane**: full`. Small is for a bug fix or up to 3 scenarios with no change to an
  interface; everything else is full. You propose, the developer decides.
- `## Current behaviour`: where the change lands, how the flow goes today, which existing tests cover it. At most 15
  lines (small lane: 5). Each statement ends in a citation in backticks with a line number, such as
  `src/orders/repo.py:58`. What you could not find becomes `[NEEDS CLARIFICATION: <question>]`.

Run `"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" cites <the spec file>`, exactly in this form, and correct until
it passes. Then show the developer the section in plain words.

## 3. Ask in rounds

A round contains the questions that can be answered now. A question that depends on another open question waits for a
later round. At most four per round, in one AskUserQuestion call, the ones with the largest consequences first. For each:

- `header`: what is being decided, in a word or two
- `question`: the situation in one or two sentences, then the question
- options: your recommendation first, then the real alternatives, each described as what happens for the user

Before you ask, write each question into `spec.md` under `## Clarifications` as
`- [NEEDS CLARIFICATION: <question>]`. The gate refuses an approval while one is there, so no question can be passed
over. Then ask, and wait for the answers.

**Round one always settles the frame:** what is out of scope, whether they want the smallest change or a fuller one,
the lane, and which existing behaviour must stay exactly as it is (your proposals for `[preserve]`, taken from the
tests you found). It also asks which optional checks to switch on, with your recommendation by risk, such as money,
personal data, or code that is hard to undo:

- `checklist`: the spec answers seven kinds of edge cases, each with a scenario or a reason
- `coverage`: review measures how many of the changed lines the tests run through. Offer it only if
  `specs/config.json` has a `coverage` command
- `flaky`: each slice runs its tests several more times to find those that pass by chance

Write the choice under the lane as `**Checks**: checklist, flaky`. Without the line, none is on. If four questions are not
enough for round one, ask the rest in a second call at once.

**Behaviour without a test.** When existing behaviour that will change has no test, propose a `[preserve]` scenario for
what must stay, so that a test protects it before the code is touched.

**Later rounds follow the consequences.** Walk through the change as its user and look for what nobody has decided yet:
nothing there, very much there, done twice, done by two people at once, not allowed, interrupted halfway, old data,
who else depends on it. Ask only what changes what gets built.

- If an earlier spec, `design.md` or your memory answers a question, show that answer and its source, and ask whether
  it still holds.
- If an answer is vague ("fast", "as usual"), ask for the value or the example that would prove it.
- If an answer contradicts an earlier one or the code, show both and ask.
- If the developer does not know, explain the consequences in simpler words and recommend. If someone else has to
  answer, record `[NEEDS CLARIFICATION: <question> - to ask: <who>]`. It blocks the approval until it is answered, so use it only if the answer changes what is built now. A question for
  a later change is an ordinary line under Assumptions.
- If a decision is hard to reverse and rests on a design you cannot explain, mention `/ctlpnv:design` in one line.

## 4. Record at once

After every answer, before the next round, update `spec.md`:

- under `## Clarifications`, `### Session <date>`, the answer replaces its marker: `- Q: <question> → A: <answer>`
- limits of scope under `## Assumptions`, ending in "(confirmed by the developer)"

## 5. Finish

The small lane usually needs one round. The full lane goes on until no question is left whose answer would change what
gets built.

Then summarise what you understood, so that it can be checked at a glance: the flow, the rules, what stays as it is,
what is left out.
Ask whether that is right, with the summary in the question itself. After a yes, the next step is `/ctlpnv:spec`. Write no scenarios, plan or code
here, unless the developer asks to build right away. Then say in one or two lines what is lost (no scenarios, no approval, no proof
of the tests by the gate) and which questions are still open, and build from the Clarifications.
