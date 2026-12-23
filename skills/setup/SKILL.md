---
name: setup
description: Prepares a repository for ctlpnv by detecting its test command, file types and existing standards, agreeing a few principles, and checking that the settings work. Run once per repository.
disable-model-invocation: true
allowed-tools:
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py check-setup)'
---

# Set up this repository

Result: `specs/config.json`, `specs/.gitignore` and `.specify/memory/constitution.md`, agreed with the developer and
checked by a real test run. If `specs/config.json` already exists, change only what the developer asks for.

**Files in English, conversation in the developer's language.** A language setting applies only to what you say to the
developer. Every file you write is in English, code comments and commit messages too; translate the developer's answers
when you record them. Exceptions: texts the product shows, and a project rule that asks for another language.

**Ask with the AskUserQuestion tool**, never as a question in your reply. One call holds at most four questions with two
to four options each. Put your recommendation first and end its label with "(Recommended)"; its description says why.
The developer can always choose "Other" and answer in their own words. While the dialog is open, your text above it may
be hidden, so each question stands on its own. The question comes first, then two or three short sentences of context:
what happens today, and what depends on the answer. Each option says what it means as behaviour. If the tool is not
available, ask the same questions as plain text, and wait.

## 1. Find out

Look these up; ask the developer only what the repository cannot tell.

- **Tests:** the command the project itself uses (CI files, scripts, README), and how that tool writes a **JUnit XML**
  report. Where are test files, and how are they named?
- **Linter**, if there is one, and the **target branch** for pull requests.
- **Standards that exist already:** `CLAUDE.md`, `.claude/rules/`, `REVIEW.md`, contribution guides, design documents.
  List them by name. Copy nothing from them: two copies drift apart.

If the test tool cannot write JUnit XML, say so and stop. The gates need it. If it needs an add-on for that, name the
add-on and let the developer decide; adding a library is their choice.

## 2. Write `specs/config.json`

```json
{
  "tests": {
    "slice": ["<program>", "<argument>", "{report}", "{files}"],
    "all": ["<program>", "<argument>", "{report}"]
  },
  "lint": ["<program>", "<argument>"],
  "files": {
    "tests": ["tests/**"],
    "exempt": ["docs/**", "*.md"],
    "dependencies": ["<files that list libraries>"]
  },
  "target": "main",
  "missing_spec": "report",
  "pace": "slice"
}
```

- Commands are lists and run without a shell, from the top folder of the repository.
- Choose commands that really run the tests every time instead of repeating a stored result, or the gate judges code that
  never ran. Some tools need an option for that, such as `--rerun-tasks` for Gradle.
- `slice` runs only the given test files: `{files}` are their paths, `{dirs}` their folders, `{stems}` their names
  without ending, joined by commas. `all` runs everything.
- `{report}` is the path of the XML report. If the tool always writes to a fixed place, leave `{report}` out and add
  `"report": "<pattern of the XML files>"` inside `tests`.
- Patterns: `*` stays in one folder, `**` crosses folders, a pattern without `/` matches in every folder.
- A file that matches no pattern counts as production code. `exempt` is for documentation and generated files only,
  never for a file that could contain logic, even if it is empty today.
- `missing_spec` says what CI does when production code changes without an approved spec: `report` warns, `block` fails.
- `pace` says when `/ctlpnv:build` pauses for the developer: `slice` after every slice, `spec` only at the end.
- Leave `lint` out if there is no linter.

Write `specs/.gitignore` with the three lines `*/understanding.md`, `review.diff` and `.gate/`.

## 3. Offer the optional settings

Look first at what the project can offer: how long the full suite takes, whether its tools can pick the tests near a
change, whether a coverage tool is installed. Then ask with AskUserQuestion, one question per setting, each with a
recommended answer and what it means in daily work. Leave out of the file what is not wanted; everything works without.

- **Command for nearby tests**, `tests.near`, written like `all`: each slice then runs only these tests, and the full suite
  runs at review and in CI. `{changed}` stands for the files changed so far; leave it out if the tool finds them itself.
  Recommend it only if the full suite takes longer than a few minutes. The price: a failure far away shows later.
- **Coverage command**, `coverage`, as `{"command": ["<program>", "{report}"], "floor": 80}`: it writes a Cobertura XML
  report. If the tool always writes to a fixed place, add `"report": "<pattern>"` instead of `{report}`. Recommend it if
  the tool is there already.
- **Floor for coverage**, `floor`, in percent of the changed lines: below it, review and CI fail. Recommend none at first,
  so that coverage is only reported.
- **Reruns**, `flaky`, as `{"reruns": 3, "max": 0}`: `reruns` is how often a slice repeats its tests when a spec asks for
  it. Recommend 3, which is also the default.
- **Floor for flaky tests**, `max`: more flaky tests than this stop a slice. Recommend none at first.
- **Comparison with the old tests**, `verify`, as `{"compare": false}`: review and CI run the changed test files on the old
  code too, to find tests that disappeared. Recommend leaving `compare` on; switch it off only if the tests cannot run there.

## 4. Check that it works

Run `"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" check-setup`, in exactly this form and with nothing before or after it: only this form
is already permitted. It also tries the coverage command, if there is one. Correct the settings and repeat until it passes. If existing
tests fail, do not exclude them on your own: show which ones, and let the developer choose between repairing and
excluding them.

Done when the command passes **and** its list of production files contains no test, generated file or document.

## 5. Agree the principles

Propose the principles that always hold here, from what you found, seven at most, in this form:

```markdown
# <project> Constitution

## Core Principles

### I. Test first

Production code is written only after a test for the behaviour has failed.

**Why:** A test that never failed does not show that it can notice a mistake.

### II. <principle>

<One or two sentences that can be checked.>

**Why:** <reason and who confirmed it, or "not known" with the question to ask>
```

Test first is fixed. Every principle needs a reason. If neither the repository nor the developer knows the reason,
write "not known" and draft the question for a senior colleague. Never supply a plausible reason yourself.

## 6. Confirm, then finish

First show, in your reply, the settings as a short table in plain words (what counts as test, as library list, as
exempt) and the principles. Then put what is still open into one AskUserQuestion call, one question each. The dialog
may hide your reply, so each question repeats in a sentence what it is about:

1. whether the settings are right
2. whether the principles are right
3. "Are there rules this project must follow, from a customer, an authority or your company?" If they do not know,
   note it under the principles as an open question for the tech lead. Suggest no standard yourself.
4. whether to add the line `@.specify/memory/constitution.md` to `CLAUDE.md`, so that Claude knows the principles in
   every session. The file belongs to the team, so add it only after a yes.

Write the agreed files. Then tell the developer that the settings must be committed to the target branch before CI can
use them, mention a code intelligence plugin for their language as an optional help, and name the next step:
`/ctlpnv:grill` with what they want to change.
