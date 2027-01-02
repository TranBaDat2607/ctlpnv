# Changelog

Versions follow [semantic versioning](https://semver.org). A change that makes a gate stricter is a major version, from
1.0.0 on.

## Unreleased

- **Ask for a diagram in your own words and Claude draws it with ctlpnv**, in the terminal and in every project, instead of ASCII
  art, a web page or another tool. Name a tool, a format or a file and Claude does that instead. To switch it off, set "Draw
  diagrams with ctlpnv" to off in `/config`. It is an instruction, so Claude can still miss it.
- **New command `/ctlpnv:demo`**: runs the real product through scenarios and shows what was expected and what happened. Call it at
  any time, with a spec number, a feature, a pull request or nothing. It needs no spec and no `/ctlpnv:setup`, and changes no code.
  `/ctlpnv:demo all` writes scenarios for the whole project to `docs/scenarios.md` and runs those you choose.
- Claude can now start `diagram` by itself. It then only draws; the typed command `/ctlpnv:diagram` still writes the document.

## 0.9.0 - 2026-12-28

- **`grill` looks at every change in eight areas**, from scope to load, and goes back to one when an answer of yours changes it.
  Before the end it asks what the repository cannot show.
- **Small changes need no spec.** The interview is the same, but takes place in the conversation. You then choose to build right
  away, test first and without approval or proof by the gate, or to write a spec. `grill` also works without `/ctlpnv:setup`.
- **`plan` shows where a change can stop halfway**, what is left then, and whether it can run again. It compares approaches where
  there are several, says where it departs from the existing design, and also works without a spec, in the conversation.
- `spec` names who is affected by a change, and why something was not considered.
- **`build` reads less.** The plan tells it which code each slice needs, and rejected alternatives are left out. What
  you answer during `plan` is now written where `build` sees it. Plans written before work as they did.
- **`review` says what a change does to the system.** It begins with a recommendation (merge, fix first or ask first), who is
  affected, and how the change fits the design. Without a spec, Claude writes down what to review against, never from the code
  itself, has a second agent check it, and gives you questions for the author.
- `build` checks each step against what the plan says is left when it stops, speaks up when a reason in the spec turns out
  wrong, and says after every slice whether the result is safe to use yet. It also builds a plan made in the conversation.

## 0.8.0 - 2026-12-26

- **Claude always asks in the question dialog**, in every project where the plugin is on, also outside the commands and without
  `/ctlpnv:setup`. Before, this held only while a command ran. To switch it off, set "Ask in the question dialog" to off in
  `/config`. It is an instruction, so a question can still turn up in a reply.
- **No fixed number of questions any more.** The limit of 4 and 8 questions from 0.7.0 is gone, and so are the fixed numbers in
  `design` and `explain`. The commands say where a question is due; how Claude asks and how many questions it takes is up to
  Claude. A choice that loses data, money, security or privacy when it is wrong is always a question.
- New command `/ctlpnv:diagram`: draws one diagram of the system (context, container, data, flow, sequence or state) and writes
  the document around it, with its rules, failures and an example. It also works before there is code. What your notes do not
  say becomes an open question. `grill` and `plan` read these documents, and `review` tells you when a change breaks one.
- `/ctlpnv:review` also reviews code without a spec: a pull request, a branch, files or a topic, in projects that are not set
  up too. It explains the code, lists problems and says what it did not check.
- Both kinds of review check security when the code is risky, with Claude Code's own `/security-review` where it can run.

## 0.7.0 - 2026-12-24

- **Far fewer questions.** `grill`, `spec` and `plan` together ask at most 4 questions for a small change and 8 for a large one,
  and more only if data, money, security or privacy is at stake. Claude decides the rest, records it with its reasons,
  and shows the choices that matter most under "Decided for you" before the approval.
- The first question shows a short overview of the change, and every question brings its own short context inside the dialog.
  In a large change, Claude asks up to two important decisions without a recommendation and gives its own view at the end
  of the interview.
- `build` stops only for a missing decision that changes the result or is hard to undo. It names the others after the slice.
- **Reviews end.** `review` asks only about serious findings and lists the others. A later review covers only the fixes, and
  after three reviews it asks whether to rethink the approach.
- `grill` also starts for "please fix it", and looks for everything else the cause of a bug harms.
- **Fewer tokens.** `build` no longer reads the whole spec folder: the new gate command `brief` prints what one slice needs,
  with every decision. It reads only the code the slice touches, and recommends `/clear` from the second slice of a
  conversation on.
- `grill` records answers in one or two lines, and `spec` proposes to split a change of more than about 12 scenarios.
- The agent `spec-critic` runs on Sonnet instead of the model of your session. It also reports an answer that no scenario,
  requirement or assumption contains.
- Diagrams in `analyse`, `design` and `plan` follow the C4 model, in Mermaid's C4 syntax.
- **Diagrams are drawn in the terminal.** Mermaid in Claude's replies appears as a drawing, in every project where the plugin
  is on. Click it to open it in a panel, or type `/show-diagram` for the latest and `/show-diagram 2` for the one before.

## 0.6.0 - 2026-12-23

- New command `/ctlpnv:analyse`: investigates an existing architecture with you, from a design document or a codebase. It
  works out how the structure serves its functions, and backs each statement with a source or a measurement.
- **No hook blocks edits any more.** Claude can change code without an approved spec or a failing test, for example right
  after the interview. `build`, `spec` and `plan` say what is missing and ask how to go on, instead of refusing.
  What this gives up: Claude is no longer stopped from coding too early, and is no longer made to ask before it changes a
  test after `red`, a dependency file or the settings. CI still checks changes that have an approved spec, and
  `"missing_spec": "block"` makes it refuse code without one.
- `build` follows five short rules for code, after the project's own: keep working what others depend on, never leave out
  safety, reuse before writing, clear before short, stay inside the change. For changes to interfaces, stored data or
  messages, `plan` and `build` also settle how the old and the new version work side by side and whether a release can be
  taken back. `review` looks for repeated code, needless abstractions and incompatible changes.
- Explanations, briefs and summaries no longer have a fixed number of lines. They cover what the change needs.
- `plan` lists the technical choices it does not ask about, with its recommendation, and lets you decide them yourself.
- `setup` explains what `missing_spec` and `pace` do. `spec` no longer suggests a second slice in the small lane.
- `done` ticks the lines of the finished slice in `tasks.md`. Claude no longer edits them, which saves output tokens.
- Every new test must show that it can fail: the new command `break` replaces a piece of the new code for a moment, and a
  test of the scenario has to notice. `done` refuses without it. The breaks stand in `tasks.md`, and CI tries them again.
- Review and CI notice tests that a change deletes, renames or skips. A removal on purpose is listed in `spec.md` under
  `## Removed tests` with a reason.
- A spec can switch on optional checks: a checklist of edge cases, coverage of the changed lines, and reruns that find
  tests which pass by chance.
- Large projects can name a command for the tests near a change. Each slice then runs those, and review and CI run
  everything.
- Fixed: on rare occasions Python ran the unbroken code during `can-fail`, so a good test looked as if it noticed nothing.
- `check-setup` also tries the coverage command, and shows its output when it writes no usable report.
- Fixed: a file that became a folder, or a moved submodule, stopped `verify` and blocked every later command.
- Fixed: on rare occasions the gate missed a change that kept the size of a file and came right after a checkout.
- Fixed: tests listed with their class or group, such as `file::TestClass::test_name`, were not found.
- Checks that replace code for a moment are faster: the gate no longer waits for the next second. A replaced file can carry
  a time that lies slightly in the future.
- **Note for changes in progress:** a spec that is not merged yet needs breaks for its new tests as well. Settings files stay
  valid as they are.

## 0.5.0 - 2026-12-21

- Every question comes in Claude Code's question dialog (AskUserQuestion): pick an option, or choose "Other" and type
  your own answer. The recommended option comes first. Before, questions were written into the reply and answered with
  a new message.
- The quiz in `/ctlpnv:explain` and the questions in `/ctlpnv:design` are now multiple choice; your own words under
  "Other" are still welcome.
- `/ctlpnv:build` asks after each slice whether to go on, so you no longer type the command again for the next slice.
- No more emoji or icons in questions.

## 0.4.0 - 2026-12-21

- New command `/ctlpnv-update`: updates the plugin to its latest version and shows what is new.
- Specs, plans, code comments and commit messages are written in English, whatever `language` is set in Claude Code.
  Questions and explanations follow that setting.

## 0.3.0 - 2026-12-20

- The plugin has a new name: `ctlpnv`. All commands now start with `/ctlpnv:`. Specs and settings in projects stay valid.

## 0.2.0 - 2026-12-20

First public version.

- Ten skills: `setup`, `design`, `grill`, `spec`, `plan`, `approve`, `build`, `review`, `explain`, `status`
- The agent `spec-critic`, which reads a spec, a plan or a finished change with fresh eyes
- The gate: no code before an approval, no code before a failing test, and a check for CI
