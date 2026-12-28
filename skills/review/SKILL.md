---
name: review
description: Reviews a finished ctlpnv change against its approved spec, with who is affected, design, checks, bugs, security and whether to merge. Also reviews a pull request, branch, files or topic that has no spec. Use when all slices of a spec are built, or when the developer asks ctlpnv for a review.
argument-hint: "[007 | pr 123 | path | what to review]"
allowed-tools:
  - 'Bash("${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py verify *)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py check-setup)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py cites *)'
  - 'Bash(git status *)'
  - 'Bash(git diff *)'
  - 'Bash(git log *)'
  - 'Bash(git show *)'
  - 'Bash(gh pr view *)'
  - 'Bash(gh pr diff *)'
  - 'Bash(gh pr checks *)'
  - 'Bash(gh issue view *)'
  - 'Read(/${CLAUDE_PLUGIN_ROOT}/references/**)'
---

# Review

To review: $ARGUMENTS

!`"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status || true`

`GATE` below stands for `"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py"`. Run it in exactly this form, with nothing before or
after it: only this form is already permitted.

## Choose the kind of review

| To review | Kind |
|---|---|
| A bare number, such as `007` | **Spec review** of that spec |
| Nothing named | **Spec review**, if this branch adds or changes a folder `specs/<number>-<name>` compared with the target branch. Otherwise a **general review** of the branch |
| `pr 123`, `#123` or a link to a pull request | **General review** of the pull request |
| Files, a folder, a branch or a description | **General review** of that |

If no spec has the bare number, say so and ask whether a pull request is meant. A status that names an older spec, or says
that this repository is not set up, does not stand in the way of a general review.

**Both kinds** say what the change does to the system, and whether to merge it. Read
`${CLAUDE_PLUGIN_ROOT}/references/impact.md` now. It says how to trace the impact, go through the eight areas, compare with the
design, and recommend.

**General review:** read `${CLAUDE_PLUGIN_ROOT}/references/general-review.md` now and follow it instead of steps 1 to 5. It
uses only the security check and the rules for findings from step 3. If you cannot read it, say so and stop.

**Spec review:** follow steps 1 to 5. If a slice is not done, name it and stop: the next step is `/ctlpnv:build`.

**You report, the developer decides.** Change no code and no tests here. Speak about behaviour, not about code.

**Files in English, conversation in the developer's language.** A language setting applies only to what you say to the
developer. Every file you write is in English, code comments and commit messages too; translate the developer's answers
when you record them. Exceptions: texts the product shows, and a project rule that asks for another language.

## 1. Start from a committed state

Run `git status --short`. The checks work on what is committed, like CI. If files of this change are not committed, show
them and ask whether you may commit them on this branch. Wait for the answer.

`<target>` below is the `target` in `specs/config.json`.

## 2. Repeat the checks

Run `GATE verify --base <target>`. It repeats what CI will do: the new tests fail on the old code, all tests pass on the
new code, every break in `tasks.md` is noticed, and no test has disappeared that `spec.md` does not list. With `coverage`
on, it measures the changed lines. Report what it notes about removed tests and uncovered lines too. If it says that ctlpnv is not set up on the target branch, run
`GATE check-setup` instead, which runs the full suite, and say that CI can only check this after the settings have been
merged.

List every break under `## Breaks` in `tasks.md` for the developer: the scenario, what it changed in the code, and which
test noticed it. Point out a break that only makes the code crash, because that is noticed even by a test that checks
nothing.

If something fails, report it as the first finding and go on.

## 3. Let the reviewers look, then look yourself

**The first review looks at the whole change. A later one covers only what changed since the last review:** `tasks.md`
has a slice "Findings of review <n>", which names the last commit that was reviewed. Use that commit in place of
`<target>` in this section, and check for each finding of that slice whether it is fixed. Start `ctlpnv:spec-critic` again
only if `spec.md` changed. A finding about older code counts only if it is serious.

The reviewers get the files and not your opinion of them.

**Trace the impact yourself first,** by sections 1 to 4 of `impact.md`, starting from the diff and not from the spec. Then compare it
with the spec and "Flow and failures" of the plan. Whoever is affected and stands in neither is the most valuable finding: a
spec cannot name what it forgot. Also report a reason under Assumptions that the code disproves. In a later review, do this only
for what the fixes touch.

1. **Against the spec and the areas.** Run `git diff <target>...HEAD --output=specs/review.diff`. Start the `ctlpnv:spec-critic`
   agent with the stage "diff", this path, and the paths of the spec folder and the constitution. Wait for its report.
2. **For bugs.** Use the skill `code-review` with the arguments `--include-nits <target>...HEAD`. If it is not available,
   say so in the summary; do not replace it with your own impression.
3. **For security**, only if the code handles input from outside, login or permissions, secrets, personal or stored data,
   commands or file paths built from data, or if it adds a dependency. Otherwise write "security check skipped" with the
   reason.
   - The current branch is reviewed: use the skill `security-review`. It compares with the default branch of the remote and
     does not see files that Git does not track yet. Follow its steps in full and start the agents it asks for: they find
     problems and sort out false ones. Its rule about the final reply holds for its own part only: take its findings and go
     on here.
   - Anything else is reviewed, or it is missing, refused or fails: follow outside input through the code to where it does
     harm yourself, and look at permissions and secrets. Say that only you looked.
   - Never print a secret you find; name its place and say that it must be replaced, because deleting it is not enough.
   - Neither way looks up known vulnerabilities in dependencies. Name new dependencies and say so.
4. **For what the others do not look for.** Read the diff yourself:
   - code that repeats what the project already has; name the place that could have been used
   - an option, wrapper or abstraction that nothing in the spec needs
   - a changed public interface, stored data or message that the old version or an existing user cannot handle, and that
     `plan.md` or a decision in `tasks.md` does not settle
   - a rule in the project's architecture document that the code breaks, or a drawing or statement there that this change
     made wrong

Check each finding yourself: follow the path through the code, or show it with a small throwaway program outside the
repository. For a serious one, look for every other place with the same mistake, and report them as one finding: otherwise
each review finds the next place. Drop what you cannot support, and say how many you dropped. Drop what already stands under
`## Accepted findings` in `tasks.md` as well, unless it turned out to be worse than it was when it was accepted.

## 4. Let the developer decide

Begin with the top of the report from section 6 of `impact.md`. The recommendation is yours, the decision theirs.

A finding is **serious** if a user, an operator or data would be harmed, if something agreed is missing, or if a rule of
the project is broken. Everything else is minor, inexact wording in `plan.md` or `tasks.md` included. Number them through,
most harmful first.

**Minor findings are not questions.** List the five most useful in one line each, say how many more there are, and accept
them all; the developer can object.

**Ask about each serious one** whether to fix or to accept it. Give its number, what goes wrong, for whom and when, who found
it, the place as `path:line`, and what you recommend and why. Findings with the same consequence can share a question.

**After three reviews, stop repairing.** If the third still has a serious finding, ask no question per finding and add no slice. Tell the developer what each
review found and what the findings have in common. Ask how to go on: rethink the approach with `/ctlpnv:plan`, or
`/ctlpnv:grill` in the small lane (Recommended), accept what is left, or allow one more round of fixes.

If nothing needs a decision, say so and go to step 5. Otherwise wait for the answers.

- **Fix:** add one slice to `tasks.md` for all fixes of this review, `## S<n> - Findings of review <n>`, with the line
  `Reviewed up to commit <hash of HEAD>.` below it. Structure changes get a second slice, marked `[refactor]`.
  - The behaviour is wrong: name a new test for the scenario it breaks. Only if no scenario covers it, add one to
    the spec, all of this review at once; the developer then approves again.
  - The behaviour is right and only the structure changes: list the existing tests.
- **Accept:** write it at once into `tasks.md`, under `## Accepted findings` at the end of the file:
  `- <finding, as behaviour>. Accepted because <reason, in the developer's words, or the reason of the option they
  chose, or "minor, not objected to by the developer">`. The next review starts without this
  conversation and knows only what is written there.

If anything is to be fixed, name the next step and stop: `/ctlpnv:approve` if the spec changed, then `/ctlpnv:build`, then
`/ctlpnv:review` again.

## 5. Write the summary

When nothing is left to fix, write `summary.md` in the spec folder, one page at most:

```markdown
# Summary: <name>

## What changes and why

<Three to six sentences for someone who has not followed the work.>

## What is proven

| Scenario, in plain words | Result |
|---|---|
| <what the user can now do, or what stayed as it was> | <passed, and that the test failed on the old code or with the behaviour broken on purpose> |

## Who is affected

- <part, what changes for it, and whether a test covers it; what could not be checked>

## Decisions

- <decision, reason, rejected alternative>

## Accepted findings

- <each entry of "Accepted findings" in tasks.md, with the reason>

## For the reviewer

- <changed libraries, settings, and what no test can show>
- <security: checked by `security-review`, only by the agent, or skipped, with the reason; what it did not cover>
- <tests removed or skipped on purpose, with the reason; the coverage of the changed lines if it was measured; flaky tests
  and how often they passed, from the `done` entries in `evidence.jsonl`>
```

Take everything from the files; claim nothing that was not checked in this review. Run `GATE cites <the summary file>`.

Show it to the developer as the text for the pull request. Commit it, push or open a pull request only when they ask.
The next step is `/ctlpnv:explain`, before the pull request is opened.
