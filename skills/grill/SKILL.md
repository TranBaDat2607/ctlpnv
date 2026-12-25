---
name: grill
description: Starts a change of code in a repository that has specs/config.json, including small bug fixes. Asks the developer the few decisions that matter, lists the rest, and records all in a spec. Use before writing any code or test there, or on "grill me". "Please fix it" is not a request to skip it; skip it only if the developer says to skip the interview.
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

**Facts are your job, decisions are theirs.** Look up everything the repository can answer. Ask about the choices that
matter, decide the others yourself, and show every one you decided. A choice you make silently is the failure this skill
exists to prevent; so is a developer who is too tired to think about the answer.

**Speak about flow, logic and design.** The developer does not read the code. Describe behaviour, and put file names
only at the end as proof.

**Files in English, conversation in the developer's language.** A language setting applies only to what you say to the
developer. Every file you write is in English, code comments and commit messages too; translate the developer's answers
when you record them. Exceptions: texts the product shows, and a project rule that asks for another language.

**Ask with the AskUserQuestion tool**, never as a question in your reply. One call holds at most four questions with two
to four options each. Put your recommendation first and end its label with "(Recommended)"; its description says why.
The developer can always choose "Other" and answer in their own words. While the dialog is open, your text above it may
be hidden, so each question stands on its own. The question comes first, then two or three short sentences of context:
what happens today, and what depends on the answer. Each option says what it means as behaviour. If the tool is not
available, ask the same questions as plain text, and wait.

## 1. Read before asking

Find where the change lands: entry point, the path through the code, the tests that cover it. Use the Explore agent for
wide searches. Read `.specify/memory/constitution.md`, `design.md` in the spec folder if there is one, the
Clarifications of earlier specs, and what the project's own documents say about this part of the system, such as
`docs/architecture.md` and `docs/flows/`. Their rules hold for this change, and an example in them can become a scenario.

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
it passes.

## 3. Ask in rounds

**Few questions.** At most 4 questions in the small lane and 8 in the full lane, together with `spec` and `plan`: they are
the budget for everything before the approval. In the full lane, keep two for `plan`. Count the `- Q:` lines under
Clarifications. A choice is worth a question if both hold:

- its answer changes what the user gets, or is hard to undo, such as stored data, an interface or a deletion
- the developer could reasonably choose differently from you

Decide every other choice yourself, the way the project already does it or the simplest way that is safe, and record it
as in step 4. If a choice that loses data, money, security or privacy when it is wrong comes up after the budget is used,
ask it all the same and say why. Never fill the budget because it is there.

A round contains the questions that can be answered now. A question that depends on another open question waits for a
later round. At most four per round, in one AskUserQuestion call, the ones with the largest consequences first. For each:

- `header`: what is being decided, in a word or two
- `question`: the question in one sentence, an empty line, then its context
- options: your recommendation first, then the real alternatives, each described as what happens for the user

Before you ask, write each question into `spec.md` under `## Clarifications` as
`- [NEEDS CLARIFICATION: <question>]`. The gate refuses an approval while one is there, so no question can be passed
over. Then ask, and wait for the answers.

**One answer is enough.** If an option can lose something for good, its description says so. Once the developer has chosen
it, record it and go on: ask for no second confirmation and no sentence of acceptance. "Your recommendations" answers
every question that had one.

**Round one always settles the frame:** its first question shows your picture of the change, in both lanes, and the developer
confirms or corrects it. This is their overview, so it stands in the question itself, because text before a dialog often
gets lost. One short line each, in the conversation only, not in a file:

```
Is this the right picture of the change?

Today: <how it works now>
Change: <what will be different; the smallest change or a fuller one>
Difficult part: <what makes it risky or hard to decide>
Left out: <what is out of scope>
Stays: <behaviour that must not change: your proposals for `[preserve]`, from the tests you found>
Lane and checks: <small or full; the optional checks you recommend, or none>
```

Recommend optional checks by risk, such as money, personal data, or code that is hard to undo:

- `checklist`: the spec answers seven kinds of edge cases, each with a scenario or a reason
- `coverage`: review measures how many of the changed lines the tests run through. Offer it only if
  `specs/config.json` has a `coverage` command
- `flaky`: each slice runs its tests several more times to find those that pass by chance

Write the choice under the lane as `**Checks**: checklist, flaky`. Without the line, none is on. The most important
questions about the change itself go into the same call.

**Think first.** In the full lane, pick the decisions from which the developer learns most about this system, at most two.
Ask them without a recommendation: the options in neutral words, none marked. In the closing summary, say in
two or three sentences what you would have chosen and why, and what their choice does better. Their answer stands unless
they change it.

**Behaviour without a test.** When existing behaviour that will change has no test, propose a `[preserve]` scenario for
what must stay, so that a test protects it before the code is touched.

**Later rounds follow the consequences.** Walk through the change as its user and look for what nobody has decided yet:
nothing there, very much there, done twice, done by two people at once, not allowed, interrupted halfway, old data,
who else depends on it. Ask what is worth a question, and decide the rest.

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

- under `## Clarifications`, `### Session <date>`, the answer replaces its marker: `- Q: <question> → A: <answer>`.
  One line, at most two: the question in short, without its context and options, and what was decided. Later steps read
  this file again and again
- limits of scope under `## Assumptions`, ending in "(confirmed by the developer)"
- each choice you made yourself, also under `## Assumptions`: `- <choice>, because <reason>. (decided for the developer)`

## 5. Finish

The small lane usually needs one round, the full lane two or three.

Then summarise in the conversation what you understood, so that it can be checked at a glance: the flow, the rules, what
stays as it is, what is left out, and at most seven of the choices you made yourself: those the developer would notice or
that are hard to undo. Do not ask for a confirmation: the developer corrects
what is wrong, and approves later. The next step is `/ctlpnv:spec`. Write no scenarios, plan or code
here, unless the developer asks to build right away. Then say in one or two lines what is lost (no scenarios, no approval, no proof
of the tests by the gate) and which questions are still open, and build from the Clarifications.
