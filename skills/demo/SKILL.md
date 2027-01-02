---
name: demo
description: Runs the real product through scenarios. Use when asked to demonstrate or try out a feature.
argument-hint: "[spec number, feature, files, pull request or all; empty for the current work]"
allowed-tools:
  - 'Bash("${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py status)'
---

# Show that it works

To demonstrate: $ARGUMENTS

!`"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status || true`

Use the product the way its user does, and show the developer what it really did. **No step has to come before it:** it works
during a build, before or after a review, on old code, without a spec, and in a repository that is not set up. What the status
above says is missing does not stand in the way.

**A passing test is not a demonstration.** Tests can pass while the product fails: a part is not connected, a setting is
missing, the command does not start. So do not run the test suite in place of a scenario, and do not report its result as one.

**Change no code, no tests and no spec here.** You show, the developer decides.

## 1. Find what to show

| Named | Scenarios come from |
|---|---|
| A spec number | its `spec.md`: every `[new]` scenario, and each `[preserve]` scenario the change could have harmed |
| A feature, files or a pull request | the spec that covers it if there is one, otherwise the request, the issue, the pull request and the project's documents |
| `all`, or the whole project | everything a user can do with it, as described under "The whole project" |
| Nothing named | the work of this conversation, otherwise the spec in progress, otherwise what this branch changes. If none of these exists, ask what to show |

For one feature without a spec, write three to seven scenarios as situation, action and result: the ordinary case first, then the mistakes and
limits that would hurt a user most.

- **Write down the expected result before you run anything,** as a concrete value. It comes from the spec, the request or a
  document. Never take it from the code: the code would then agree with itself. If no source says it, mark it "nobody has said", and
  show what happens without calling it right or wrong.
- **Join scenarios into the path a user takes** where they belong together, such as create an order, export it, open the file.
  The places where parts meet are what tests miss most. Each scenario still gets its own result.
- **Not built yet:** if slices are open, show what exists and list the rest as not tried.

Show the list in a few lines and go on. Ask only if running it needs something you do not have, or could do harm.

## 2. Prepare

Find out how the product is started: its documents, its scripts, a skill of the project. Use what a user would use:

| Product | Use it through |
|---|---|
| Command line | the real command, in a new process |
| Service | the running server, with real requests |
| Web or desktop | the running interface, with a browser or screen tool if there is one; take screenshots |
| Library | a small throwaway program that uses only the public interface, as a caller would |
| Job or pipeline | the real entry point, on a small input |

- **Never touch real data, real accounts or other people.** Use made-up data, a temporary folder or database, and the test mode of
  an outside service. Send no mail or message, make no payment, deploy nothing. Check where the settings point before you
  start. If a scenario cannot be shown safely, do not try it.
- Keep throwaway programs, data and output outside the repository. Note `git status --short` and the commit now.
- If the product does not start, that is the first result. Say what you ran and what it printed, and do not repair it.

## 3. Run

Run each scenario, and look at the result where the user would: open the file, load the page again, ask the service for what was
saved. A message that says "done" or an exit code of 0 is not yet the result.

- Keep the exact command or steps and the output that matters. Shorten it, never retell it. Leave out secrets.
- If the result is not the expected one, run it once more from a clean start, to rule out a mistake of yours. If the results
  differ, say so.
- A replaced part, such as a fake payment service, belongs in the report: what stands behind it was not shown.

Afterwards, stop only what you started, remove your temporary data, and compare `git status --short` with the one from before. If the
product left something in the repository, name it.

## 4. Report

Begin with one sentence: how many scenarios work, how many do not, how many were not tried, and the commit, with "and uncommitted
changes" if there were any. Then the table, in the developer's language:

| # | Scenario | What I did | Expected | What happened | Result |
|---|---|---|---|---|---|

- **Works**: you saw the expected result yourself, in this run.
- **Does not work**: you saw another one.
- **Not tried**: with the reason. Never count it as working, and never guess how it would end.

Below it, for each scenario, the command or steps with the real output, so that the developer can repeat it. Then, for each
one that does not work, in plain words: what the user gets instead, the likely cause as `path:line`, and whether the project's tests
notice it. Say last what this did not show.

**The developer decides** whether that is enough; never call the feature accepted yourself. Write no file, unless the developer asks for one or the whole project is shown.

If something does not work, name the way on, and do not start it: with a spec that is not merged, a new slice in `tasks.md`, which
begins with a test that fails for this reason, then `/ctlpnv:build`. Otherwise `/ctlpnv:grill` with the problem. After a repair,
`/ctlpnv:demo` shows it again. A result holds only for the code it was seen with.

## The whole project

There is no fixed number of scenarios here: each function gets as many as it has different outcomes for its user.

**Files in English, conversation in the developer's language.** A language setting applies only to what you say to the
developer. Every file you write is in English, code comments and commit messages too; translate the developer's answers
when you record them. Exceptions: texts the product shows, and a project rule that asks for another language.

1. **List every function first,** from the documents and from the places where a user gets in: commands, pages, requests, scheduled
   jobs. The code may say that a function exists, not what its right result is. A function that only the documents or only the
   code knows is worth reporting.
2. **Go through these for each function,** and write a scenario wherever the user would get a different result: the ordinary case,
   limits, nothing and very many, wrong input, no permission, twice or at the same time, stopped halfway or an outside service
   that fails, old data. Do not pad: what does not apply gets no scenario. Then add the paths that lead through several functions.
3. **Write them to `docs/scenarios.md`,** or where the project already keeps such a list. If it exists, extend it and keep the numbers.
   One table per function: number, situation, action, expected result, its source, how much harm a failure does (high, medium or
   low), last result with its commit. Here "nobody has said" is a question to the developer; collect these at the end of the file.
4. **Show the list of functions with the number of scenarios of each,** and ask whether to run all, only those with high harm, or none
   for now. Recommend all if they run within minutes.
5. **Run them, high harm first,** by sections 2 and 3, and write each result into the file right away: a long run can stop halfway, and
   the next one goes on with what has no result for this commit.

In the report, show only what does not work and what was not tried, the numbers per function, and where the file is. Never call the list
complete: name the functions you could not look into.
