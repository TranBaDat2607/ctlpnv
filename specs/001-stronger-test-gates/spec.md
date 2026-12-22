# Feature Specification: Stronger test pipeline and TDD gates

**Lane**: full

## Current behaviour

- Before approval, every scenario must have at least one test named in `tasks.md` as `file::name` `scripts/gate.py:390`.
- A test named in `tasks.md` counts as written if its name appears anywhere in its file as text `scripts/gate.py:527`.
- The edit hook denies production code until red is recorded for a slice, and asks before a test is changed after red `scripts/gate.py:848`.
- `red` runs the slice's tests on the code from the start of the slice: a `[new]` test must fail or error, a `[preserve]` test must pass; a skipped or missing test is refused `scripts/gate.py:618`.
- `green` refuses if a test file of the slice changed since red (fingerprint), and needs every slice test to pass `scripts/gate.py:641`.
- `done` runs the full suite and the linter; it fails on any failing test or on a suite that reports no tests `scripts/gate.py:535`.
- `can-fail` breaks one piece of production text chosen by the agent, for a `[preserve]` scenario or a `[new]` one that an earlier slice made true; a test must report a failure, not an error; it runs only while no slice is open `scripts/gate.py:680`.
- CI `verify` takes the settings from the target branch, re-runs new tests on the old code (must not pass) and `[preserve]` tests (must pass), then the full suite `scripts/gate.py:888`.
- How tests are written (expected value from the scenario, observable behaviour, survives refactoring) is an instruction only `skills/build/SKILL.md:54`.
- Not checked anywhere: tests removed or skipped elsewhere in the suite, assertions present in a test, coverage of the changed code, flaky tests; `can-fail` is not repeated in CI `docs/architecture/SAD.md:836`.
- Existing tests: 95 in seven files under `tests/`, those of the slice commands in `tests/test_slice.py` and of CI in `tests/test_verify.py`.
- `scripts/gate.py` is at its limit of 1,000 lines `CONTRIBUTING.md:10`.
- Gap found: `red` accepts `error` for a `[new]` test `scripts/gate.py:629`, so a test that only errors on the old code (for example because the function does not exist yet) and has no assertion passes red, green and CI.

## Clarifications

A later answer overrules an earlier one. Overruled are:

- a break only for tests that errored, and mutation as an optional check with a floor (by the answer on [new] scenarios
  and breaks)
- the list of removed tests in `tasks.md` (it is in `spec.md`)
- separate rules for specs approved before the upgrade (by the answer on a single user)
- "new checks only add, never weaken", coverage and the replay of every break at `done`, and the run of the merge base's
  whole suite in CI (by Q51 to Q55)
- the answer to Q52: tests that already failed before the change block again (by the answer of 2026-12-22)

### Session 2026-12-21

- Q: Scope: which improvements to build: (a) a [new] test must be shown to fail when the new code is broken, (b) CI fails when a test disappears or becomes skipped, (c) an edge-case checklist when scenarios are written, (d) coverage floors, flaky-test runs and mutation scores? → A: All four. The developer must be able to choose the kinds of tests and their depth per use; not every possible test is created every time, to save tokens.
- Q: May the gate grow beyond one file of 1,000 lines? → A: Yes, as a second standard-library-only file with the same limit; CONTRIBUTING.md and SAD ADR-5 are updated.
- Q: Lane? → A: Full.
- Q: What must stay exactly as it is? → A: The current rules of red, green, done, can-fail and verify; all existing tests (95; first counted as 92); repositories set up with an earlier version keep working without changing their config.json. New checks only add, never weaken.
- Q: Where are kinds and depth of tests chosen? → A: Both: config.json declares which tools the project has, all off by default; each spec picks a depth during grill, recommended by risk, decided by the developer.
- Q: When must a [new] test be shown to fail with the new code broken? → A: Only when its red was an error rather than a failure.
- Q: How does CI know a test disappeared or became skipped? → A: CI also runs the full suite on the old code and compares the JUnit reports; deliberate removals are listed in tasks.md with a reason.
- Q: Do coverage, flaky reruns and mutation results block? → A: They are reported in review and the summary; they block only where config.json sets a floor.
- Q: Depth levels (basic, standard, thorough) or something else? → A: No levels. Each kind is switched on or off one by one per spec: edge-case checklist, coverage, flaky reruns, mutation.
- Q: Are the break-the-new-code check and the missing-test check in CI always on? → A: Always on, whatever the spec chooses; config.json has a switch to turn the double CI run off for large suites.
- Q: Coverage? → A: The project names a command that writes a Cobertura XML report; only production lines changed by the spec are measured.
- Q: Mutation? → A: ctlpnv's own method: the agent names small breaks of the new code, the gate runs them and counts how many the tests notice; the breaks are shown in review.
- Q: How is the per-spec choice made and enforced? → A: Round one of grill always asks which optional kinds to switch on and the agent recommends by risk; the choice is a line in spec.md, fixed by the approval and enforced by the gate; a kind the project has not configured cannot be chosen; a spec without the line uses none.
- Q: Flaky reruns? → A: At done, the slice's tests run three more times (count in config.json); a mixed result is reported, and blocks where config.json sets a floor.
- Q: Mutation, how many breaks? → A: One break per [new] scenario.
- Q: What does CI repeat of the optional kinds? → A: Coverage and the recorded mutation breaks, not the flaky reruns.
- Q: Edge-case checklist, how strict? → A: When switched on, spec.md lists each dimension (boundary values; empty, one, many; invalid input; failure halfway; no permission; done twice or at once; old data) with the scenario that covers it or a reason why it does not apply; the gate refuses approval while a dimension is missing.
- Q: Deliberate removals? → A: tasks.md lists them under a heading of their own as `file::name` with a reason; a renamed test counts as removed plus new; a test already skipped before the change is not reported.
- Q: When the double CI run is switched off? → A: CI prints that the missing-test check did not run.

- Q: Which condition asks for a break of the new code, the same locally and in CI? → A: The [new] test errors on the code of the merge base; done checks it with one extra run of the slice's new tests on that code.
- Q: How does CI replay breaks without trusting local results? → A: The definition of each break (file, old text, new text) is written into tasks.md; CI reads only that and works out the result again; if the old text no longer occurs exactly once, CI fails and asks for the break to be recorded again.
- Q: Missing tests, compared with what? → A: CI runs the merge base's own tests on the merge base's code; every test that ran there, passed or failed, must still run on the branch.
- Q: Where are deliberate removals listed? → A: In spec.md, under the approval, so that only the developer can excuse a removal; on a branch without a spec a missing test follows the missing_spec setting (report or block).
- Q: Which optional checks need a setting? → A: Only coverage (a command); the checklist, mutation and flaky reruns are always available; when the target branch's settings have no coverage command, CI prints a note and skips coverage.
- Q: Scope of a break of the new code? → A: A command of its own that runs while the slice is open, after green; the break must change a line that this spec changed since the merge base; can-fail stays as it is.
- Q: A break the tests miss? → A: For the errored-test rule it is refused and does not count; for mutation it is recorded and counted as missed; one noticed break may serve both rules; a break that only stops the code from loading is refused in both.
- Q: Changes in progress during the upgrade? → A: approval.json records the version of the rules; specs approved before keep the old rules; the missing-test check applies to every branch.
- Q: Counting coverage? → A: Only lines the Cobertura report lists as executable count; changed means since the merge base; a changed production file missing from the report is named and counts as uncovered; a missing or unreadable report stops done.
- Q: What is the floor for flaky tests? → A: The highest number of flaky tests allowed; without it, flaky tests are only reported.

- Q: Split of the gate? → A: gate.py keeps commands, hooks and reading specs; a new scripts/proof.py holds everything that runs the project's tests or replaces code for a moment, old and new; the first slice only moves code.
- Q: Who writes a break into tasks.md? → A: The gate, when the break succeeds, so that the line is exactly what CI replays.
- Q: Test boundary for coverage? → A: The plugin's own tests use a small fake coverage command that writes a fixed Cobertura report; no new library in CI.
- Q: Identity of a test when comparing runs? → A: Its JUnit class name plus its name; a test moved to another file counts as removed and new.
- Q: Under pytest an exception in a test body is a failure, so the errored-test rule misses a test without assertion that calls a new function; should every [new] scenario need one break its tests notice, replacing the optional mutation check? → A: Yes. Every [new] scenario needs one break of the new code that its tests notice, always on, checked by done and CI. This replaces the rule for errored tests only (earlier answers on that condition no longer hold) and the optional mutation check with its floor; three optional checks remain: checklist, coverage, flaky reruns.
- Q: When the merge base's suite cannot run in CI (it reports no tests or the run breaks off), does verify fail and say so? → A: Yes, verify fails and says that the comparison was not possible; a project can switch the double run off in the settings of the target branch.
- Q: Does the coverage command run in addition to the full suite at done? → A: Yes, the full suite runs as today and the coverage command runs after it; it only has to write the Cobertura report.
- Q: Must the old text of a break lie entirely on lines this spec changed? → A: Yes, every replaced line must be one this spec added or changed; otherwise the break is refused and the line is named.
- Q: Six [new] scenarios (US1/AC10, US2/AC7, US2/AC8, US3/AC2, US4/AC4, US7/AC4) say that something does not happen, so their tests pass on the old code and CI refuses them; mark them [preserve], or make them expect a visible new message? → A: Mark them [preserve]: they protect what must stay as it is, and can-fail shows that their tests can fail.
- Q: When a scenario is met only by deleting code, there is no added or changed line to break; what counts as its break? → A: The lines directly before and after a deletion count as changed, so the break can bring the old behaviour back there.
- Q: When a [new] scenario has several tests, must each of them notice a break, or is one enough? → A: Each test of a [new] scenario must notice at least one break; one break may serve several tests, and a scenario may have several breaks.
- Q: When a later slice changes the text of a break recorded for an earlier slice, when is this noticed and how is the break recorded again? → A: done checks that every break recorded for the spec still applies and refuses otherwise; while a slice is open after green, a break can also be recorded again for a scenario of an earlier slice, and the new record replaces the old one. CI still replays all of them.
- Q: The existing tests finish slices without a break, so the new rule would refuse them; how do they stay valid: their shared demo project keeps an approval under the earlier rules, or their steps are extended by a break? → A: Their shared steps are extended by a break, so they also go through the new flow; what they check stays unchanged.
- Q: When a spec approved under earlier rules is changed and approved again, does it keep the earlier rules or move to the new ones? → A: It moves to the new rules; slices already done then need their breaks as well.
- Q: A plugin of version 0.5.0 writes no rules version into the approval, so a new spec approved with an outdated plugin escapes the new rules; what does CI do with such an approval? → A: Nothing special: the developer is the only user at present.
- Q: How is a break repaired when all slices are done, for example after merging the target branch? → A: The break command also runs when all slices are done; the code is restored at once, so no new slice is needed.
- Q: Does done replay every recorded break, or trust the record until the test file changes? → A: done replays every break recorded for the spec, as CI does, running only the test files concerned.
- Q: How does coverage treat changed production files that the report does not list, such as templates or SQL, and a change without executable lines? → A: A changed file missing from the report counts as uncovered only if the report lists a file with the same extension, by its changed lines that are not blank; other files are only named. Without any line to measure, no floor applies.
- Q: Can the list of removed tests also excuse a deliberate skip, and does one entry cover all cases of a parametrised test? → A: Yes to both: a deliberate skip is listed with a reason as well; an entry `test_x` covers all its cases, `test_x[1]` only that one. CI prints every excused test.
- Q: What counts as the break of a [new] scenario that is met only by deleting whole files? → A: The break brings the deleted file back for a moment in its version from the merge base, and the test must fail.
- Q: With a single user, are separate rules for specs approved before the upgrade still needed? → A: No. There is one set of rules: after the upgrade every spec that is not merged yet follows the new ones, and the approval records no version of the rules.
- Q: Q51, large projects: does done have to run the full suite for every slice? → A: No. A project can name a command for the tests near the change; done then runs the slice's tests and that command, and the full suite runs in verify, at review and in CI. Without that command done runs the full suite as before. Accepted trade-off: a failure in a distant part of the project shows only at review.
- Q: Q52, does a test that already failed before the change block? → A: No. A failing test outside the slices is run again on the merge base, in its version from there; if it fails there too, it is reported and does not block.
- Q: Q53, which breaks does done replay? → A: Those of the open slice, and those whose code file or test file changed since they were last noticed; verify replays all.
- Q: Q54, how does verify find missing tests without running the whole old suite? → A: It runs only the test files this branch changed or deleted, in their version from the merge base; a test skipped through a shared settings file can go unnoticed.
- Q: Q55, where is coverage measured? → A: Only in verify, at review and in CI, not at done.
- Q: Q56, a break that makes the new code raise an exception is noticed even by a test without assertion; is that accepted? → A: Yes, as a documented limit: the build instructions ask for a break that makes the result wrong instead of crashing, and review lists every break for the developer.
- Q: Q57, how does verify treat changed files under the test patterns that hold no tests themselves, such as shared helpers? → A: A changed file whose version from the merge base holds no tests is only named. Shared files are put back to that version too while the old tests run. verify still fails when the run breaks off.
- Q: Q58, may setup finish in a project whose suite already has failing tests? → A: No, setup keeps asking for a suite without failing tests, as today; failing tests are repaired or excluded first.
- Q: Q59, what does done do when the command for nearby tests selects no test, and what if the changed function never had one? → A: A changed function should have a test: when grill finds that existing behaviour about to change has none, it proposes a [preserve] scenario for it, so that the test is written before the change. If the command then reports no tests, done goes on with a note; without a readable report it refuses.
- Q: Q60, how does verify compare changed test files that the full test command does not run, such as slow or end-to-end tests? → A: The changed test files run with the slice command on both sides, the merge base and the branch, so tests outside the full run are compared as well.
- Q: Q61, what does the command for nearby tests learn about the change? → A: The files changed since the merge base, production and tests, through an optional placeholder `{changed}`; a tool that finds the change itself can leave it out.

### Session 2026-12-22

- Q: Build the remaining slices, and which of them? → A: All except the one for tests that already failed before the change; this project is not that large. Such a failing test keeps blocking `done` and `verify`, as today.

### User Story 1 - Every new test must show it can fail (Priority: P1)

A developer wants every new test to prove that it checks something. Today a test that only calls a function that does not exist yet fails or errors on the old code, and so passes the gate without a single assertion.

A break is one piece of the new code replaced by other text for a moment, to see whether the tests notice.

**Acceptance Scenarios**:

1. [new] **Given** a slice after green with a `[new]` test for which no break is recorded, **When** `done` is run, **Then** `done` is refused and the message names that test and asks for a break (FR-001)
2. [new] **Given** a `[new]` scenario with two tests and a recorded break that only the first one noticed, **When** `done` is run, **Then** `done` is refused and names only the second test (FR-001)
3. [new] **Given** a slice after green, **When** a break of a line this spec changed is named and the scenario's test fails under it, **Then** the break's scenario, file, old text and new text are written into `tasks.md`, every file is restored to its exact content, and `done` is no longer refused for that test (FR-001, FR-002, FR-003)
4. [new] **Given** a `[new]` test without an assertion that calls a function this spec added, **When** a break changes what that function returns, **Then** the break is refused because no test noticed it, nothing is written and the code is restored (FR-002)
5. [new] **Given** a slice after green, **When** the named break only makes the code fail to load, **Then** the break is refused, nothing is written and the code is restored (FR-002)
6. [new] **Given** a slice after green, **When** the old text of a break covers one line this spec changed and one it did not, **Then** the break is refused and names the line that was not changed (FR-003)
7. [new] **Given** a spec that only deleted a check from a function, **When** a break puts the check back by replacing the line directly after the deletion, and the test fails under it, **Then** the break is accepted (FR-003)
8. [new] **Given** an open slice without green after its last red, or no open slice while some slices are not done, **When** a break is named, **Then** it is refused, because it belongs after green (FR-003)
9. [new] **Given** a break recorded in slice 1 whose old text slice 2 changed, **When** `done` is run for slice 2, **Then** it is refused, names the scenario of slice 1 and asks for its break to be recorded again (FR-004)
10. [new] **Given** that refusal, **When** a noticed break is named for the scenario of slice 1 while slice 2 is open after green, **Then** it replaces the outdated break in `tasks.md` and `done` is no longer refused for it (FR-004)
11. [new] **Given** a branch with a `[new]` test for which `tasks.md` holds no break, **When** CI runs `verify`, **Then** it fails and names the test (FR-005)
12. [new] **Given** a branch whose `tasks.md` holds a break that no test of its scenario notices, **When** CI runs `verify`, **Then** it applies the break, fails and names the scenario, whatever the local records say (FR-005)
13. [new] **Given** a branch whose `tasks.md` holds a break of a line this spec did not change, **When** CI runs `verify`, **Then** it fails and names the line (FR-005)
14. [new] **Given** a written break whose old text no longer occurs exactly once on the branch, **When** CI runs `verify`, **Then** it fails and asks for the break to be recorded again (FR-005)
15. [new] **Given** a spec with all slices done and a break that no longer applies after the target branch was merged, **When** a noticed break is named for its scenario, **Then** it is accepted without a new slice and replaces the outdated one (FR-003, FR-004)
16. [new] **Given** a recorded break and a test that was weakened afterwards so that it passes under the break, **When** `done` is run, **Then** it is refused and names the scenario (FR-004)
17. [new] **Given** a spec that only deletes a production file, **When** a break brings that file back and the scenario's test fails under it, **Then** the break is accepted, written into `tasks.md`, and the file is gone again (FR-003)
18. [new] **Given** a break of slice 1 whose code file and test file did not change since it was noticed, and one break of slice 2, **When** `done` is run for slice 2, **Then** it says that 1 break was replayed and 1 is unchanged and waits for review (FR-004)
19. [new] **Given** the build and review instructions, **When** they describe breaks, **Then** build asks for a wrong result instead of a crash, and review lists every break with what it changed (FR-031)
20. [preserve] **Given** a `[new]` test that cannot be loaded before the code exists, **When** red is run, **Then** red is recorded and says the test could not run yet (FR-006)

### User Story 2 - CI notices tests that disappear or are switched off (Priority: P1)

A reviewer wants to know when a change deletes or skips a test anywhere in the suite, not only in the slice. To stay fast in a large project, `verify` compares only the test files that the branch changed or deleted.

**Acceptance Scenarios**:

1. [new] **Given** a test that runs on the merge base, **When** the branch deletes it and `spec.md` does not list it as removed, **Then** `verify` fails and names it by class and name, as the test report shows them (FR-007)
2. [new] **Given** a test that runs on the merge base, **When** the branch marks it as skipped, **Then** `verify` fails and names it (FR-007)
3. [new] **Given** a test that already fails on the merge base, **When** the branch deletes it without listing it, **Then** `verify` fails and names it (FR-007)
4. [new] **Given** a test that runs on the merge base, **When** the branch renames it and does not list the old name as removed, **Then** `verify` fails and names the old name (FR-007, FR-008)
5. [new] **Given** a deleted test listed in `spec.md` under removed tests with the reason "replaced by test_total_rounding", **When** `verify` runs, **Then** it passes and prints the test with that reason (FR-008)
6. [new] **Given** a removed-test entry without a reason, **When** the developer approves the spec, **Then** the approval is refused and names the entry (FR-008)
7. [preserve] **Given** a test that is already skipped on the merge base and stays skipped, **When** `verify` runs, **Then** it does not report that test (FR-009)
8. [preserve] **Given** a test added to the target branch after the branch was made, **When** `verify` runs, **Then** it does not report that test as missing (FR-009)
9. [new] **Given** a branch without a spec that deletes a test and the setting `missing_spec` is `report`, **When** `verify` runs, **Then** it passes with a warning that names the test; with `block` it fails (FR-010)
10. [new] **Given** the target branch's settings switch the double run off, **When** `verify` runs, **Then** it does not compare with the merge base and prints that the missing-test check did not run (FR-011)
11. [new] **Given** a test the branch marks as skipped and that `spec.md` lists with the reason "service is down until March", **When** `verify` runs, **Then** it passes and prints the test with that reason (FR-008)
12. [new] **Given** a deleted parametrised test with the cases `test_x[1]` and `test_x[2]`, **When** `spec.md` lists `test_x`, **Then** `verify` passes; when it lists only `test_x[1]`, `verify` fails and names `test_x[2]` (FR-008)
13. [new] **Given** changed test files whose run on the merge base breaks off without a readable report, **When** `verify` runs, **Then** it fails and says that the tests could not be compared with the merge base (FR-012)
14. [new] **Given** a branch that changed one test file out of three, **When** `verify` runs, **Then** it runs only that file on the merge base for the comparison (FR-007)
15. [new] **Given** a branch that changed a shared test helper without tests of its own, **When** `verify` runs, **Then** it names the file as holding no tests and does not fail for it (FR-012)

### User Story 3 - Each spec chooses its optional checks (Priority: P2)

A developer wants to spend tokens and time on deeper testing only where the risk asks for it.

**Acceptance Scenarios**:

1. [new] **Given** a spec that switches on coverage and a project whose settings name no coverage command, **When** the developer approves, **Then** the approval is refused and names coverage as not configured (FR-013)
2. [preserve] **Given** a spec that switches on the checklist and flaky reruns, a complete checklist, and settings without any new setting, **When** the developer approves, **Then** these choices do not stand in the way (FR-013)
3. [new] **Given** a spec that names an optional check that does not exist, such as "speed", **When** the developer approves, **Then** the approval is refused and lists the three known checks (FR-013)
4. [preserve] **Given** an approved spec, **When** its line of optional checks is changed, **Then** the code is closed again until a new approval, as for any change of `spec.md` (FR-014)
5. [new] **Given** a spec with coverage on and a target branch whose settings name no coverage command, **When** CI runs `verify`, **Then** it prints a note that coverage was skipped and does not fail for it (FR-015)
6. [preserve] **Given** a spec without a line of optional checks and settings without a command for nearby tests, **When** a slice is finished with `done`, **Then** `done` runs the full suite and the linter as before and no optional check runs (FR-016)
7. [new] **Given** the grill instructions, **When** round one is asked, **Then** they ask which of the three optional checks to switch on, with a recommendation by risk (FR-017)

### User Story 4 - Edge-case checklist (Priority: P2)

A developer wants the scenarios to cover the cases people usually forget, without writing tests for cases that do not apply.

**Acceptance Scenarios**:

1. [new] **Given** a spec with the checklist switched on that lists six of the seven dimensions, **When** the developer approves, **Then** the approval is refused and names the missing dimension (FR-018)
2. [new] **Given** a dimension that names scenario US1/AC9, which does not exist, **When** the developer approves, **Then** the approval is refused and names that reference (FR-018)
3. [new] **Given** a dimension marked as not applying with no reason, **When** the developer approves, **Then** the approval is refused (FR-018)
4. [preserve] **Given** all seven dimensions, each with an existing scenario or a reason, **When** the developer approves, **Then** the checklist does not stand in the way (FR-018)

### User Story 5 - Coverage of the changed lines (Priority: P3)

A reviewer wants to know whether the tests run through the code that the change added or modified.

**Acceptance Scenarios**:

1. [new] **Given** coverage on without a floor and a report in which 6 of the 10 executable lines changed since the merge base ran, **When** `verify` runs, **Then** the coverage command runs after the full suite, and `verify` passes and reports "6 of 10 changed lines covered (60%)" with the 4 uncovered lines (FR-019, FR-020)
2. [new] **Given** the same report and a floor of 80%, **When** `verify` runs, **Then** it fails with 60% against the floor of 80% (FR-020)
3. [new] **Given** changed blank lines and comments that the report does not list, **When** `verify` runs, **Then** they do not count (FR-019)
4. [new] **Given** a production file the spec did not change that no test runs, **When** `verify` runs, **Then** its lines do not count (FR-019)
5. [new] **Given** a changed `.py` file with 4 changed lines that are not blank, missing from a report that lists other `.py` files, **When** `verify` runs, **Then** it is named and its 4 lines count as uncovered (FR-019)
6. [new] **Given** a coverage command that writes no readable report, **When** `verify` runs, **Then** it fails and says the report is missing; it is never counted as 0% or 100% (FR-021)
7. [new] **Given** a changed `.sql` file and a report that lists only `.py` files, **When** `verify` runs, **Then** the file is named as not measured and does not change the percentage (FR-019)
8. [new] **Given** a floor of 80% and a change without any measurable line, **When** `verify` runs, **Then** it passes and says that there was nothing to measure (FR-020)
9. [new] **Given** coverage on and a floor that the branch lowers in its own settings, **When** `verify` runs, **Then** the floor of the target branch applies (FR-022)
10. [new] **Given** coverage on, **When** `done` is run, **Then** the coverage command does not run and `done` says that coverage is measured at review (FR-022)

### User Story 6 - Flaky reruns (Priority: P3)

A developer wants to find tests that pass or fail by chance before they reach the team.

**Acceptance Scenarios**:

1. [new] **Given** flaky reruns on and a test that fails on its second run only, **When** `done` is run, **Then** the slice's tests run three more times and the test is reported as passed 3 of 4 times (FR-023)
2. [new] **Given** the settings ask for 5 reruns, **When** `done` is run, **Then** the slice's tests run 5 more times (FR-023)
3. [new] **Given** the settings allow at most 0 flaky tests, **When** one flaky test is found, **Then** `done` is refused; with at most 1 it passes and reports the test (FR-024)
4. [preserve] **Given** flaky reruns on, **When** CI runs `verify`, **Then** no reruns take place (FR-025)

### User Story 7 - Existing rules stay as they are (Priority: P1)

Repositories set up with an earlier version keep working. The existing checks are loosened only where User Story 9 says so.

**Acceptance Scenarios**:

1. [preserve] **Given** a `[new]` test that already passes before the code exists, **When** red is run, **Then** red is refused (FR-026)
2. [preserve] **Given** a test changed after red, **When** green is run, **Then** green is refused (FR-026)
3. [preserve] **Given** a branch whose new test passes on the old code, **When** CI runs `verify`, **Then** it fails (FR-026)
4. [preserve] **Given** settings written by version 0.4.0, without any new setting, and a finished change with its breaks recorded that removes no test, **When** it is verified, **Then** it passes (FR-027)

### User Story 8 - Setup asks for the new settings (Priority: P3)

A developer setting up a repository learns which optional checks the project can offer.

**Acceptance Scenarios**:

1. [new] **Given** the setup instructions, **When** a repository is set up, **Then** they ask for the command for nearby tests, the coverage command, the number of reruns, the floors and the double-run switch, each with a recommended answer (FR-028)

### User Story 9 - Usable in a large project (Priority: P1)

A developer in a large project cannot wait for the full suite after every slice.

**Acceptance Scenarios**:

1. [new] **Given** settings that name a command for nearby tests, **When** `done` is run, **Then** the slice's tests, that command and the linter run, the full suite does not, and `done` says that the full suite runs at review (FR-029)
2. [preserve] **Given** these settings and a nearby test that the change broke, **When** `done` is run, **Then** it is refused and names the test (FR-029)
3. [preserve] **Given** these settings and a distant test that the change broke, **When** `verify` runs, **Then** the full suite runs, and `verify` fails and names the test (FR-029)
8. [new] **Given** a command for nearby tests that writes a report with 0 tests, **When** `done` is run, **Then** it passes and says that there are no nearby tests (FR-029)
9. [new] **Given** a command for nearby tests that writes no readable report, **When** `done` is run, **Then** it is refused and says that the report is missing (FR-029)
10. [new] **Given** the grill instructions, **When** existing behaviour that will change has no test, **Then** they ask for a `[preserve]` scenario that covers it (FR-032)

## Requirements

- **FR-001**: Every test of a `[new]` scenario must be shown to fail under at least one break of the new code before its slice is done; one break may serve several tests, and a scenario may have several breaks. A proof with `can-fail` before red does not replace it, because CI cannot repeat that one.
- **FR-002**: A break counts for the tests that fail under it, not for those that error; a break no test of the scenario notices is refused; the code is restored to its exact content in every case.
- **FR-003**: A break is named with a command of its own, while a slice is open after green or when all slices are done; every line it replaces was added or changed by this spec since the merge base, or stands directly before or after a deletion; it may touch production and dependency files, never test files; a file this spec deleted is broken by bringing it back; its definition is written into `tasks.md`.
- **FR-004**: `done` replays the breaks of the open slice and those whose code file or test file changed since they were last noticed, and refuses when one no longer applies or no test of its scenario notices it any more; a break can be recorded again for a scenario of an earlier slice and then replaces those breaks of that scenario that no longer apply or are no longer noticed.
- **FR-005**: CI replays the breaks written in `tasks.md` without reading local results, and fails when a test of a `[new]` scenario notices none of them, or when a break no longer applies, is noticed by no test of its scenario, or replaces a line that FR-003 does not allow.
- **FR-006**: Red keeps accepting a `[new]` test that cannot be loaded yet, and says so.
- **FR-007**: `verify` fails when a test in a test file that the branch changed or deleted ran on the merge base, passed or failed, and is missing or skipped on the branch; these files run with the same command on both sides.
- **FR-008**: A deliberately removed or skipped test is listed in `spec.md` as `file::name` with a reason, and CI prints it; a name without a case covers all cases of a parametrised test; a renamed test counts as removed and new.
- **FR-009**: Tests skipped on the merge base and tests added to the target branch later are not reported.
- **FR-010**: On a branch without a spec, a missing test follows the `missing_spec` setting.
- **FR-011**: The comparison with the merge base can be switched off in the settings; CI then says that the missing-test check did not run.
- **FR-012**: When the run of the test files to compare breaks off on the merge base, `verify` fails and says that the comparison was not possible. A changed file that holds no tests there is only named; shared files are put back to their version from the merge base for this run.
- **FR-013**: A spec can switch on only the three known optional checks: checklist, coverage and flaky reruns; coverage needs a coverage command in the settings.
- **FR-014**: The choice of optional checks is part of the approved spec.
- **FR-015**: When the target branch has no coverage command, CI skips coverage with a note.
- **FR-016**: A spec without optional checks is handled as today.
- **FR-017**: Grill asks in round one which optional checks to switch on, with a recommendation.
- **FR-018**: With the checklist on, the spec covers seven dimensions, each with an existing scenario or a reason: boundary values; empty, one and many; invalid input; failure halfway; no permission; done twice or at the same time; old data.
- **FR-019**: Coverage counts the executable lines, as listed in a Cobertura XML report, of production files changed since the merge base; a changed file missing from the report counts as uncovered by its changed lines that are not blank, if the report lists a file with the same extension, and is only named otherwise. The coverage command runs in addition to the full suite.
- **FR-020**: Coverage is reported; it blocks only below a floor set in the settings, and not when there is no line to measure.
- **FR-021**: A missing or unreadable coverage report fails `verify` when coverage is on.
- **FR-022**: Coverage is measured in `verify`, at review and in CI, with the command and floor of the target branch, and not at `done`.
- **FR-023**: With flaky reruns on, `done` runs the slice's tests again, three times unless the settings say otherwise; the result is kept in the spec's evidence, and review shows it in the summary.
- **FR-024**: Flaky tests block only above the highest number the settings allow.
- **FR-025**: CI does not repeat flaky reruns.
- **FR-026**: The existing rules of red, green, done, can-fail and verify stay as they are, apart from the refusals added by FR-001 to FR-012 and the loosening in FR-029.
- **FR-027**: Settings written by an earlier version keep working unchanged.
- **FR-028**: Setup asks for the new settings.
- **FR-029**: A project can name a command for nearby tests, which can receive the files changed since the merge base; `done` then runs it with the slice's tests instead of the full suite. A report without tests is noted; a missing report refuses. Without the command, `done` runs the full suite. `verify` always runs the full suite.
- **FR-031**: The build instructions ask for breaks that make the result wrong instead of crashing the code, and review lists every break for the developer.
- **FR-032**: Grill proposes a `[preserve]` scenario for existing behaviour that will change and has no test yet.

## Assumptions

- Closing concrete holes in ctlpnv comes first; matching the size of sdlc-harness is not a goal. Ideas only from sdlc-harness (AGPL-3.0), no code or text (confirmed by the developer).
- Repositories set up with an earlier version keep working without changing their config.json (confirmed by the developer).
- This spec itself uses no optional check: the plugin version that gates it does not have them yet (confirmed by the developer; the reason changed after Q24).
- `/ctlpnv:setup` asks for the new settings (coverage command, command for nearby tests, rerun count, floors, the switch for the comparison with the merge base); README, CONTRIBUTING.md and the SAD describe the new checks (confirmed by the developer).
- Out of scope: other users with an outdated plugin, and specs approved before the upgrade; the developer is the only user at present (confirmed by the developer).
- Known limit: tests are told apart by the class name and name in the report. Where a tool gives tests of different files the same class name, a deleted test with a twin of the same name goes unnoticed.
- Known limit: a break that makes the new code crash is noticed even by a test without assertion; the developer sees it in the list of breaks (confirmed by the developer).
- Out of scope: setting up a project whose suite already has failing tests; setup keeps refusing it (confirmed by the developer).
- Out of scope: letting tests pass that already failed before the change; they are repaired or excluded first (confirmed by the developer).
