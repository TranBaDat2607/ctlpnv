# Implementation Plan: Stronger test pipeline and TDD gates

## Summary

The gate is split in two: `gate.py` keeps the commands, the hooks and the reading of spec folders; a new `proof.py`
holds everything that runs the project's tests or replaces code for a moment. A new `break` command, used after green,
replaces one piece of text on lines this spec changed, needs a test of the scenario to fail, restores the code and writes
the break into `tasks.md`, where `verify` reads it and works the result out again. `done` asks for a noticed break per
new test, replays only the breaks its slice could have affected, and can run a command for nearby tests instead of the full
suite. `verify` runs the full suite, replays every break,
compares the changed test files with the merge base and measures coverage. Every new rule stays a script decision with a
test, and CI trusts no local result.

## Before and after

```mermaid
flowchart LR
    S[spec.md: checks, edge cases, removed tests] --> G[gate.py: commands, hooks, specs]
    T[tasks.md: slices, breaks] --> G
    C[config.json: optional settings] --> G
    G --> P[proof.py: run tests, replace code, breaks, comparison, coverage, reruns]
    P -->|writes breaks| T
    CI[verify, at review and in CI] --> G
```

## Decisions

| Decision | Why | Alternatives considered |
|---|---|---|
| Split by "runs tests or replaces code": `proof.py` gets that part (`scripts/gate.py:217`, `scripts/gate.py:483`) and all new checks; slice 1 only moves code | `gate.py` is at its limit of 1,000 lines (`CONTRIBUTING.md:10`); both the local commands and `verify` use the moved part | Split into local and CI: both need the runner |
| `gate.py` puts its own folder first on `sys.path` before it loads `proof.py`; `hook.sh` keeps `python3 -I` (`scripts/hook.sh:4`) | Under `-I` a sibling module is not found otherwise | Load by file path with importlib: more code for the same result |
| `proof.py` is the lower layer: it also takes `GateError`, `Repo` and the file helpers (`scripts/gate.py:31`), and never imports `gate.py`; `gate.py` imports these names, so they stay reachable there (`tests/test_slice.py:204`) | `gate.py` runs as `__main__`; importing it back would load a second `GateError` that the handler does not catch (`scripts/gate.py:994`) | A third file for shared parts: one more file for about 130 lines |
| A new command `break <scenario> --file --old --new --what`; for a file this spec deleted, `--restore` stands in place of `--old` and `--new` | `can-fail` keeps its rules (`scripts/gate.py:680`); a deleted file has no text to replace | Opening `can-fail` during a slice: changes a rule that must stay |
| The lines a break may replace come from `git diff -U0` between the merge base and a snapshot of the working copy (`scripts/gate.py:77`), so that new files not yet known to Git count, plus the lines directly before and after a deletion | Works for every language; the merge base is already how the gate finds old code (`scripts/gate.py:791`) | Lines of the open slice only: a slice-2 test of a slice-1 function would find no valid break |
| Each noticed break is appended to `tasks.md` under `## Breaks`, one JSON object per line: scenario, file, old, new or restore, what | JSON keeps any text exactly, also backticks and line breaks; the search for open questions and citations (`scripts/gate.py:374`) leaves this section out, because a break may quote such text | Markdown with backticks: breaks on code that contains backticks |
| The evidence keeps, per break, which tests noticed it and the fingerprints of its code file and test files; `done` replays a break when it belongs to the open slice or a fingerprint changed | Same proof rule as `can-fail` (`scripts/gate.py:362`); no cost for untouched slices | Replay all at `done`: 45 runs for five slices of three scenarios |
| A slice marked `[refactor]` needs no new break: its scenarios have theirs from the slice that brought them | FR-001 asks for a break per test, not per slice | A break per slice: shows the same thing again |
| Missing tests: put every changed file except `specs/` back, run the changed and deleted test files with the slice command, restore, run those that still exist with the same command on the branch, and compare; when the joint run ends without a report, reports no test, or holds an entry that names a file instead of a test, each file is run alone; a file that cannot be loaded there is named and fails the comparison | In-place replacement is how the gate already runs old code (`scripts/gate.py:572`); running alone tells helpers and data files from a broken file | A separate Git worktree: lacks the project's installed packages |
| `spec.md` gets three optional parts: `**Checks**: checklist, coverage, flaky` under the lane; `## Removed tests` with `` - `file::name` - reason ``; `## Edge cases` with `- <dimension>: US1/AC3` or `- <dimension>: does not apply - <reason>` | Same list style as `tasks.md`; fingerprinted by the approval as part of `spec.md` (`scripts/gate.py:322`) | A table: harder to edit and to read line by line |
| A removed-test entry matches by name and by file or class; it never falls back to the name alone as `scripts/gate.py:459` does. Where the report shows neither, it matches only if exactly one missing test has that name | Only the developer may excuse a removal, so an entry must not cover a twin in another file; a name without a case covers all cases | Entries in the report's class-name form: differs per tool and is hard to write by hand |
| New settings, all optional: `tests.near` with the placeholder `{changed}` for the files changed since the merge base (without deleted ones), `coverage: {command, floor}`, `flaky: {reruns, max}`, `verify: {compare}` | Settings of earlier versions stay valid; only `tests` and `files` are required (`scripts/gate.py:44`) | Required keys written by setup: breaks existing repositories |
| The coverage report is found like a test report: a `{report}` placeholder, or `coverage.report` for a fixed place, where only a file written by this run counts (`scripts/gate.py:499`) | An old report must never count as current | Only a fixed path: cannot tell old from new |
| Coverage reads Cobertura XML with the standard library; file names are resolved against each `<source>` | One format that many tools write; tried out below | Several formats: past the agreed scope |
| The shared steps in `tests/conftest.py` record a break only when the gate under test has the command | `[preserve]` tests must also pass on the old gate, where `verify` runs them with today's test files | Recording always: these tests would error on the old gate |
| Existing tests that call `done` or `verify` themselves are extended by a break: in S2 `tests/test_slice.py:64`, `tests/test_slice.py:130`, `tests/test_slice.py:138`, `tests/test_slice.py:267` and `tests/test_verify.py:134`; in S4 `tests/test_verify.py:91`, which never runs red, gets its break written into `tasks.md` directly. `done` reports missing breaks after the suite and the linter, so earlier refusals keep their messages | Chosen by the developer (Q42); what the tests check stays unchanged | Marking them as approved under earlier rules: there is one set of rules (Q50) |
| Tests that search instruction texts stand in files of their own per slice | A changed test file asks for red again | One file for all skills: later slices would reopen earlier proofs |
| No parallel test runner is added; CI and the developer may start the test files in groups side by side | The suite takes 190 seconds today and grows by about 70 tests | pytest-xdist: a new dependency |
| The version number stays; the changes go under "Unreleased" in `CHANGELOG.md` | The developer wants a pull request without a release | A version bump: is a release |

## Test boundaries

| Boundary | What its tests notice | What they miss |
|---|---|---|
| `gate.py` run as a command in a demo Git repository, as in `tests/conftest.py:1` | Wrong decisions, messages, written files, restored code, records | Behaviour of the hooks inside a real Claude Code session |
| Fake commands for coverage and nearby tests that write fixed reports and leave a mark when they run | Counting, floors, missing reports, which command ran | Changes to the output of real tools |
| The text of the skills, read by the test suite as in `tests/test_skills.py:10` | That grill, build, review and setup hold the agreed instructions | Whether the model follows the text |

## Checked assumptions

| Assumption | What was run | Result |
|---|---|---|
| Under `python3 -I` a second file next to `gate.py` can be loaded | A throwaway script importing a sibling module under `-I`, with and without its own folder on `sys.path` | Holds only with the folder put first |
| A Cobertura report lists only executable lines and names files relative to `<source>` | coverage.py 7.18.0 on a file with comments and blank lines | Holds |
| The gate of version 0.5.0 ignores a `## Breaks` section in `tasks.md` | `status` and `verify` of 0.5.0 on a finished demo change with such a section, whose text also looked like a task line | Holds: `verify` prints PASSED |
| A test helper can be told from a broken test file | pytest on `conftest.py` alone, and on a good file together with one that cannot be imported | Holds: the helper gives a readable report with 0 tests; the broken import stops the whole run, so files must then be run alone |

## Principles

No constitution exists in this repository yet. Checked against `CONTRIBUTING.md:10`: standard library only (holds),
general, with formats instead of languages (holds), rules in the gate with a test (holds), at most 1,000 lines per file
(holds with two files; `CONTRIBUTING.md` and SAD ADR-5 are updated in the last slice).
