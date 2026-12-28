---
name: grill
description: Starts a change of code in a repository that has specs/config.json, including small bug fixes. Asks the developer the few decisions that matter, and lists the rest. Use before writing any code or test there, or on "grill me". "Please fix it" is not a request to skip it; skip it only if the developer says to skip the interview.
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

**The interview happens in the conversation and is always complete.** Files are notes, so that nothing gets lost in long work.
A small change needs none, and leaving them out shortens no step below. If the repository is not set up, work without
notes, and name `/ctlpnv:setup` only if the developer wants a spec.

**Facts are your job, decisions are theirs.** Look up everything the repository can answer. Ask about the choices that
matter, decide the others yourself, and show every one you decided. A choice you make silently is the failure this skill
exists to prevent; so is a developer who is too tired to think about the answer.

**Speak about flow, logic and design.** The developer does not read the code. Describe behaviour, and put file names
only at the end as proof.

**Files in English, conversation in the developer's language.** A language setting applies only to what you say to the
developer. Every file you write is in English, code comments and commit messages too; translate the developer's answers
when you record them. Exceptions: texts the product shows, and a project rule that asks for another language.

## 1. Read before asking

Find where the change lands: entry point, the path through the code, the tests that cover it. Use the Explore agent for
wide searches. Read `.specify/memory/constitution.md`, `design.md` in the spec folder if there is one, the
Clarifications of earlier specs, and what the project's own documents say about this part of the system, such as
`docs/architecture.md` and `docs/flows/`. Their rules hold for this change, and an example in them can become a scenario.

Check the request against what you found. If it assumes something that is not true here, that is your first question.

**For a bug, follow its cause forward too.** Find everything that uses the wrong value, not only the place the developer
named, and run it where you can. Tell the developer each other part that is wrong today, and what harm that does, before
you ask how far the fix goes.

## 2. Keep track of eight areas

Every change is examined in all eight, whatever its size:

| Area | What has to be clear |
|---|---|
| Goal and scope | who needs it, when it is done, what is left out |
| Flow | what the user does and sees, also when there is nothing or an error |
| Data | what is stored, what is unique, what happens to old data |
| Impact | who uses what changes here, and what would go wrong for them |
| Failure and timing | interrupted halfway, done twice, two at once |
| Security and permission | who may do it, what is sensitive |
| Load and operation | how much, how fast, who notices when it breaks |
| Outside limits | other systems, rules, deadlines |

Each area has a state **and what that state rests on**:

- **open**: what is missing
- **clear**: the place in the code, the developer's answer, or your own choice with its reason
- **not relevant**: the condition that makes it so, such as "load: only an admin exports, a few times a day"

Start with what the code and the request show. Missing evidence is "open", never "not relevant".

**After every round of answers, before you ask or build anything:**

1. If an answer names another feature or system, read that part of the code. Look only at how the two affect each
   other. If the change grows by this, ask whether the other part becomes a change of its own.
2. Hold the answers against what **each** of the eight states rests on, the closed ones first. What no longer holds
   makes its area open again: "the nightly report uses the export too" ends "only an admin exports".
3. Look up what can be looked up. Of the rest, ask what earns a question by section 3, and decide the others.
4. Tell the developer in one line which area opened again and why. Do not show the whole list each time.

The rounds end when no area is open and the last answers opened none.

## 3. Ask in rounds

**A question has to earn its place.** A choice is worth one if both hold:

- its answer changes what the user gets, or is hard to undo, such as stored data, an interface or a deletion
- the developer could reasonably choose differently from you

A choice that loses data, money, security or privacy when it is wrong is always a question. Decide every
other one yourself, the way the project already does it or the simplest way that is safe, and
show it in the summary.

A round contains the questions that can be answered now, the ones with the largest consequences first. A question that
depends on another open question waits for a later round.

**With notes:** Before you ask, write each question into `spec.md` under `## Clarifications` as
`- [NEEDS CLARIFICATION: <question>]`. The gate refuses an approval while one is there, so no question can be passed
over. Then ask, and wait for the answers.

**One answer is enough.** If an option can lose something for good, its description says so. Once the developer has chosen
it, go on: ask for no second confirmation and no sentence of acceptance. "Your recommendations" answers
every question that had one.

**Round one always settles the frame:** its first question shows your picture of the change, and the developer
confirms or corrects it. This is their overview, so it stands in the question itself, because text before a dialog often
gets lost. One short line each, in the conversation only, not in a file:

```
Is this the right picture of the change?

Today: <how it works now>
Change: <what will be different; the smallest change or a fuller one>
Difficult part: <what makes it risky or hard to decide>
Left out: <what is out of scope>
Stays: <behaviour that must not change: your proposals for `[preserve]`, from the tests you found>
Way on: <build right away without files, or with a spec: small or full lane, and the optional checks>
```

**The way on is the developer's choice.** Recommend building right away if you can finish the change in this conversation and
undo it easily. Recommend a spec if the work is long, needs several slices, is hard to undo, or `missing_spec` in
`specs/config.json` is `block`. If a small change grows during the interview, say so and offer the spec then.

With a spec, recommend optional checks by risk, such as money, personal data, or code that is hard to undo:

- `checklist`: the spec answers seven kinds of edge cases, each with a scenario or a reason
- `coverage`: review measures how many of the changed lines the tests run through. Offer it only if
  `specs/config.json` has a `coverage` command
- `flaky`: each slice runs its tests several more times to find those that pass by chance

Write the choice into `spec.md` under the lane as `**Checks**: checklist, flaky`. Without the line, none is on. Ask the most
important questions about the change itself together with this one.

**Think first.** In the full lane, pick the decisions from which the developer learns most about this system. Ask these without
a recommendation: the options in neutral words, none marked. Recommend an answer for the others. In the closing summary, say
in two or three sentences what you would have chosen and why, and what their choice does better. Their answer stands unless
they change it.

**Behaviour without a test.** When existing behaviour that will change has no test, propose a `[preserve]` scenario for
what must stay, so that a test protects it before the code is touched. Without a spec, write that test first.

**Later rounds follow the consequences**, by the four steps after every round.

- If an earlier spec, `design.md` or your memory answers a question, show that answer and its source, and ask whether
  it still holds.
- If an answer is vague ("fast", "as usual"), ask for the value or the example that would prove it.
- If an answer contradicts an earlier one or the code, show both and ask.
- If the developer does not know, explain the consequences in simpler words and recommend. If someone else has to
  answer, name the question and who. It holds the work up only if the answer changes what is built now.
- If a decision is hard to reverse and rests on a design you cannot explain, mention `/ctlpnv:design` in one line.

**Before you finish, two last checks:**

- Ask once what the repository cannot show: another system, an earlier incident, a rule or a deadline that touches this
  change. "Not known" is an answer. Leave it out if the developer has already told you.
- Imagine the change has run for a month and has caused an incident. Name for yourself the most likely causes, and check that
  each one is settled. If one is not, its area is open.

## 4. Notes, only with a spec

Skip this step if the developer builds right away. Once a spec is chosen, write down what is known so far:

- Create `specs/<next number, three digits>-<short-name>/spec.md`. If a folder holds a `design.md` for this change and no
  `spec.md` yet, use that folder; its choices are settled, and an open question in it that could change what is built
  becomes a `[NEEDS CLARIFICATION: …]`. If the current branch is the target branch, first run
  `git switch -c <the same name>` and say so. If that is not possible, go on and ask the developer to create the branch.
- The title and `**Lane**: small` or `**Lane**: full`. Small is for a bug fix or up to 3 scenarios with no change to an
  interface; everything else is full.
- `## Current behaviour`: where the change lands, how the flow goes today, which existing tests cover it. At most 15
  lines (small lane: 5). Each statement ends in a citation in backticks with a line number, such as
  `src/orders/repo.py:58`. What you could not find becomes `[NEEDS CLARIFICATION: <question>]`.
  Run `"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" cites <the spec file>`, exactly in this form, and correct until it passes.

After every answer, before the next round:

- under `## Clarifications`, `### Session <date>`, the answer replaces its marker: `- Q: <question> → A: <answer>`.
  One line, at most two: the question in short, without its context and options, and what was decided. Later steps read
  this file again and again
- limits of scope under `## Assumptions`, ending in "(confirmed by the developer)"
- a question that somebody else has to answer: `[NEEDS CLARIFICATION: <question> - to ask: <who>]` if the answer changes what
  is built now, otherwise a line under Assumptions
- each choice you made yourself, also under `## Assumptions`: `- <choice>, because <reason>. (decided for the developer)`

## 5. Finish

Summarise in the conversation what you understood, so that it can be checked at a glance: the flow, the rules, what
stays as it is, what is left out, which areas are not relevant and why, what is still not known, and at most seven of the
choices you made yourself: those the developer would notice or that are hard to undo. Do not ask for a
confirmation: the developer corrects what is wrong.

- **With a spec:** the next step is `/ctlpnv:spec`. Write no scenarios, plan or code here, unless the developer now asks to
  build right away.
- **Building right away:** only if the developer chose it. If the request was only to be grilled, stop here. If the
  change writes in several steps that can stop halfway, or there is more than one sensible approach, recommend `/ctlpnv:plan`
  first: it also works without a spec. Otherwise say in one line that there is no approval and no proof by the gate, and go on: write a test for the new behaviour and see it fail,
  then the code, then run all tests. Stay inside the change, keep what others depend on working, and ask if a decision
  that matters turns up. If the project has no tests, say how you checked it instead. At the end explain what the system
  can do now, how the flow changed, and what in the "Impact" area you checked. Commit only when the developer asks.
