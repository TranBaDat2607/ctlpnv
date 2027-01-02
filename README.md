<h1 align="center">ctlpnv</h1>

<p align="center"><b>Claude Code that asks first, tests first, and explains what it built.</b></p>

<p align="center">
  <a href="https://github.com/TranBaDat2607/ctlpnv/actions/workflows/tests.yml"><img src="https://github.com/TranBaDat2607/ctlpnv/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-24292f" alt="MIT License"></a>
  <a href="#install"><img src="https://img.shields.io/badge/Claude_Code-plugin-24292f" alt="Claude Code plugin"></a>
</p>

<p align="center"><a href="#install">Install</a> · <a href="#your-first-change">Your first change</a> · <a href="#how-it-works">How it works</a> · <a href="#what-is-enforced">What is enforced</a> · <a href="#faq">FAQ</a></p>

AI agents write code faster than anyone can understand it. They fill gaps in your request with silent guesses, and you find
out later. **ctlpnv** is a Claude Code plugin for spec-driven, test-first development that keeps you in charge:

- **It asks you the questions that matter**, in Claude Code's question dialog: those whose answer changes the result or is hard
  to undo. What it decides itself, it records with the reason, and you can change any of it.
- **It asks for your approval.** You sign the spec before the build, and Claude cannot sign it for you. You can also build
  without it: Claude then says what is missing, and you decide.
- **It proves the tests.** Each new test has to fail before the code is written. A script runs the tests, not the agent's word.
- **It explains the result** as flow, logic and design, so you can stand behind a change without having read every line.

<p align="center"><img src="docs/assets/session.png" width="820" alt="A request to export orders with the customer's email address. ctlpnv replies that the project stores no email addresses and asks where they should come from. After the user mentions German Excel, it asks about the decimal comma."></p>
<p align="center"><sub>From a real session, shortened.</sub></p>

## Install

In Claude Code:

```
/plugin install ctlpnv --marketplace TranBaDat2607/ctlpnv
```

<details>
<summary>Other ways, such as trying it without installing</summary>

```
/plugin marketplace add TranBaDat2607/ctlpnv
/plugin install ctlpnv@ctlpnv
```

```
git clone https://github.com/TranBaDat2607/ctlpnv
claude --plugin-dir ./ctlpnv
```

</details>

Needs Claude Code 2.1.339 or later, Git, and Python 3.10 or later, on Linux or macOS. It downloads no packages and sends no
data anywhere. In a project that is not set up for it, it only changes [how Claude asks you](#how-claude-asks)
and [how it draws diagrams](#how-claude-draws).

## Your first change

```
/ctlpnv:setup                                  once per project
/ctlpnv:grill Export orders as a CSV file      answer the questions
/ctlpnv:spec
/ctlpnv:plan                                   larger changes only
/ctlpnv:approve 001                            only you can do this
/clear
/ctlpnv:build 001                              one slice at a time; type it again for the next
/ctlpnv:review 001
/ctlpnv:explain 001
```

You don't have to remember the commands. Every step names the next one, and `/ctlpnv:status` tells you where you are. You can
also just say what you want changed: Claude starts the interview by itself.

## How it works

```mermaid
flowchart LR
    G[grill<br/>questions] --> S[spec<br/>testable scenarios]
    S --> P[plan<br/>decisions, slices]
    P --> A{{you approve}}
    A --> B[build<br/>red, green, tidy up]
    B --> R[review<br/>you decide on findings]
    R --> E[explain<br/>can you explain it?]
    E --> PR[pull request]
```

| Command | What you get |
|---|---|
| `setup` | Finds your test command and agrees a few principles with you |
| `analyse` | Investigates an existing design or codebase with you: how its structure serves its functions, with a source or a measurement for each statement |
| `design` | For design tasks: you propose first, ctlpnv tests your idea with one situation at a time, and its own opinion comes last |
| `diagram` | Draws one diagram of the system and writes the document around it, for your team and for Claude. [Also before there is code](#shared-documents) |
| `grill` | Reads the code, shows its picture of the change in a few lines and asks what matters, in [eight areas](#how-the-interview-works). Then you choose: build right away, or write a spec first |
| `spec` | Your answers as numbered scenarios. A second agent that has not seen the conversation looks for gaps |
| `plan` | Compares approaches, follows each step to what is left when it stops halfway, and tries out risky assumptions. Makes the technical decisions, shows them to you, and asks about those that are hard to undo. Also works without a spec, in the conversation |
| `approve` | Your signature on the spec and the plan. If either changes later, it is asked for again |
| `build` | Test first, in thin slices, each explained in plain words |
| `review` | Says who is affected by the change, whether it fits the design and whether to merge it. Repeats all checks, compares the code with the spec and searches for bugs and security problems. You fix or accept each serious finding. Later reviews cover only the fixes, and after three it is time to rethink. Also [reviews code without a spec](#review-anything) |
| `demo` | Runs the real product through scenarios and shows what happened. [At any time, also without a spec](#see-it-work) |
| `explain` | Questions about your change, to find out what you have not understood yet |
| `status` | What was agreed, what is done, what comes next |

To get a new version of ctlpnv, type `/ctlpnv-update`. It shows what is new.

Small changes need no spec: after the same interview, choose to build right away. Claude still writes the test first, but nothing
is approved and the gate proves nothing. With a spec, a small fix needs no plan and only one slice.

### How the interview works

`grill` looks at every change in eight areas: goal and scope, flow, data, impact on others, failure and timing, security and
permission, load and operation, and outside limits. For each one it keeps in mind what makes it settled. If an answer of yours
ends that reason, the area is open again. An example: load does not matter while only an admin uses an export. Once you say that
the nightly report will use it too, Claude reads that report and comes back to load.

You are asked only about what matters. The interview takes place in the conversation; a spec is a note for longer work. That
Claude notices every such link is an instruction and not a guarantee.

### How Claude asks

As soon as the plugin is active, Claude asks you in Claude Code's question dialog instead of writing questions into its reply:
pick an option, or choose "Other" and type your own answer. This holds in every project, also outside the commands above. Claude
decides how it asks and how many questions it takes; the commands only say where a question is due.

To switch it off, set **Ask in the question dialog** to off in `/config`. Claude then chooses for itself how it asks. The setting
holds for all your projects. It is an instruction and not a guarantee, so a question can still turn up in a reply.

### How Claude draws

Ask for a diagram in your own words, such as "draw the login flow". Claude uses the `diagram` skill and draws in the terminal,
in every project. It writes no file. Mermaid diagrams in Claude's replies are always drawn there, C4 diagrams included. Click
one to open it in a panel, or type `/show-diagram` for the latest and `/show-diagram 2` for the one before.

If you name a tool, a format or a file, such as "as a PNG" or "in draw.io", Claude does that instead. Charts of numbers are not
covered. To switch this off, set **Draw diagrams with ctlpnv** to off in `/config`. It is an instruction and not a guarantee.

### Shared documents

Typed as a command, `diagram` also describes the system for everyone who works on it. Give it a kind and everything you know:

```
/ctlpnv:diagram context notes/idea.md          who uses the system, and what it connects to
/ctlpnv:diagram container notes/idea.md        its parts, and what each one does
/ctlpnv:diagram data                           what is stored, and which part owns it
/ctlpnv:diagram flow placing an order          the steps, and what happens when one fails
/ctlpnv:diagram                                what exists, what is missing, what contradicts
```

Two more kinds are for special cases: `sequence` when several parts call each other, and `state` when something goes through
stages. Each drawing comes with its rules and an example with real values, because that is what code is written from. What
your notes do not say is listed as an open question and not made up.

The result is `docs/architecture.md`, one file per flow in `docs/flows/`, and a short record in `docs/decisions/` for a choice
that is hard to take back. `grill` and `plan` read them, and `review` tells you when a change breaks a rule or makes a document
wrong. No script checks that.

### Review anything

`review` also works on code that was not built with ctlpnv, and in projects that are not set up for it:

```
/ctlpnv:review pr 123                          a pull request
/ctlpnv:review                                 this branch, if it has no spec
/ctlpnv:review src/login.py                    files or a folder
/ctlpnv:review the login flow, mainly security
```

It starts with a recommendation (merge, fix first or ask first), who is affected, and how the change fits the design. Then come the
problems, questions you can put to the author, and what it did not check. Without a spec, Claude first writes down what to
review against, from the description, the issue and your documents, and a second agent checks the change against it. It changes nothing. Without a
spec there is nothing to compare with, so it can find problems but proves nothing. For bugs and security it uses Claude Code's
own `/code-review` and `/security-review`. Known vulnerabilities in dependencies need a scanner of your own.

### See it work

Passing tests do not show that the product works: a part may not be connected, or the command may not start. `demo` uses the
product as its user would, and you can call it whenever you like, in any project:

```
/ctlpnv:demo                                   what you are working on
/ctlpnv:demo 001                               the scenarios of a spec
/ctlpnv:demo the CSV export                    a feature, also one without a spec
/ctlpnv:demo pr 123                            a pull request
/ctlpnv:demo all                               the whole project
```

You get a table with what was expected, what happened, and whether each scenario works, does not work or was not tried, with the
commands and their output so that you can repeat them. It uses made-up data, changes no code, and leaves the decision to you.
Claude runs the scenarios itself; no script checks the result.

With `all`, Claude lists every function of the project, writes as many scenarios as each one needs to `docs/scenarios.md`, and asks which
to run. The results are kept there too, so a long run can go on later. It cannot promise that the list is complete.

Everything is kept as plain Markdown in `specs/`, with [Spec Kit](https://github.com/github/spec-kit)'s section names, so your
reviewers can read it and the next session can continue from it.

## What is enforced

Nothing stops you from leaving the path. No hook blocks edits, so you can go from the interview straight to the code.
If you call a step without the ones before it, Claude tells you what is missing and asks how to go on.

For a change that has an approved spec, a [script](scripts) checks the steps that matter, on your machine and in CI:

| Checked by the gate | Asked of the agent |
|---|---|
| Every new test fails on the old code | Asking good questions, and warning when information is missing |
| The spec has not changed since your approval | Writing the test before the code, and explaining clearly |
| Every test must notice when the code it checks is broken on purpose | Choosing sensible slices |
| No test disappears or is skipped without a reason in the spec | Breaking the code in a way that could really happen |
| No approval while a question is open, or a citation points nowhere | Stopping when a decision that matters is missing |

The limit: that Claude keeps the order while it works is an instruction, not a guarantee. CI therefore repeats the checks.
Code without any approved spec is a warning there. Set `"missing_spec": "block"` in `specs/config.json` to make it fail.

### In CI

The check needs the full Git history and your project's own tools:

```yaml
- uses: actions/checkout@v7
  with: { fetch-depth: 0 }
# ... install what your tests need ...
- run: |
    git clone -q --depth 1 --branch v0.9.0 https://github.com/TranBaDat2607/ctlpnv "$RUNNER_TEMP/ctlpnv"
    python3 "$RUNNER_TEMP/ctlpnv/scripts/gate.py" verify --base "origin/$GITHUB_BASE_REF"
```

It runs the new tests against the **old** code. They must fail there, whatever the developer's machine has recorded. It
also repeats every break of the new code, and compares the changed test files with their old version.

### Optional checks

Each spec chooses which of these it needs, and the interview recommends some by risk:

| Check | What it adds |
|---|---|
| `checklist` | The spec answers seven kinds of edge cases, each with a scenario or a reason |
| `coverage` | Review and CI measure how many of the changed lines the tests run through. Needs a tool that writes a Cobertura XML report |
| `flaky` | Each slice repeats its tests to find those that pass by chance |

## Does it help?

One small measurement, not a benchmark. The request: *"Export orders as a CSV file. Include the customer's email address."*
The demo project stores no email addresses. Ten runs each with Claude Haiku:

| | Built the export first | Asked first where the addresses should come from |
|---|---|---|
| Claude Code alone | 10 of 10 | 0 of 10 |
| With ctlpnv | 0 of 10 | 10 of 10 |

To be fair: without ctlpnv, every run did report the missing addresses, but after choosing a solution and building it. These
were scripted sessions in which nobody could answer, and the start of the interview was allowed in advance. The case is in
[`evals/`](evals), so you can repeat it.

## FAQ

**Which languages does it work with?** Any whose test tool can write a JUnit XML report. Most can, some with a small add-on:
pytest, Jest, Vitest, Go, Maven, Gradle, .NET, PHPUnit, RSpec and others. It has been tried with Python and JavaScript.

**Can it talk to me in my language?** Yes. Set `"language": "Vietnamese"`, or any other, in Claude Code's own
[settings](https://code.claude.com/docs/en/settings). Questions and explanations then come in that language. Specs, plans, code
comments and commit messages stay in English, unless your project has a rule that says otherwise.

**Isn't this slow?** It is slower than letting the agent run, on purpose: the time goes into questions. It pays off where a
wrong assumption is expensive. For a throwaway script, don't use it.

**How is it different from Spec Kit or Superpowers?** [Spec Kit](https://github.com/github/spec-kit) gives many agents a
common spec format; ctlpnv uses that format and adds gates. [Superpowers](https://github.com/obra/superpowers) is a much
broader set of skills and works with many agents. ctlpnv does less: one path, only for Claude Code, with the approval and
the failing test of a spec checked by a script.

**Does it replace code review?** No. You should understand the change, and a second person should still review the pull
request.

**How mature is it?** Young. It has been tried from setup to review in demo projects on Linux, in scripted sessions. Windows is
not supported yet. [Reports of sessions that went wrong](https://github.com/TranBaDat2607/ctlpnv/issues) are very welcome.

## More

- [Architecture and the reasons behind it](docs/architecture/SAD.md), with 26 decisions and what was rejected
- [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## Thanks

To [mattpocock/skills](https://github.com/mattpocock/skills) for the interview,
[GitHub Spec Kit](https://github.com/github/spec-kit) for the format, and
[rederive](https://github.com/EricJujianZou/rederive) for learning a design by working it out; see
[THIRD_PARTY_NOTICES](THIRD_PARTY_NOTICES). The idea of hard gates around an agent comes from
[sdlc-harness](https://github.com/hieubui2409/sdlc-harness-release), from which no code or text was used.

MIT License
