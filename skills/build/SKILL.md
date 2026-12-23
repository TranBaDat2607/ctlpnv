---
name: build
description: Builds an approved spec test-first, one slice at a time, and explains each slice as behaviour. Best after /ctlpnv:approve, in a cleared conversation. Without an approved spec it warns about what is missing and lets the developer decide.
argument-hint: "[spec number, such as 007]"
disable-model-invocation: true
allowed-tools:
  - 'Bash("${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py brief *)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py red *)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py green *)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py done *)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py can-fail *)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py break *)'
  - 'Read(/${CLAUDE_PLUGIN_ROOT}/references/**)'
---

# Build the change

Spec: $ARGUMENTS

!`"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status || true`

`GATE` below stands for `"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py"`. Run it in exactly this form, one command at a time,
always with one of the command words below and with nothing before or after it: only this is already permitted. It prints
the next step; follow it. `GATE status` shows the state again.

**Files in English, conversation in the developer's language.** A language setting applies only to what you say to the
developer. Every file you write is in English, code comments and commit messages too; translate the developer's answers
when you record them. Exceptions: texts the product shows, and a project rule that asks for another language.

**Ask with the AskUserQuestion tool**, never as a question in your reply. One call holds at most four questions with two
to four options each. Put your recommendation first and end its label with "(Recommended)"; its description says why.
The developer can always choose "Other" and answer in their own words. While the dialog is open, your text above it may
be hidden, so each question stands on its own. The question comes first, then two or three short sentences of context:
what happens today, and what depends on the answer. Each option says what it means as behaviour. If the tool is not
available, ask the same questions as plain text, and wait.

## If no spec is approved

Nothing blocks the build, so the warning is your job. This also holds if the repository is not set up. If a spec is
approved, skip this section.

1. Collect what is known: the request, this conversation, and `spec.md` with its Clarifications if there is one.
2. Tell the developer what is missing: the steps that were left out, every open question, and each
   decision you would have to guess. Name them as behaviour, such as "nobody has said what happens to an empty order".
   Say also that the gate cannot prove the tests of this change and that CI may report it as a change without a spec.
3. Ask how to go on: "Complete the spec first" (recommended if a guess could change what the user gets) or "Build now".
   If the developer has already said in this conversation that they want to build without a spec, do not ask this again.
4. On "Complete the spec first", name the next command and stop. On "Build now", first ask the open questions whose answer
   changes what gets built, never fill them with a silent guess, and then build:
   - Write a test first where the project has tests, and see it fail before you write the code. Run the project's tests at
     the end. Skip the `GATE` commands `red`, `green`, `can-fail`, `break` and `done`: they need an approved spec.
   - Follow "How to write the code" below.
   - Do not claim that the change was approved or proven by the gate. End as in "After a slice", and list what was
     decided along the way.

Except for the next section, the rest of this skill is for an approved spec.

## How to write the code

What the spec and the plan decided comes first, then the project's own rules and style, then these. If a decision
contradicts one of the first two rules, ask before you follow it.

- **What others depend on keeps working.** A change to a public interface, stored data or messages between services must
  work while the old version still runs, and leave a way back. Find who uses it before you change it. Whatever the plan
  does not settle here is a missing decision that matters. Before such a change, read
  `${CLAUDE_PLUGIN_ROOT}/references/compatibility.md`.
- **Never leave out to save code:** checks of input from outside, error handling that prevents data loss, security,
  accessibility.
- **Reuse before you write.** Take the first that fully works: what the project has, the standard library or the
  platform, an installed dependency, new code. Before you write a helper, search for an existing one by the calls it
  would make, by likely names, and in the place where it would live.
- **Clear beats short.** Build what is needed now: no option, wrapper or abstraction for later. A few plain lines are
  better than one that has to be deciphered.
- **Stay inside the change.** Name other problems you see; do not fix them. If the code must be restructured first, ask
  whether to add a `[refactor]` slice for it.

## Standing rules, for the whole build

- `spec.md`, `plan.md` and `tasks.md` are all you build from. What they do not say has not been agreed. The decisions in
  `plan.md` hold from the first slice on, also where no test asks for them yet.
- **A missing decision stops the work only if it matters:** the answer changes what the user gets or what `spec.md` or
  `plan.md` says, or it is hard to undo. Then ask, with two to four options and your recommendation first, and wait. Write
  the answer into `tasks.md` under the slice: `- Decision: <what and why> (confirmed by the developer)`. If it changes
  what the spec or plan says, change that file too; the developer then approves again. Take every other decision yourself
  and go on: `- Decision: <what and why> (decided while building)`. Name it after the slice.
- **When a `GATE` command refuses, do what its message says.** Never write `approval.json` or `evidence.jsonl` yourself:
  they are the gate's record.
- **No hook watches your edits, so keep the order yourself:** production code only after `red` has succeeded for the slice.
- Ask before you change a dependency file, `specs/config.json` or the constitution.
- Commit only when the developer asks.

## Before a slice

`GATE brief S1` prints what this slice needs from the spec folder: its scenarios and requirements, the assumptions, and
all decisions of the plan and of other slices, word for word. **Do not open `spec.md`, `plan.md` or `tasks.md` besides
it**; that would only repeat them. At the end it lists what it left out, such as the Clarifications, with line numbers. Read
one of those parts only if the brief leaves something open, and before you ask the developer.

**Read only what the slice needs.** Whatever you read is sent again with every later step.

- Search for the functions the slice touches and read those parts, with what calls them. Read a whole file only if it is
  short or the slice changes most of it.
- Do not read again what already stands in this conversation and has not changed.
- Send long output to a file and read the lines that matter.
- This saves reading, not care: read whatever a change could break.

Give the developer a short brief: the behaviour to be added, where it fits into the flow, and how the test will prove it.
For the first slice, go on directly.

## One slice

1. **Tests.** Write the tests that `tasks.md` names for this slice, at the boundary from `plan.md`.
   - The expected value comes from the scenario, written out. A test that computes it the way the code does can never
     disagree with the code.
   - Test what can be observed from outside. Replace only what lies outside the system, such as a network service.
   - A test must survive a change of structure that keeps the behaviour.
2. **Show that protecting tests can fail**, for every scenario the gate names. These are `[preserve]` scenarios, and
   new ones whose behaviour an earlier slice already brought:

   ```
   GATE can-fail US1/AC2 --file <code file> --old '<text that occurs once>' --new '<text that makes it wrong>' --what '<what is broken, in plain words>'
   ```

   Break the rule the scenario protects in a way someone could do by mistake. The gate changes the file for a moment
   and restores it; do not edit it yourself.
3. **Red.** `GATE red S1`. The new tests must fail because the behaviour is missing. If it reports "could not run", make
   sure that the missing code is the only reason.
4. **Code.** The simplest code that passes, by "How to write the code". Run the tests as often as you like.
5. **Green.** `GATE green S1`. If a test turns out to be wrong, say so and explain why before changing it; then run
   `red` again.
6. **Tidy up** the code of this slice: names, duplication, anything the slice does not need. The behaviour stays and the
   tests stay green. Stop where the code would get shorter but harder to read.
7. **Break the new code**, until every test of a `[new]` scenario has noticed a break. One break may serve several tests:

   ```
   GATE break US1/AC1 --file <code file> --old '<text that occurs once>' --new '<text that makes it wrong>' --what '<what is broken, in plain words>'
   ```

   - Choose a break that makes the result wrong instead of crashing the code: a crash is noticed even by a test that
     checks nothing. Pick a mistake someone could make.
   - It may only replace lines that this spec changed, or those directly next to a deletion. For a file that this spec
     deleted, or whose file mode alone it changed, give `--restore` in place of `--old` and `--new`.
   - The gate restores the code and writes the break into `tasks.md`, where CI reads it. Delete a line there only when the
     gate asks for it, and change nothing else there.
   - If no test notices, the test is too weak: improve it and run `red` again.
8. **Done.** `GATE done S1` runs the full suite, or the nearby tests if the settings name a command for them, and the
   linter if the project has one, and tries the breaks again. If a
   break of an earlier slice no longer applies, record it again. Report what it printed, not more. The
   gate ticks the lines of the slice in `tasks.md`; do not edit them yourself.

## After a slice

Explain the slice to someone who knows the business but has not seen the code. Speak of orders, files and users, not of
functions, libraries or test names. Cover only what this slice changed:

- what the system can do now, and how the flow changed
- why it was built this way
- what could break, and whether a test would notice
- decisions that were added, and what was broken on purpose to check the tests

End with one line for whoever wants to check: the places that changed, as `path:line`.

If `pace` in `specs/config.json` is `slice`, say in two sentences what the next slice adds and ask whether to go on, with
the options "Go on" and "Continue after /clear". Recommend "Go on" after the first slice of this conversation, and
"Continue after /clear" from the second on: every step sends the whole conversation again, and the next slice needs only
its brief. Say this reason in the option. On "Go on", start the next slice. On "Continue after /clear", first make sure
that every decision of this conversation stands in `tasks.md`. Then tell the developer to type `/clear` and
`/ctlpnv:build` with the number, now or later, and stop. If `pace` is `spec`, go on to the next slice directly.

## At the end

When the gate says that all slices are done, give the same explanation for the whole change and name the next step:
`/ctlpnv:review`.
