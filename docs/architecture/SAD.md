# Software Architecture Document: Spec-and-Test-Driven Coding Plugin for Claude Code

| | |
|---|---|
| Status | **Draft 0.29.** Built: the gate script, its hooks, all skills and the agent `spec-critic` (steps 1 to 3 of 4). Not built: the two demo projects with CI. How the design developed: [HISTORY.md](HISTORY.md). |
| Date | 2027-01-02 |
| Scope | Version 1 (v1) of the plugin |
| Template | arc42 9.1.3 (November 2026), all 12 sections |
| Plugin name | `ctlpnv`. Commands appear here without the prefix, so `grill` means `/ctlpnv:grill`. |

**How to read this.** Statements about Claude Code and the reference projects were checked against their docs or source on 2026-12-17 (see [Sources](#sources)). Numeric targets are proposals, not measurements. The questions raised along the way and their answers are in [section 11.3](#113-open-questions).

---

## 1. Introduction and Goals

### 1.1 Requirements Overview

The plugin makes Claude Code follow one disciplined path from idea to pull request. It is meant for any software project in which wrong requirements and code nobody understands cost more than slow typing. It must also work in large teams, under company rules. It assumes no particular language, tool or industry.

| ID | Requirement | Origin |
|---|---|---|
| FR-1 | **Grill.** Before anything is written, the agent interviews the developer until every open decision is settled by the developer. | Core idea, after `mattpocock/skills` |
| FR-2 | **Spec first (SDD).** The agreed behaviour is written as a spec in Spec Kit's format, with numbered requirements and acceptance scenarios. A human approves it together with the plan before the build. The developer may skip this knowingly (ADR-20). | Core idea, with `github/spec-kit` as reference |
| FR-3 | **Test first (TDD).** Each piece of work goes red, then green. The failing test run is recorded by a script, not claimed by the agent. | Core idea, after `sdlc-harness` |
| FR-4 | **Traceability.** Every requirement links to an acceptance scenario, every scenario to at least one test, and every change to production code links to an approved spec. | Follows from FR-2 and FR-3 |
| FR-5 | **Explain.** The agent briefs the developer on each step, and quizzes them on the finished change before the pull request. Both are about flow, logic and design, not about code. | Goal: developers really understand what the AI is doing |
| FR-6 | **Independent check.** CI repeats the important checks without trusting anything the developer's machine recorded. | Needed in a large company |
| FR-7 | **Opt-in per repository.** In a repository that has not been set up, the plugin changes nothing but the way Claude asks and draws diagrams. A setting switches off each of the two (ADR-26, ADR-31). | Needed for company-wide rollout |
| FR-8 | **Design tasks.** On request, the developer works out why the existing system is built the way it is, and proposes their own design before seeing the agent's. | Goal: understand why experienced engineers design as they do, after `rederive` |
| FR-9 | **General purpose.** Nothing in the skills or the gate script depends on one language, test tool, CI system, Git server or industry standard. | Goal: usable in every project |

**Not in v1:** unattended or parallel coding agents, issue tracker integration, dashboards and telemetry, a central policy server, agents other than Claude Code, and deployment steps.

### 1.2 Quality Goals

In priority order. When two conflict, the higher one wins.

| # | Goal | What it means here |
|---|---|---|
| 1 | **Understandability** | The developer can explain the flow, logic and design of every merged change without having read its code, and can read the plugin itself in one sitting. |
| 2 | **Right behaviour** | What is built is what was agreed. Gaps show up in the spec, not in production. |
| 3 | **Trustworthy evidence** | "Tested first" and "approved" are facts a script can check, not sentences the agent wrote. |
| 4 | **Proportionate effort** | A small fix does not pay the price of a large feature. |
| 5 | **Adaptability** | A team can change a rule or a template without understanding the whole system. |

### 1.3 Stakeholders

| Role | Expectation |
|---|---|
| Developer | Clear steps, few interruptions, understands the result |
| Tech lead / architect | Specs worth reviewing, standards respected, decisions recorded |
| Code reviewer | Can see which scenario each change serves and which test proves it |
| Platform / developer-tools team | Central rollout, version control, few support tickets |
| Security and compliance | No new data flows, an honest account of what the controls can and cannot stop |
| Plugin maintainers | Small code base, behaviour that can be regression-tested |

---

## 2. Architecture Constraints

### 2.1 Technical constraints (from Claude Code)

| ID | Constraint | Consequence |
|---|---|---|
| TC-1 | Skills are instructions. The model can ignore or misread them. | Anything that must hold is checked by the gate script and by CI. |
| TC-2 | A hook that crashes or cannot start does **not** block by default. `"onFailure": "block"` changes that, from Claude Code 2.1.295. | The approval hooks set it. |
| TC-3 | Plugin hooks are active in every session where the plugin is enabled, not only when one of its skills runs. | Every hook first checks whether the repository has opted in. |
| TC-4 | Agents shipped in a plugin cannot define their own `hooks`, `permissionMode` or `mcpServers`; those fields are ignored. | Gates live in the plugin's `hooks/hooks.json`. |
| TC-5 | The plugin's install folder changes on every update and must not hold state. | All project state lives in the repository. |
| TC-6 | A developer can switch hooks off locally, unless the company force-enables the plugin through managed settings. | Local gates guide; CI enforces. |
| TC-7 | The manifest's `engines` field, which declares the supported Claude Code version, needs 2.1.323. The `--include-nits` option of `/code-review` needs 2.1.339. | Minimum supported version: **2.1.339**. |
| TC-8 | Claude Code loads `CLAUDE.md` and `.claude/rules/` by itself, but not `.specify/memory/constitution.md`. | The constitution is imported from `CLAUDE.md` (8.13). |

### 2.2 Organizational and legal constraints

| ID | Constraint | Consequence |
|---|---|---|
| OC-1 | The `sdlc-harness` plugin manifest declares **AGPL-3.0**, a strong copyleft licence. | Reuse its *ideas* only. Copy no code, prompts or prose. |
| OC-2 | `mattpocock/skills`, Spec Kit, OpenSpec, Superpowers, `addyosmani/agent-skills` and `rederive` are MIT. | Text may be adapted if the copyright notice is kept, in a `THIRD_PARTY_NOTICES` file. |
| OC-3 | Large companies often restrict plugin sources. | The plugin must install from a private, internal marketplace. |
| OC-4 | Developer machines may be locked down, offline from public registries, or on Windows. | No package downloads at install time or at run time. |

### 2.3 Assumptions

- No industry standard is built in. Some projects must follow one, such as IEC 61508, ISO 26262 or IEC 62443. The plugin does **not** make a project compliant, and such a project must ask the people responsible for compliance before using it (8.16).
- Projects use Git, and their test runner can produce a JUnit XML report.

---

## 3. Context and Scope

### 3.1 Business Context

```mermaid
flowchart LR
    Dev([Developer])
    Rev([Reviewer / tech lead])
    Plat([Platform team])
    subgraph S[Scope of this document]
        P[Coding plugin]
    end
    Dev -- "idea, decisions, approval, answers" --> P
    P -- "questions, spec, step briefs, quiz" --> Dev
    P -- "spec, evidence, review report" --> Rev
    Plat -- "versions, company policy" --> P
```

| Partner | Gives the plugin | Gets from the plugin |
|---|---|---|
| Developer | Idea, decisions, approval, answers to the quiz | Questions with recommended answers, draft spec, step briefs, code and tests |
| Reviewer | Pull request approval | One-page summary, approved spec, test evidence |
| Platform team | Released versions, company policy | A versioned plugin, a CI check |

### 3.2 Technical Context

```mermaid
flowchart LR
    CC[Claude Code]
    P[Plugin<br/>skills, agents, hooks, gate script]
    R[(Git repository<br/>code, specs/)]
    T[Project test runner]
    CI[CI pipeline]
    M[Private plugin marketplace]
    M -- "install, update" --> CC
    CC -- "loads skills; hook events as JSON on stdin" --> P
    P -- "allow, deny or ask, as JSON" --> CC
    P -- "reads and writes files" --> R
    P -- "runs command, reads JUnit XML" --> T
    R -- "pull request" --> CI
    CI -- "runs gate script: verify" --> R
```

| Interface | Form |
|---|---|
| Claude Code to hooks | JSON on standard input, JSON or exit code back |
| Gate script to test runner | Command from the project configuration, result as JUnit XML |
| Gate script to CI | Command line, exit code 0 or 1, plain-text report |
| Plugin to network | **None.** The plugin makes no network calls. |

Claude Code itself sends prompts and file contents to the configured model provider. That is outside this plugin's scope and is covered by the company's agreement for Claude Code.

---

## 4. Solution Strategy

### 4.1 The path

```mermaid
flowchart LR
    X[design<br/>optional] -.-> A
    A[grill] --> B[spec] --> D[plan] --> C{{Human<br/>approves}} --> E[build<br/>red, green, refactor] --> F[review] --> G[explain] --> H[Pull request] --> I{{CI verify}}
```

### 4.2 Fundamental decisions

| Goal | Approach | Decision |
|---|---|---|
| Understandability | Decisions are grilled out of the developer, work happens visibly in the main session, and the developer explains the result back. Design tasks have their own command. | [ADR-3](#adr-3-build-in-the-main-session-one-slice-at-a-time), [ADR-7](#adr-7-the-quiz-at-the-end-advises-and-does-not-block), [ADR-14](#adr-14-design-is-a-separate-command), [ADR-16](#adr-16-the-developer-understands-flow-logic-and-design-the-agent-writes-the-code) |
| Right behaviour | One short spec per change in Spec Kit's format, with testable scenarios. Open questions block approval, which covers the spec and the plan. | [ADR-2](#adr-2-one-spec-per-change-frozen-at-merge), [ADR-8](#adr-8-spec-kit-is-the-reference-format-not-a-dependency), [ADR-13](#adr-13-one-approval-after-the-plan) |
| Trustworthy evidence | A script runs the tests and records the result. CI proves again that the new tests fail on the old code. | [ADR-1](#adr-1-instructions-guide-a-script-decides), [ADR-4](#adr-4-ci-re-proves-red-against-the-old-code), [ADR-17](#adr-17-tests-are-the-proof) |
| Proportionate effort | Two lanes, small and full, plus file types that are exempt. | [ADR-6](#adr-6-two-lanes) |
| Adaptability | Eleven skills, one agent, one gate script, plain files. | [ADR-5](#adr-5-one-python-program-standard-library-only) |

### 4.3 What is taken from existing approaches

| Source | Adopted | Deliberately not adopted |
|---|---|---|
| **mattpocock/skills** | Interview in rounds, a recommended answer for each question, "facts are the agent's job, decisions are the user's", tests only at agreed boundaries, vertical slices, separate reviews for standards and for spec, the three tests for what deserves an ADR (8.19) | No enforcement: the skills rely on the model following instructions. `GLOSSARY.md` in the project, postponed (ADR-12) |
| **sdlc-harness** (ideas only, OC-1) | Instructions plus real gates, state derived from files, blocking in CI, openness about what a gate cannot prove, a reason with every rule | Its size: the v7.6.0 bundle holds 70 skills and 84 files in its hooks folder. Its four labels on every claim (see ADR-10). Its lasting code map (see ADR-11). Its registers for decisions, terms, lessons and backlog (see ADR-12). Its own tree of review rules (see ADR-15) |
| **GitHub Spec Kit** (SDD reference) | Order of steps, spec template, file layout, requirement IDs, the project constitution, `[NEEDS CLARIFICATION]` markers, the `## Clarifications` record of answers | Guessing to fill gaps, tests as an option, its command-line tool (see 8.7 and ADR-8) |
| **OpenSpec** | Thinking in changes to an existing system, not only new features | Merging each change into a permanent master spec (deferred, see ADR-2) |
| **Superpowers** | "Evidence before claims": no success statement without a fresh test run | Long unattended runs by subagents |
| **addyosmani/agent-skills** | Listing assumptions openly; watching the diff for weakened tests | 26 skills (see also ADR-21), and an autonomous mode with a single approval (see ADR-9) |
| **ponytail** | Taking the first option that fully works, from existing code to new code; a list of what is never left out (8.17) | "The shortest working diff wins"; being active for the whole session (see ADR-21) |
| **Engineering guides of Google and Amazon** | Clear before short, small separate changes, finding users before a change, releases that can be taken back (8.17) | Rules for single languages; tools that search a whole company's code |
| **rederive** | The developer works out a design from the problem, with constraints added one at a time; pointing to where the design lives in the code | Never showing the answer; a decision map of the whole repository; publishing sketches as an artifact and the ready-made post on X, which take project details off the machine (see ADR-14) |
| **softaworks/agent-toolkit, muthub-ai/c4-skills** and the checklist of the C4 model | What each kind of diagram shows, common mistakes such as a library drawn as a container, arrows with a concrete label, assumptions kept visible (8.19) | Class, component and cloud diagrams, colours and themes, rendering with extra tools; a fixed dialogue in phases (see ADR-25) |
| **Research on code comprehension**: Questions about Learners' Code, the Block Model, Bloom's revised taxonomy | How to write quiz questions about a person's own code, and which levels they should cover (8.14) | Automatic scoring and questions that only test recall of names |
| **Anthropic's guidance** (Claude Code best practices, skill authoring, reducing hallucinations) | Evidence as the command plus its output; a source for every claim, or the claim is withdrawn; permission to say "not known"; a script that checks intermediate files; hooks only for rules without exceptions; evaluations before instructions; no architecture description for Claude, since it reads the repository itself; the built-in Explore helper and code intelligence plugins for finding code; Claude Code's auto memory and `CLAUDE.local.md` for knowledge between changes; `CLAUDE.md`, path-scoped rules and `/code-review` for standards | Nothing rejected |

Two findings shaped the design most:

1. **The harness records red-before-green but does not act on it.** In the v7.6.0 bundle, the function that answers "did a failing run precede the passing one?" is called only by its own unit tests. No gate uses it. This plugin makes that check the centre of its TDD pipeline.
2. **Spec tools can be too heavy.** In Birgitta Böckeler's comparison of spec-driven tools, Kiro turned a small bug into 4 user stories with 16 acceptance criteria. She would "rather review code than all these markdown files", and saw agents ignore instructions despite all the files. She also found Spec Kit overkill for the size of her task, so following its format must not mean copying its volume. Hence the short spec, the small lane, and gates that do not depend on the agent's cooperation.

FR-5 also has some evidence behind it. In a randomized study of 52 mostly junior engineers learning a new library, the group using AI scored 50% on a comprehension quiz and the group without it 67%. Participants who used AI to ask for explanations kept more of their understanding. The study used a chat assistant, not a coding agent, so treat it as a strong hint and not as proof.

A second study did use a coding agent. 54 computer science students built a small website, either with an agent that edited their code or with a chatbot that left the writing to them. The agent group finished more of the task but scored clearly lower on questions about their own code (p < 0.002, Cohen's d above 0.8). Students who reviewed each changed file understood more than those who accepted edits automatically, though the authors call this comparison exploratory. It is a preprint with a small web task, so it supports the direction of this design but does not prove it. Its questions were about the code itself, while this plugin aims at flow, logic and design. Whether briefs and a quiz achieve that without reading code is not shown by either study, so the pilot has to measure it (QS-1).

---

## 5. Building Block View

### 5.1 Level 1: Whitebox Overall System

```mermaid
flowchart TB
    subgraph Plugin
        SK[Skills<br/>what the agent should do]
        AG[Review agent spec-critic<br/>independent second look]
        HK[Hooks<br/>when a check runs]
        GT[Gate script<br/>what is allowed]
    end
    subgraph Repo[Project repository]
        CF[Project configuration]
        SP[Spec folders]
        GL[Constitution]
    end
    LM[Local memory of Claude Code<br/>developer's machine only]
    CR[/code-review<br/>built into Claude Code/]
    CIJ[CI job]
    SK --> AG
    SK --> CR
    SK -- "run tests, show status" --> GT
    HK --> GT
    GT --> CF
    GT --> SP
    SK --> SP
    SK --> GL
    SK -. "read before asking" .-> LM
    CIJ -- "verify" --> GT
```

**Reason for this split.** Judgment (skills, agents) is kept apart from rules (gate script). Every rule lives in exactly one place, and the same code runs on the laptop and in CI.

| Building block | Responsibility | Location |
|---|---|---|
| Skills | Guide the agent through each step | `skills/<name>/SKILL.md` |
| References | Detail that a skill needs only for some changes; the skill names the file and when to read it | `references/<topic>.md` |
| Review agent | Read-only criticism from a fresh context | `agents/spec-critic.md` |
| `/code-review` (part of Claude Code, not of the plugin) | Finds bugs and broken project rules in the diff | Built in |
| Hooks | Connect Claude Code events to the gate script | `hooks/hooks.json` |
| Gate script | Decide, run tests, record evidence, verify | `scripts/gate.py` for commands, hooks and specs; `scripts/proof.py` for running tests and replacing code |
| Asking | Tells Claude in the system prompt of every session, in every project, to ask through the question dialog and not to settle silently what matters. The setting `ask_in_dialog` switches it off (8.11, ADR-26) | `hooks/asking.ts`; the setting in `.claude-plugin/plugin.json` |
| Drawing | Tells Claude in the system prompt of every session, in every project, to draw with the skill `diagram` unless the developer names a tool, a format or a file. The setting `draw_with_ctlpnv` switches it off (ADR-31) | `hooks/drawing.ts`; the setting in `.claude-plugin/plugin.json` |
| Update command | `/ctlpnv-update`: refreshes the marketplace, updates the plugin with Claude Code's own commands and shows the changelog. Runs in code, without the model, and touches neither the gate nor the project | `hooks/update.ts` |
| Diagrams | Draws the Mermaid diagrams in Claude's replies, C4 included, and shows one in a panel after a click or `/show-diagram`. Runs in code, without the model, and touches neither the gate nor the project | `hooks/diagram.tsx`; layout of C4 in `hooks/c4.ts`; other diagrams by a copy of grok-mermaid in `hooks/vendor/` |
| Project configuration | Test command, linter command, file patterns, dependency files, pace | `specs/config.json` in the project |
| Spec folders | Spec, plan, tasks, approval and evidence for each change; the design, if there was a design task | `specs/<number>-<short-name>/` in the project |
| Constitution | Three to seven non-negotiable principles, each with its reason | `.specify/memory/constitution.md` in the project |
| Shared documents | The system as diagrams with their rules, one file per main flow, and decisions that are hard to take back. Only if the developer asks for them (8.19) | `docs/architecture.md`, `docs/flows/` and `docs/decisions/` in the project, or wherever it keeps them already |
| Local memory (part of Claude Code, not of the plugin) | Decisions, lessons and preferences that outlive one change, for this developer only | Auto memory in `~/.claude/projects/<repo>/memory/`, and `CLAUDE.local.md` (not committed) |

### 5.2 Level 2: Skills

"Typed only" means Claude cannot start the skill by itself (`disable-model-invocation: true`).

| Skill | Started by | Does | Produces |
|---|---|---|---|
| `setup` | Typed only | Detects the test runner and the linter. Finds the standards the project already has and does not copy them (8.13). Agrees a few principles, each with its reason, and offers to import them into `CLAUDE.md`. Writes `specs/.gitignore`. Recommends a code intelligence plugin for the project's language | `specs/config.json`, `specs/.gitignore`, `constitution.md` |
| `design` | Typed only | For design tasks: the developer works out the reasons behind the existing design, then proposes their own (8.12) | `design.md` |
| `diagram` | Developer or Claude | Asked for a drawing in the developer's own words: draws it in the reply, without files (ADR-31). Typed, or asked for a document: draws one diagram (context, container, data, flow, sequence or state) from the material it is given, and writes the rules, failures and example that belong to it. Compares it with the other diagrams. What no source says becomes an open question. Without a kind, says what exists, what is missing and what contradicts (8.19) | Nothing, or `docs/architecture.md`, `docs/flows/<name>.md`, `docs/decisions/` |
| `grill` | Developer or Claude | Reads the code and interviews in rounds, settling scope first (8.11): follows eight areas and opens one again when an answer ends the reason it was closed for (ADR-27), proposes `[preserve]` scenarios from the tests it found, looks up facts itself, asks the few questions that matter with a recommended answer, and lists what it decided itself (ADR-22). Before asking, checks `design.md`, past specs and local memory for an earlier answer (8.10). Suggests `design` in one line when a decision is hard to reverse. The developer chooses between building right away, without files, and a spec. Only then are the "Current behaviour" section (8.9) and each answer written into `spec.md`. | Nothing, or the start of `spec.md` with `## Clarifications` |
| `spec` | Typed only | Writes the spec from the grilling using Spec Kit's sections, then has `spec-critic` attack it. Names who is affected by the change and why an area was left out (ADR-28). In the small lane, also writes the single slice | `spec.md`; `tasks.md` in the small lane |
| `plan` | Typed only | Full lane, or without a spec for a change agreed in the conversation, then without files. Compares whole approaches, follows each step to what is left when it fails (ADR-28), cuts the spec into thin end-to-end slices, tries out the riskiest assumptions (8.15), makes the technical decisions, asks about those that are hard to undo, and lists the others for the developer, checks the plan against the constitution, then has `spec-critic` review it (8.11). Adds a before/after diagram when three or more parts interact | `plan.md`, `tasks.md` |
| `approve` | Typed only | Records the human's approval of spec and plan (see 6.2), then names the next two steps: `/clear` and `build` (8.2) | `approval.json` |
| `build` | Typed only | Runs the red, green, refactor loop for one slice at a time, with a brief before and after. Stops and asks when a decision that matters is missing (8.11). Writes the code by a few general rules (8.17) | Tests, code, evidence |
| `review` | Developer or Claude | With a spec: runs the full test suite again, then `spec-critic`, the built-in `/code-review --include-nits` and, for risky changes, `/security-review`, and looks itself for repeated code, needless abstractions and incompatible changes (8.17). Explains each serious finding as behaviour, and the developer decides on it. Later reviews cover only the fixes; after three, it asks whether to rethink the approach (8.15). Drafts the pull request text (8.15). Without a spec: reviews a pull request, branch, files or topic and only reports (8.18) | `summary.md`; nothing without a spec |
| `demo` | Developer or Claude | At any time, with or without a spec: uses the real product as its user would, scenario by scenario, and sets what happened beside what was expected. Changes no code (ADR-32) | Nothing; `docs/scenarios.md` for the whole project |
| `explain` | Developer or Claude | Writes questions about the finished change by the rules in 8.14, asks them one at a time and corrects misunderstandings | `understanding.md` (not committed) |
| `status` | Developer or Claude | Reads the spec folder and says what was agreed, what is done, what is open and what comes next (8.14) | Nothing |

### 5.3 Level 2: Review agent and code review

| Reviewer | Question it answers | Access |
|---|---|---|
| `spec-critic` | On a draft spec: what is missing, ambiguous or untestable? On a plan: what is decided here that the spec does not support, or that contradicts a Clarification? On a diff: what was asked for and not built, or built and not asked for? | Read-only |
| `/code-review` (built in) | Does the diff contain bugs, or break a rule in `CLAUDE.md` or `REVIEW.md`? | Reports only; `review` does not use its `--fix` option |
| `/security-review` (built in) | Does the current branch bring a security problem that can be exploited? | Reports only; used when the change touches something risky (8.18) |

The findings of the reviewers stay separate in `summary.md`, so good style cannot hide a wrong result.

### 5.4 Level 2: Gate script

| Command | Called by | Purpose |
|---|---|---|
| `record-approval` | Hook on the typed `approve` command | Refuse while a clarification marker is open or a citation does not resolve (8.8); in the full lane, also while `plan.md` is missing. Otherwise write the approval with a fingerprint (hash) of `spec.md` and, in the full lane, `plan.md` |
| `cites <file>` | `design`, `spec`, `plan`, `review`, `record-approval`, `verify` | List the citations in an artifact that do not resolve (8.8) |
| `brief <slice>` | `build` | Print what one slice needs from the spec folder, and name what is left out (8.2) |
| `red <slice>` | `build` | Run the slice's tests before the code changes. Tests for `new` scenarios must **not** pass; tests for `preserve` scenarios must pass |
| `green <slice>` | `build` | Run the same, unchanged tests; succeed only if they all pass |
| `can-fail <scenario>` | `build` | Break the behaviour for a moment, require the test to fail, restore the code (8.15). For `preserve` scenarios, and for `new` ones that an earlier slice already brought (6.5) |
| `break <scenario>` | `build` | After green: break the new code for a moment, require a test of the scenario to fail, restore the code, and write the break into `tasks.md` (8.15) |
| `check-setup` | `setup` | Run the full suite and the linter with the new settings, and list the files by kind, so that mistakes in the patterns are seen |
| `done <slice>` | `build` | Run the full suite, or the project's command for nearby tests, and the linter; repeat the tests if the spec asks for `flaky`; try the breaks again that this slice could have affected; close the slice and tick its lines in `tasks.md` |
| `status` | Any skill, developer | Show the current state and the next permitted step |
| `verify` | CI | Repeat the checks independently (see 6.4) |

### 5.5 Level 3: Contents of a spec folder

```text
.specify/memory/constitution.md  * project principles
specs/
├── config.json                    project configuration
├── .gitignore                     keeps understanding.md out of Git
└── 007-export-report/
    ├── design.md                 only after a design task: problem, reasons, options, choice
    ├── spec.md                  * current behaviour, clarifications, stories, scenarios, requirements, assumptions
    ├── plan.md                  * technical approach, decisions, test boundaries (full lane)
    ├── tasks.md                 * slices, each with its scenarios, tests and decisions made during the build
    ├── approval.json              who, when, fingerprints of spec.md and plan.md
    ├── evidence.jsonl             red, green and done records, written by the script
    ├── summary.md                 one page for the reviewer, used as the pull request text
    └── understanding.md           the developer's final explanation; local, not committed
```

The settings in `specs/config.json`, here for a Python project:

```json
{
  "tests": {
    "slice": ["pytest", "-q", "--junitxml={report}", "{files}"],
    "all": ["pytest", "-q", "--junitxml={report}"]
  },
  "lint": ["ruff", "check", "."],
  "files": {
    "tests": ["tests/**"],
    "exempt": ["docs/**", "*.md"],
    "dependencies": ["requirements.txt", "pyproject.toml"]
  },
  "target": "main",
  "missing_spec": "report",
  "pace": "slice"
}
```

- Commands are lists, so no shell is involved. `{report}` becomes the path of the XML report, `{files}` the test files of the slice. For tools that expect something else there are `{dirs}` (their folders) and `{stems}` (their names without ending). Tools with a fixed report location name it in `tests.report`, such as `target/surefire-reports/*.xml`.
- Every file that matches no pattern is production code. A forgotten pattern therefore makes the gate stricter, not weaker.
- `missing_spec` is `report` during the pilot and `block` afterwards.
- Optional: `tests.near`, a command for the tests near a change, where `{changed}` stands for the changed files; `coverage` with `command`, `floor` and `report`; `flaky` with `reruns` and `max`; `verify` with `"compare": false` to switch off the comparison with the old tests.

Files marked `*` use Spec Kit's names and locations. Spec Kit's further files (`research.md`, `data-model.md`, `contracts/`, `quickstart.md`) are written only when a change needs them.

An extract from `spec.md`, starting with the section written before the first question:

```markdown
## Current behaviour

- Export starts at `ExportController.export`, see `src/web/export.py:31`.
- Orders are loaded by `OrderRepository.find_by_date`, see `src/orders/repo.py:58`.
- Rows are written by `CsvWriter.write`, see `src/export/csv.py:12`.
- Existing test: the filter is kept after export, see `tests/web/test_export.py:40`.
```

Then the user stories:

```markdown
### User Story 1 - Export orders (Priority: P1)

**Acceptance Scenarios**:

1. [new] **Given** orders in the date range, **When** the user exports,
   **Then** the file has one row per order (FR-001)
2. [new] **Given** no orders in the date range, **When** the user exports,
   **Then** the file contains the header row only (FR-002)
3. [preserve] **Given** the order list is open, **When** the user exports,
   **Then** the current filter stays unchanged (FR-003)
```

And from its Assumptions section, before the developer has answered:

```markdown
## Assumptions

- Orders are loaded by `OrderRepository.find_by_date`, see `src/orders/repo.py:58`.
- Out of scope: scheduled exports, formats other than CSV. (confirmed by the developer)
- Size: smallest change that works, no progress bar. (confirmed by the developer)
- [NEEDS CLARIFICATION: Are cancelled orders exported?]
```

The first line carries a citation that the script checks. The last one blocks approval until the developer answers it in `grill`; it then becomes a plain line ending in "(confirmed by the developer)".

The second scenario is referred to as `US1/AC2`, the same form Spec Kit uses. The marks `[new]` and `[preserve]` are our addition. `new` means the behaviour does not exist yet; `preserve` means existing behaviour that must not change. The gate treats the two differently (5.4, 6.4). A pure refactoring has only `preserve` scenarios: its tests must pass before and after, and no red is required.

The slices in `tasks.md`. Each line names a scenario and its tests, written as `file::test name`:

```markdown
## S1 - Export with one row per order

- [ ] US1/AC1: `tests/web/test_export.py::test_one_row_per_order`
- [ ] US1/AC3: `tests/web/test_export.py::test_filter_is_kept`

## S2 [refactor] - Move the writer into its own module

- [ ] US1/AC1: `tests/web/test_export.py::test_one_row_per_order`
```

All tests of a `[refactor]` slice must pass before and after it. The lane stands at the top of `spec.md` as `**Lane**: small` or `**Lane**: full`.

An extract from `plan.md`, using the fields Spec Kit has in `research.md`:

```markdown
## Decisions

| Decision | Why | Alternatives considered |
|---|---|---|
| Write rows one by one to the response | The current writer already does this, see `src/export/csv.py:12` | Build the whole file in memory: fails for large exports |

## Checked assumptions

| Assumption | What was run | Result |
|---|---|---|
| The database can deliver 100,000 rows without loading all of them | Script reading 100,000 generated rows from a test database | Holds: memory stayed at 60 MB |
```

---

## 6. Runtime View

### 6.1 From idea to approval

```mermaid
sequenceDiagram
    actor D as Developer
    participant C as Claude (skills)
    participant K as spec-critic
    participant G as Gate script
    D->>C: grill "export orders as CSV"
    C->>C: find where the change lands (Explore, code intelligence)
    C->>D: Current behaviour, cited, with proposed preserve scenarios
    loop until no decision is open
        C->>C: look up facts in the code
        C->>D: this round's questions (scope first), each with a recommended answer
        D->>C: decisions
    end
    D->>C: spec
    C->>K: attack this draft
    K-->>C: gaps, ambiguities, untestable scenarios
    C->>D: spec.md, plus what the critic found
    D->>C: plan (full lane)
    C->>C: try out up to three risky assumptions
    C->>D: results, decisions and test boundaries to confirm
    D->>C: answers
    C->>K: check the plan against spec and Clarifications
    K-->>C: unsupported or contradicting decisions
    C->>D: plan.md and tasks.md, plus what the critic found
    D->>G: types approve 007 (hook, before Claude sees it)
    alt open clarification markers or broken citations
        G-->>D: refused, with the list
    else
        G->>G: write approval.json with fingerprints of spec and plan
        G-->>D: approved, next steps are /clear and build 007
    end
```

### 6.2 Why the agent cannot approve its own work

Claude Code raises the event `UserPromptExpansion` when a **user** types a command, before Claude receives it. The approval is written by the hook on that event. The `approve` skill is closed to Claude, and a hook denies shell commands that would start the approval. That Claude does not write `approval.json` or `evidence.jsonl` itself is an instruction (ADR-20). Section 8.4 states what this does not cover.

### 6.3 One TDD slice

```mermaid
sequenceDiagram
    actor D as Developer
    participant C as Claude (build)
    participant G as Gate script
    participant T as Test runner
    C->>D: brief: behaviour, boundary, test to be written
    D->>C: go
    C->>C: write the test
    C->>G: red S1
    G->>T: run the slice's tests
    T-->>G: JUnit XML
    G->>G: not passing, so record red and test file fingerprints
    C->>C: write the production code
    C->>G: green S1
    G->>T: run the same tests
    T-->>G: all pass
    G->>G: fingerprints unchanged, so record green
    C->>C: refactor
    C->>G: break US1/AC1
    G->>T: run the scenario's tests on broken code
    T-->>G: a test fails
    G->>G: restore the code, write the break into tasks.md
    C->>G: done S1
    G->>T: full test suite and linter, breaks again
    C->>D: brief: new behaviour, flow, reason, what could break
```

No hook watches the edits (ADR-20). If the code is written too early, `red` refuses, because the new test already passes.

**New and existing behaviour are tested in separate runs** whenever the new code does not exist yet, that is in `red`, `can-fail` and CI step 4. A test for new behaviour often cannot even be loaded or compiled at that point, and would stop all other tests with it. While the `preserve` tests run, the script therefore puts back the old version of test files that hold only new tests. If both kinds stand in one file that does not compile, `red` refuses, and the tests have to be split into two files.

### 6.4 CI verification

CI does not read `evidence.jsonl` to decide. It works the result out again:

1. The fingerprints in `approval.json` match `spec.md` and, in the full lane, `plan.md`; no clarification marker is left; and every citation in `spec.md`, `plan.md` and `tasks.md` resolves in the old or the new code. Both are accepted because the change may move or remove lines that its own spec cites.
2. Every changed production file belongs to a pull request with an approved spec, or matches an exempt pattern.
3. Every functional requirement (`FR-…`) is covered by a scenario, and every scenario names at least one test in `tasks.md`.
4. **On the old code** (the merge base, with only the pull request's test files added): tests for `new` scenarios do not pass; tests for `preserve` scenarios pass.
5. **On the new code:** all of them pass.
6. The project's linter passes, if one is configured.
7. **Every break in `tasks.md`** still applies, replaces only lines that this change touched, and is noticed by a test of its scenario. Every test of a `new` scenario notices at least one.
8. **No test is gone.** The test files that the change modified or deleted run in their old version on the merge base and in their new version now, with the same command. A test that ran there and is missing or skipped now fails the check, unless `spec.md` lists it under `## Removed tests` with a reason. A changed test file that does not run on the merge base fails as well, unless it is listed there by its path. Without a spec, both follow `missing_spec`. The project can switch this comparison off.
9. If the spec asks for `coverage`: the changed lines that the tests run through, from a Cobertura XML report. It fails only below a floor in the settings. If a name in the report exists in several source folders, the reported lines decide which file is meant; if they do not, these files are only named.

The report also lists changed dependency files, so that the reviewer sees a new library even if it was added through a shell command.

Step 4 is the strongest check in this design. It proves that the tests can detect the missing behaviour, whatever happened on the developer's machine.

### 6.5 When things go wrong

| Situation | Behaviour |
|---|---|
| Test for a `new` scenario passes immediately in `red` | In the first slice: refused. Either the behaviour already exists (mark it `preserve`) or the test checks nothing. In a later slice, an earlier one has probably brought the behaviour; the test must then show with `can-fail` that it can fail. CI still requires it to fail on the old code. |
| Test for a `preserve` scenario still passes while the behaviour is broken | Refused by `can-fail`. The test checks nothing useful and must be improved before the code is changed. |
| `can-fail` is interrupted before it has restored the code | The original files were saved first. Every gate command restores them before doing anything else. |
| Test does not compile or import yet | Accepted as red, but recorded as `error` rather than `failure`, and shown to the reviewer. |
| Test changed after red | The red record becomes invalid. Claude Code asks the developer before such an edit. `red` must then be proven against the code as it was when the slice started. |
| Spec or plan changed after approval | The fingerprint no longer matches, so production edits stop until both are approved again. |
| The build needs a decision that neither spec nor plan covers | The agent stops and asks (8.11). This is an instruction. |
| Gate script crashes | The approval is not recorded and the error is shown. Edits go on. |
| Repository not set up | Hooks exit at once and express no opinion. |

---

## 7. Deployment View

```mermaid
flowchart TB
    subgraph Corp[Company infrastructure]
        MP[(Private marketplace<br/>Git repository)]
        MS[Managed settings]
        subgraph Runner[CI runner]
            V[gate.py verify<br/>pinned version]
        end
    end
    subgraph PC[Developer machine]
        CC[Claude Code 2.1.339 or later]
        PL[Plugin copy]
        PY[Python 3]
        WR[Project working copy]
    end
    MP --> CC
    MS --> CC
    CC --> PL
    PL --> PY
    PL --> WR
    WR -- "pull request" --> Runner
    MP --> V
```

| Stage | Distribution | Strength of the local gates |
|---|---|---|
| **Pilot** | Developers add the private marketplace and install | Can be disabled by the developer |
| **Team** | The project's `.claude/settings.json` names the marketplace and plugin; each developer installs it | Can be disabled by the developer |
| **Company** | Managed settings force-enable the plugin, limit marketplaces (`strictKnownMarketplaces`) and set `requiredMinimumVersion` | Survives a local `disableAllHooks` |

- Even when the plugin is force-enabled, a developer can edit the plugin copy in their home folder. Claude Code's documentation describes deploying the marketplace to an administrator-only folder to make this harder.
- CI uses its own pinned copy of `gate.py` from the marketplace, **never** one from the pull request.
- CI needs only a checkout with the full Git history, Python 3 and the project's own build. The whole check is one command, `gate.py verify`, so it runs in any CI system. The demo project uses GitHub Actions as an example.
- During the pilot, a missing spec is only reported by CI. Blocking comes with the team stage.
- The branch protection of the Git server must require an approval by someone other than the author. The plugin cannot enforce this, and the design relies on it (R-13).
- Releases use semantic versions and a changelog. A change that makes a gate stricter is a major version.

---

## 8. Cross-cutting Concepts

### 8.1 No edit rules

No hook watches the edit tools; Claude Code's normal permissions apply (ADR-20). A skill that is called without the steps before it says what is missing, asks the developer how to go on, and never fills a gap with a silent guess. `build` without an approved spec skips the gate commands and claims no proof.

**Permissions of the skills.** Each skill lists the gate commands it needs, so Claude Code does not ask about them. The approval is in no such list. The permission ends with the turn. `build` therefore asks in Claude Code's question dialog whether to go on after each slice: the dialog does not end the turn, so the permission holds for the next slice. If `ask_in_dialog` is off and Claude asks in its reply, the turn ends and Claude Code asks for these permissions again. If the developer stops, typing `build 007` later renews it and shows the current state.

### 8.2 State lives in files

There is no database and no background process. State is worked out from the spec folder each time, so `/clear`, a crash or a change of laptop loses nothing.

**The build starts in a cleared conversation.** After approval, the developer types `/clear` and then `build 007`. The agent then works from the approved files and not from half-remembered discussion, as Anthropic also recommends once a spec exists. It is a test of the spec as well: if the build lacks something that was only said in the conversation, the agent stops and asks (8.11), and the answer is written down. The plugin recommends `/clear` but cannot enforce it.

**A build reads little and may start again between slices** ([ADR-23](#adr-23-less-reading-and-a-fresh-start-between-slices)). Everything a session has read is sent again with each request. `brief` therefore prints only what one slice needs: its scenarios and requirements, the assumptions, and every decision in `plan.md`, without the rejected alternatives, and in `tasks.md` ([ADR-29](#adr-29-a-slice-gets-what-it-needs-and-knows-where-to-read)). It leaves out the Clarifications, whose results must stand in a scenario, a requirement or an assumption, and says where they are. From the second slice of a conversation on, `build` recommends `/clear` before the next one.

**Which spec is active.** The one that is approved and has unfinished slices. If there are two, `red` refuses and names both. If all slices are done, `red` refuses until a slice is added, for example to fix a finding from `review`. Once a finished spec is in the target branch, it is closed for good: the next change needs a spec of its own, even a small one (ADR-2).

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> Approved: human types approve
    Approved --> Draft: spec.md or plan.md changes
    Approved --> Building: tasks.md covers all scenarios
    state Building {
        [*] --> Ready
        Ready --> Red: red command succeeds
        Red --> Green: same tests pass
        Green --> Done: full suite passes
        Done --> Ready: next slice
    }
    Building --> Draft: spec.md or plan.md changes
    Building --> Reviewed: all slices done
    Reviewed --> [*]: pull request
```

### 8.3 Keeping the human in the picture

The developer needs to understand three things about a change. Writing and reading the code is the agent's job ([ADR-16](#adr-16-the-developer-understands-flow-logic-and-design-the-agent-writes-the-code)).

| Level | Question it answers |
|---|---|
| **Flow** | What happens, in which order, and which parts are involved? |
| **Logic** | Which rules decide the result, including the edge cases and failures? |
| **Design** | Why is it built this way and not another? |

Everything the agent tells the developer is written so that it can be understood without opening a file. `path:line` citations stand at the end, as proof for whoever wants to check.

These are the moments:

| Moment | Mechanism |
|---|---|
| A design task | `design`: the developer proposes first, the agent's view comes last (8.12) |
| Before the first question | "Current behaviour": at most 15 cited lines on where the change lands (8.9) |
| Before the spec | A few questions, the first with a short overview, each with its context. The agent lists what it decided on its own |
| Before approval | "Decided for you": a numbered list of the agent's own decisions with their reasons. The developer can ask about or change each one (8.11) |
| During a slice | The agent stops when it needs a decision that changes the result or is hard to undo |
| Before each slice | A short brief: the behaviour to be added, where it fits in the flow, and how the test will prove it |
| After each slice | What the system now does, how the flow changed, why this way, what could break, and which decisions were added. No code |
| Before the pull request | Questions about the flow, logic and design of the change, written by the agent by fixed rules and answered in the developer's own words (8.14) |
| Coming back after a break | `status` (8.14) |

The pause after each slice is the default (`"pace": "slice"`). Experienced users can set `"pace": "spec"` to pause only at the end. The gates are the same in both.

### 8.4 Security and the limits of the gates

The gates protect against **skipped steps and wishful thinking**, not against a determined person.

| Can be bypassed locally | Covered by |
|---|---|
| Writing code without a spec, or before red | CI; without a spec only if `missing_spec` is `block` |
| Adding a dependency | The CI report lists changed dependency files; the reviewer decides |
| Disabling the plugin or its hooks | CI; force-enabling in managed settings |
| Forging an approval outside Claude Code, or through a second Claude process | Pull request review by a code owner of `specs/` |
| A test that fails on old code for an unrelated reason | `spec-critic` and the human reviewer |

`approval.json` states who approved according to the local Git configuration. This is **attribution, not authentication**. The authenticated approval is the pull request review on the Git server.

The test command comes from `specs/config.json`, so a pull request could change what CI executes. CI must therefore read the configuration from the target branch and run without production secrets.

### 8.5 Testing the plugin itself

| Layer | Method |
|---|---|
| Gate script | Tests written first. They drive the script on a small demo project with real Git and pytest, and once in JavaScript. Breaking the script on purpose shows whether the tests notice |
| Hooks | Recorded event JSON in, expected decision out |
| Skills | `claude plugin eval`: realistic prompts with graders, compared with a run without the plugin. These runs use the model and cost money, so run them for each release rather than each commit. One case is required: a request whose obvious reading rests on a wrong assumption (QS-14). The cases are in `evals/`. The skills need the shell, and this tool runs a shell only inside a working sandbox, so it cannot be used on every machine. |
| Package | `claude plugin validate` |

### 8.6 Writing rules for skills

One skill does one job. Rules the script enforces are not repeated as long prose in skills; the skill only names the command. Long reference material goes into separate files that are loaded when needed. The rule itself stays in the skill, because Claude can forget to read a file, or may not be allowed to; the file holds only the detail. A skill names the file directly, and the file leads to no further one. The plugin lies outside the project, so the skill also needs the permission to read it (`allowed-tools`); a test checks this and the length.

**Language.** The plugin has no language setting: Claude Code's own `language` decides how it talks to the developer. Files are in English, because the gate looks for fixed words such as `User Story` and `[NEEDS CLARIFICATION`, and a translated marker would let an open question pass. Every skill that writes files carries the same short rule, and a test keeps the copies equal. `understanding.md` is the exception: it holds the developer's own words and stays on their computer.

### 8.7 SDD following Spec Kit

A team that knows Spec Kit should recognise the files and the order of work. This table maps its commands to this plugin:

| Spec Kit | This plugin | Difference |
|---|---|---|
| `constitution` | `setup` | Test-first is a fixed principle, not an example |
| `specify` | `grill`, then `spec` | The interview comes before the draft, not after |
| `clarify`, `checklist` | `grill`, `spec-critic` | No limit on the number of questions |
| `plan`, `tasks` | `plan` | One skill, two files. Technical decisions go into `plan.md` instead of a separate `research.md` |
| `analyze` | Gate script and `spec-critic` | Coverage is checked by the script, judgment by the critic |
| `implement` | `build` | One slice at a time, with enforced red and green |
| `converge` | `review` | Reports gaps and bugs; does not add tasks by itself |

**Five deliberate deviations.** Spec Kit's defaults aim at fast progress; the goals here are understanding and evidence.

| Topic | Spec Kit 1.5.2.dev0 | This plugin | Reason |
|---|---|---|---|
| Gaps in the request | `specify` tells the agent to "make informed guesses", with at most 3 clarification markers. `clarify` asks at most 5 questions. | No silent guesses. An assumption counts only when the developer has confirmed it. | FR-1 |
| Tests | Optional, unless the spec or the user asks for them | Always, for every scenario | FR-3 |
| Task structure | Within a story: tests, models, services, endpoints | Thin slices through all layers, each with its own test | Each step can be shown and explained |
| Approval | Its workflow engine has an approve/reject gate, which applies to runs of that engine | One approval after the plan, tied to the exact content of `spec.md` and `plan.md`; the gate commands refuse without it | FR-2 |
| Current code in the spec | The spec says what and why, not how; technical context belongs in `plan.md` | `spec.md` starts with a short, cited "Current behaviour" section | The developer decides with the real code in view, before the plan exists, and the section is approved with the spec |

**Keeping specs short.** Sections that do not apply are removed, not filled with "N/A"; this is also Spec Kit's own rule. A Clarification takes one line, at most two. `spec` proposes to split a change of more than about 12 scenarios. `spec-critic` reports text that carries no decision.

### 8.8 Facts, guesses and citations

The developer must be able to see what the agent checked and what it guessed. Anthropic's guidance offers three mechanisms for this, and the plugin uses them instead of a label on every sentence (ADR-10).

| Kind of statement | Required form | Checked by |
|---|---|---|
| "It works", "the tests pass", "done" | The command and its output, or the gate's record in `evidence.jsonl` | Gate script; CI repeats it |
| A fact about the code, a tool or a document | A **citation**: a repository path with a line number in backticks, such as `src/orders/repo.py:58` or `src/orders/repo.py:58-64`, or a link | `gate.py cites` |
| Something that cannot be checked now | `[NEEDS CLARIFICATION: question]` until the developer answers it in `grill`, then a plain line under Assumptions ending in "(confirmed by the developer)" | `record-approval` refuses while a marker is open |

Rules:

- **No source, no claim.** In an artifact, a statement that has neither a citation nor an assumption marker is removed. Skills tell the agent that "not known" is an acceptable answer.
- **Artifacts only.** Citations are required in `design.md`, `spec.md`, `plan.md`, `tasks.md` and `summary.md`. Chat stays free-form, though the briefs after each slice (8.3) end with the places that changed.
- **Only `path:line` counts as a citation.** A path without a line number is an ordinary mention and is not checked; a file the change will create is written that way. In `sdlc-harness`, a check over every path mentioned in plans flagged 6 of 40 paths, all of them correct text. Requiring the line number keeps false alarms out of a check that blocks.
- **What the script proves.** `cites` checks that the file exists and that the lines are within it. It cannot check that the line says what the claim says; that remains the job of `spec-critic` and the human reader.

### 8.9 Understanding the code before changing it

Claude does not need a map of the repository: it reads the code itself, and Anthropic advises against describing architecture and file layout in `CLAUDE.md` for that reason. The developer does need one, limited to the area the change touches. So `grill` tells them in its first question how it works today, and writes the "Current behaviour" section of `spec.md` if there is a spec.

| Content | Form |
|---|---|
| Where the change lands: entry point and the files likely to change | One line each, with `path:line` |
| How the flow goes today | A few lines, cited |
| Tests that already cover this area | Cited, and proposed as `[preserve]` scenarios |
| What could not be found | `[NEEDS CLARIFICATION]` markers |

- **Length.** At most 15 lines, 5 in the small lane. `spec-critic` reports a longer section.
- **Finding the code.** Claude uses the built-in Explore helper for wide searches, and a code intelligence plugin (a language server) where one is installed. The plugin makes citations exact and saves file reads. `setup` recommends one but does not require it, because it needs the language server program on every machine.
- **Preserve scenarios.** The developer confirms or drops each proposed `[preserve]` scenario during grilling. Confirmed ones are proven by CI on the old and the new code (6.4).
- **Nothing lasting.** The section belongs to its spec and is frozen with it (ADR-2). There is no separate map to keep up to date.

### 8.10 Memory between changes

In v1, memory stays on the developer's machine and is never committed, apart from the shared documents of 8.19. Claude Code already provides it, so the plugin adds nothing of its own.

| Knowledge | Where it lives | Written by |
|---|---|---|
| Answers given during grilling | `spec.md`, `## Clarifications`, one line "Q: … → A: …" per answer, in Spec Kit's format. This is part of the spec and is committed with it | `grill`, at the moment of the answer |
| Decisions that outlive one change | Auto memory (`project` type) | Claude, or the developer saying "remember …" |
| Lessons: a mistake Claude should not repeat | `CLAUDE.local.md` (in `.gitignore`), following Anthropic's rule to add a line when Claude makes the same mistake twice. A rule with no exceptions becomes a test or a hook instead | The developer, or Claude when asked |
| Personal preferences | Auto memory (`user`, `feedback` types) | Claude |
| Decisions that everyone on the project needs, if it uses shared documents | `docs/decisions/`, committed (8.19) | `diagram`, once the developer or a source has decided |

- **Read before asking.** Before a question, `grill` checks the Clarifications of earlier specs and local memory. If the question was already answered, it shows that answer with its source and asks whether it still holds.
- **Visible.** The developer reads and edits all of it with `/memory`.
- **Limits.** Claude decides what goes into auto memory, and it can be turned off (it is off by default in self-hosted environments and background sessions, and a company can disable it). Memory is lost with the machine and is invisible to colleagues. Specs cannot cite it, because the `cites` check and CI only see the repository.

### 8.11 Who decides what

The developer decides what matters and sees everything else. A question has to earn its place ([ADR-22](#adr-22-few-questions-and-an-end-to-reviews)):

- its answer changes what the user gets, or is hard to undo, **and** the developer could reasonably choose differently
- a choice that loses data, money, security or privacy when it is wrong is always a question
- how many questions that makes, in how many rounds, is up to Claude
- the agent decides the rest, marks it "(decided for the developer)" in `spec.md` or `plan.md`, and shows those the developer would notice or that are hard to undo, at most seven, before the approval. The others stand in the files

| Point | Rule | Recorded in |
|---|---|---|
| **Scope** | The first round of grilling always settles the frame in one question: what is out of scope, the smallest change or a fuller version, the lane, what must stay, the optional checks | `spec.md`, Assumptions, where Spec Kit also keeps scope limits |
| **Plan** | Every technical choice is listed with its reason and the alternatives. The agent decides, and asks only what is worth a question. `spec-critic` then looks for decisions that the spec does not support or that contradict a Clarification | `plan.md`, Decisions |
| **Build** | If a missing decision changes what the user gets or what was agreed, or is hard to undo, the agent stops and asks. It takes the others itself and names them after the slice | `tasks.md`, under the slice |

- **An open question blocks the approval.** Before `grill`, `spec` or `plan` asks something, it writes the question into `spec.md` as a clarification marker; the answer replaces it. In the first trial, a plan could be approved while three questions were still unanswered.
- **When the answer changes the agreement.** If a decision during the build changes the spec or the plan, that file is edited, its fingerprint no longer matches, and the developer approves again. Anything smaller is only recorded.
- **Why `tasks.md` is not fingerprinted.** It changes during the build: the gate ticks off finished slices and decisions are added. The ticks are only for readers; whether a slice is done follows from the recorded evidence.
- **Small lane.** There is no `plan.md`. The approval covers `spec.md`, and a technical choice worth recording goes into its Clarifications.
- **How the questions are asked.** One text for the whole session says it, not the skills ([ADR-26](#adr-26-one-place-says-how-claude-asks)): through Claude Code's question dialog (the AskUserQuestion tool), and as plain text where the tool is missing, such as in `claude -p`. The answers come back one per question, so none is mixed up or left out, and the turn goes on without a new message. Wording, options, number and rounds are up to Claude; the tool's own description already asks for questions that stand on their own, with the recommendation first.
- **What a skill says about questions:** where one is due, what earns one, and what is special about its own. `design` recommends nothing before the developer has proposed, `explain` does not mark the right answer, and `grill`, `spec` and `plan` write a question down before they ask it.
- **Learning.** The first question carries a short overview: today, the change, the difficult part, what is left out and what stays. It stands inside the dialog, because Claude Code often drops text written just before a tool call: in 18 saved sessions, 103 of 113 dialogs had fewer than 25 words before them. In the full lane, the agent asks the decisions that teach most about the system without a recommendation, and gives its own view in the closing summary. `explain` checks the understanding at the end.
- **Eight areas.** `grill` keeps for each area whether it is open, clear or not relevant, and what that rests on. After every round it holds the answers against these reasons ([ADR-27](#adr-27-the-interview-follows-eight-areas-and-needs-no-file)).
- **What is enforced.** Nothing here: stopping to ask is an instruction (ADR-20).

### 8.12 Design tasks

`design` is for the situation where a developer is asked to design something inside a system that senior engineers built. Its direction is the opposite of grilling: the developer proposes first, and the agent's recommendation comes last.

| Step | What happens |
|---|---|
| 1. Understand the existing design | For one to three decisions in the area, the agent states the problem without the solution and adds one constraint at a time. After two failed attempts, or when the developer gets there, it shows the real design and where it lives. |
| 2. Design | The developer proposes a solution, by choosing from options that give nothing away or by describing their own. The agent tests it with one constraint at a time, and gives its own recommendation only at the end. |
| 3. Prepare for the senior | The agent drafts a question for each reason it could not find, and lists the objections the design is likely to meet. |

**A reason needs a source.** Code and history can suggest why something was built, but only its author knows the real reason: an outage, a deadline, a customer contract. `design` looks in comments, design documents and the local Git history. It then records one of three things: the reason with its citation (or commit), the senior's answer "(confirmed by the senior)", or "not known" together with a question. A plausible explanation is offered only inside that question, as a guess to confirm or correct.

**Result.** `design.md` in the spec folder: the problem, the existing design and its reasons, the options, the choice and why, open questions. It records results, not how the developer got there, because it is meant for a design review. The task may end there.

**If the design is built,** `grill` reads `design.md` and does not ask again about what it settles. An open question to the senior becomes a clarification marker, and so blocks approval, only if the answer could change what is built.

**Starting and leaving.** `design` is typed by the developer and is not a lasting mode. `/clear` or a new session returns to normal work.

### 8.13 Shared standards

Most projects already have standards. The plugin finds and uses them; it does not bring a rule system of its own. The few general rules `build` follows where the project says nothing are in 8.17.

| Kind of rule | Where it lives | Applied by |
|---|---|---|
| A few principles that always hold, such as "test first" | `constitution.md`, three to seven entries | `plan` checks against it. Claude sees it in every session through an import in `CLAUDE.md` |
| Project conventions | The existing `CLAUDE.md`; `.claude/rules/` for rules that concern certain files only | Claude Code loads them; `/code-review` checks `CLAUDE.md` |
| Mechanical rules: formatting, naming, forbidden imports | The project's linter | `done` and CI |
| Rules that apply only to reviews | `REVIEW.md`, if the project has one | `/code-review` |

- **One place for each rule.** `setup` lists what it found and copies nothing. Copies drift apart, and Claude may follow either one when two rules conflict.
- **`setup` asks before touching `CLAUDE.md`.** It shows the single import line, `@.specify/memory/constitution.md`, and adds it only if the developer agrees, because the file belongs to the team.
- **Every principle has a reason.** The reason tells a reader when an exception is fair. If nobody knows it, the entry says "not known" and `setup` drafts a question for a senior, as in `design` (8.12).

```markdown
### II. Exports never run inside a web request

**Why:** Large exports exceeded the request time limit. (confirmed by the senior)
```

### 8.14 Explaining and checking understanding

Explaining on request needs nothing new: the developer can ask Claude to explain something simply or to draw it, and `/btw` answers a side question without adding to the conversation. The plugin adds only what is missing.

**Questions in `explain`.** The agent writes them for each change. There is no formal standard for this, so the rules come from three established sources.

| Source | Rule taken from it |
|---|---|
| **Questions about Learners' Code** (Lehtinen, Santos and Sorva, 2021) | Every question is about the developer's own change. No general programming questions. Unlike the original method, the question describes behaviour and does not quote code; the citation belongs to the expected answer |
| **Block Model** (Schulte, 2008) | It divides program understanding by scope (single element, block, relation between blocks, whole) and by dimension (text, execution, purpose). Questions come from *execution* and *purpose*, at the scope of *relations* and the *whole*. Single elements, blocks and the text itself are left out, because they are about code |
| **Bloom's revised taxonomy** (Krathwohl, 2002) | The design question is at the level *evaluate*: judge a decision of this change against its alternative. The two methods above cover what code does and what it is for, not why this design was chosen |

| Lane | Questions |
|---|---|
| Full | All three kinds: flow (execution), logic (the rules and the purpose they serve), design (evaluation) |
| Small | Begins with the kind that carries the most risk |

How many questions that takes is up to Claude: it stops when the answers show that the developer understands the change.

No question needs knowledge of a file, a function name or the programming language.

Example questions for the order export:

- *Flow:* "The export sends rows while it is still reading them. What does the user receive if the database connection fails after row 5,000?"
- *Logic:* "A date range contains no orders. What does the user get, and why is it not an error message?"
- *Design:* "We rejected building the file in memory. When would that have been the better choice?"

Before asking, the agent writes down the expected answer with its citations, so that it corrects against the code and not against its impression. It asks one question at a time, as multiple choice in the question dialog: the right answer and wrong ones, each a misunderstanding someone could really have after reading the spec, in no fixed order. The developer can also answer in their own words. It does not repeat what a slice brief already said. Wrong answers are corrected in the conversation and not recorded.

**The result stays private.** `understanding.md` holds the developer's final explanation, in their own words or as the description they chose and had corrected. `specs/.gitignore` keeps it out of Git.

**`status`.** Claude Code's `/recap` covers the current session in at most 400 characters. `status` works from the files instead, so it also helps after `/clear`, after a week, or when a colleague takes over the branch. It runs `gate.py status` and adds a short summary of the spec, the decisions and the open points.

**Diagram in the plan.** When three or more parts interact, `plan.md` contains one small diagram of the situation before and after. Otherwise a sentence is clearer.

**Diagrams follow the C4 model.** `analyse`, `design` and `plan` carry the same short rule: Mermaid's C4 syntax, one level per diagram, with name, technology and description for each element and a labelled relation. The levels match arc42's context, building block and deployment views. Mermaid calls its C4 syntax experimental, so the look may change. Claude Code shows Mermaid only as source, so the plugin draws it in the terminal (`hooks/diagram.tsx`). What it cannot draw stays as source.

### 8.15 Proof that a change works

**Tests are the proof.** No step requires starting the application. Many changes have nothing to start, such as a library, a scheduled job or a refactoring, and a run shows only the few cases someone tries (ADR-17). So the weight lies on the tests:

| What makes the tests trustworthy | Where |
|---|---|
| Every test comes from a scenario the developer approved | `tasks.md`, CI step 3 |
| The expected value comes from the spec, not from the code | `plan`, `spec-critic` |
| Tests use the boundary agreed in the plan, as close to the user as is practical | `plan` |
| A test for new behaviour has failed on the old code | `red`, CI step 4 |
| A test for existing behaviour has failed while that behaviour was broken on purpose | `can-fail` |
| The full suite passes after each slice, again in `review`, and in CI | `done`, `review`, CI step 5 |

`review` shows the result per scenario and in the scenario's own words, so the developer sees which *behaviour* is proven. A bare number of passed tests does not tell them that.

**Tests for existing behaviour must be able to fail.** A test for a `preserve` scenario passes before and after the change, so nothing shows that it would notice a mistake. Therefore, once per `preserve` scenario and before the code is changed:

1. The agent names one small change that breaks the behaviour: a file, a text that occurs exactly once in it, and the text to put there. It does not edit the code itself.
2. `gate.py can-fail` saves the file, makes the change and runs the tests of the scenario.
3. A test must report a *failure*. An *error* does not count, because code that no longer compiles would make any test look good.
4. The script restores the files, compares their fingerprints, runs the tests again, which must pass, and records the result.

The agent could choose a break that is too obvious, so the brief says in plain words what was broken. CI does not repeat this check.

**Tests for new behaviour must be able to fail as well.** Such a test fails on the old code, but perhaps only because a function does not exist there. A test that calls the function and checks nothing would pass every other step. Therefore, after green, `gate.py break` breaks the *new* code, and each test of a `new` scenario must notice at least one break.

- Only lines that this change touched may be replaced, or those next to a deletion. For a deleted file, or a change without a changed line such as the file mode, the old version is brought back.
- What the change touched is measured from the merge base; for work directly on the target branch, from the state at the first `red` of the spec.
- The tests must pass again on the restored code. A test that fails anyway proves nothing about the break.
- A break whose scenario was dropped, or is `preserve` now, is refused until its line is deleted from `tasks.md`.
- The gate writes each break into `tasks.md`, as file, old text and new text. CI reads only that and works the result out again.
- `done` repeats the breaks of its slice, and those whose code file or test files changed since they were last noticed. `verify` repeats all.
- Limit: a break that makes the code crash is noticed even by a test without a check. The brief asks for a wrong result instead, and `review` lists every break for the developer.

**Throwaway checks before the plan.** In the full lane, `plan` tries out at most three assumptions on which the plan depends and which could be wrong. The code for it lives in a temporary folder outside the repository, never touches production systems or data, and is deleted afterwards. `plan.md` keeps what was run and the result. If an assumption fails, the plan changes before the developer sees it, or the question goes back to them.

**Findings.** `review` explains each finding as behaviour, for example "if two users export at once, one of them gets an empty file". The developer chooses:

- **Fix.** The fix runs as a slice of its own. If behaviour is wrong, a failing test comes first. If the fix does not change behaviour, the existing tests must pass before and after, as for `preserve`. If the spec itself was wrong, it is changed and approved again.
- **Accept.** The finding and the reason are written into `tasks.md` at once, under `## Accepted findings`, and later into `summary.md`. The next review starts in a new conversation and knows only what is in the files.

Only serious findings are questions: a user, an operator or data would be harmed, something agreed is missing, or a rule of the project is broken. At most five minor ones are listed and count as accepted unless the developer objects.

**Reviews end** ([ADR-22](#adr-22-few-questions-and-an-end-to-reviews)). All fixes of a review go into one slice, "Findings of review n", which names the reviewed commit. The next review covers only what changed since then. A serious mistake is searched for everywhere before it is reported, so that the next review does not find its next place. If the third review still has a serious finding, `review` asks whether to rethink the approach instead of repairing further.

`review` starts from a committed state. It then runs the same `verify` as CI, so a pull request holds no surprises.

This is an instruction, not a gate. The reviewer sees every accepted finding.

**Summary for the reviewer.** `summary.md` fits on one page: what changed and why, each scenario with its test result, the decisions made, accepted findings with reasons, and changed dependencies. It is assembled from the other files, so the developer writes nothing extra. The agent drafts it; the developer decides when the pull request is opened.

### 8.16 What a project brings itself

The plugin supplies the method. Everything specific comes from the project and is agreed once in `setup`:

| Topic | Where it is set | What the plugin assumes |
|---|---|---|
| Language and build | Not needed | Nothing |
| Tests | Test command and file patterns in `specs/config.json` | The result can be written as JUnit XML, a format that test tools of many languages support directly or through an add-on |
| Code style | Linter command in `specs/config.json`, rules in `CLAUDE.md` (8.13) | Nothing about style; the linter is optional. Five general rules on how to write code (8.17) |
| CI and Git server | The project calls `gate.py verify` from its own pipeline | A command line and the full Git history |
| Industry standards and regulation | Principles in `constitution.md`, each with its reason | Nothing |

`setup` asks one open question about standards: "Are there rules this project must follow, from a customer, an authority or your company?" If the developer does not know, it notes this as a question for the tech lead and goes on. It does not suggest a standard.

**What this does not give.** Writing a standard's rules into the constitution makes the agent follow them as instructions. It does not replace what some standards demand in addition, such as independent verification, assessment of the tools used, or keeping records for years.

**Keeping it general.** Skills and `gate.py` contain no names of languages, test tools or CI systems. `setup` may recognise common ones in order to suggest values. The examples in this document use Python only for illustration.

### 8.17 How `build` writes code

What the spec and the plan decided comes first, then the project's own rules and style, then five rules that hold in every language. If a decision contradicts one of the first two, `build` asks.

| Rule | Prevents | After |
|---|---|---|
| What others depend on keeps working | Breaking users nobody thought of; a release that cannot be taken back | Hyrum's Law (*Software Engineering at Google*), Amazon on rollback safety, Parallel Change |
| Never leave out checks of outside input, protection against data loss, security, accessibility | "Simple" code that is only incomplete | ponytail |
| Reuse before you write | A second helper for something the project already has | Google's Go style guide ("least mechanism"), ponytail |
| Clear beats short, and nothing for later | Dense one-liners; options and wrappers nobody needs | Google's Go style guide and code review guide, Anthropic's `code-simplifier` |
| Stay inside the change; restructuring is a slice of its own | Changes too mixed to review | Google's guide on small changes |

**Compatibility has a file of its own,** `references/compatibility.md`, because most changes do not need it. `plan` and `build` read it when a public interface, stored data or messages between services change. `build` needs the rule too: a change in the small lane has no plan.

**What this does not give.** These are instructions, not gates: no script can show that code is clear or a release can be taken back. A search finds users in this repository only. Tests run one version at a time and do not show that two versions work side by side.

### 8.18 Reviews without a spec, and security

**Two kinds of review.** `review` compares a change with its approved spec and repeats the proofs. For a pull request, a branch, files or a topic without a spec there is nothing to compare with, so a general review explains the code, looks for problems and lists what it did not check. Its steps are in `references/general-review.md`. Both kinds trace the impact, go through the eight areas and recommend whether to merge ([ADR-30](#adr-30-a-review-starts-with-what-the-change-does-to-the-system)).

| | With a spec | Without a spec |
|---|---|---|
| Says | What is proven, and what was found | What the code does, and what was found. Never "proven" |
| Repeats the gate's checks | Yes | No |
| `spec-critic` compares with | The spec and the plan | A review brief, put together from sources other than the diff |
| Bugs, security, the agent's own reading | Yes | Yes |
| Writes | `tasks.md`, `summary.md` | Nothing |
| Serious findings | One question each | Listed |

A pull request is not checked out, and its code is not run, unless the developer agrees: its files can hold settings and hooks that Claude Code runs.

**Security.** Both kinds check security if the code handles outside input, login or permissions, secrets, stored data, or commands and paths built from data, or adds a dependency. For the current branch, the built-in `/security-review` does it. It needs a remote, and outside auto mode Claude Code asks before it starts. In all other cases the agent looks itself and says so. Known vulnerabilities in dependencies are not looked up; that needs a scanner, which the project chooses (8.16).

### 8.19 Shared documents of a project

`diagram` writes documents for two readers: everyone on the project, who needs one picture of the system, and Claude, which builds from the words beside it. It also works before any code exists ([ADR-25](#adr-25-shared-documents-one-diagram-at-a-time)).

| Kind | When | What stands beside it |
|---|---|---|
| `context`, `container`, `data` | Once per system | Which part owns which data; numbered rules |
| `flow` | Three to five main flows | What happens when a step fails; an example with real values |
| `sequence` | A flow passes through three or more parts, and their order matters | It is part of the flow's file |
| `state` | Something has stages with rules of their own | A table of the allowed changes |

- **The level of detail has one test:** if somebody chose differently here, would the result be wrong? Behaviour, limits, ownership and decisions pass it. Classes, functions, files and columns do not: they change without anyone outside noticing, and Claude finds them in the code.
- **A gap stays visible.** What no source says is an open question with a proposal, never drawn as settled. The skill does not say when to ask: how the plugin talks with the developer will be settled for all skills in one place.
- **They take effect through the path.** `grill` and `plan` read their rules, an example can become a scenario, and `build` gets what it needs from the spec and the plan, as before.
- **Against going stale:** little detail; `plan` lists a correction as a decision; `review` reports a rule the code breaks and a statement the change made wrong. No gate checks this.
- **The project's own documents come first.** If it already has an architecture document or decision records, `diagram` works there.

---

## 9. Architecture Decisions

All decisions have status **proposed**. After agreement, move each to its own file in `docs/adr/` of this plugin's repository.

### ADR-1: Instructions guide, a script decides

- **Context:** Models do not follow instructions every time (TC-1).
- **Decision:** Skills handle judgment. Every rule that must hold is code in `gate.py`, called by the skills, the approval hooks and CI. Since ADR-20 no hook blocks edits.
- **Alternatives:** Skills only (simple, but nothing is guaranteed); a model acting as judge inside the hook (flexible, but slow, costly and not repeatable).
- **Consequences:** Predictable and testable. Rules that need judgment cannot be enforced this way and stay advisory.

### ADR-2: One spec per change, frozen at merge

- **Context:** Specs that claim to describe the current system drift away from the code unless someone maintains them.
- **Decision:** A spec describes one change. After merge it is a historical record. Current behaviour is documented by the tests and by the specs of earlier changes.
- **Relation to the reference:** Spec Kit leaves this choice to the team and describes four models. This one is its "flow-forward" model, which it recommends when auditability and traceability matter.
- **Alternatives:** Spec Kit's "living spec", kept up to date as the contract; a permanent master spec updated by each change, as in OpenSpec; the spec as the only source, with code generated from it.
- **Consequences:** No merge conflicts and no upkeep. The price is that there is no single document describing the whole system, and related decisions are spread over several folders. A new spec therefore links to the one it replaces. Since ADR-25 a project can keep such a document, at a higher level than a spec.

### ADR-3: Build in the main session, one slice at a time

- **Context:** Parallel subagents can be faster, but the developer sees only their summaries.
- **Decision:** Code is written in the main session. Subagents are used for lookup and review only.
- **Alternatives:** One subagent per slice, as in Superpowers and Matt Pocock's `implement-spec`.
- **Consequences:** Slower and uses more context on large work. This follows directly from quality goal 1. Slices must stay small.

### ADR-4: CI re-proves red against the old code

- **Context:** Local records can be missing, stale or forged.
- **Decision:** CI runs the new tests against the merge base and requires them not to pass.
- **Alternatives:** Trust `evidence.jsonl`; check commit order (easily broken by squashing or rebasing); mutation testing (stronger, but much slower).
- **Consequences:** Robust and independent of developer machines. The script puts the old code back for one run and then restores the new one, so one checkout is enough. In compiled languages, a test that does not compile on the old code counts as "not passing", which is weaker evidence.

### ADR-5: One Python program, standard library only

- **Context:** The same code must run on laptops and in CI without downloads (OC-4).
- **Decision:** A single Python 3 program with no third-party packages, in two files of at most 1,000 lines: `gate.py` with the commands, the hooks and the reading of specs, and `proof.py` with everything that runs tests or replaces code. `gate.py` builds on `proof.py`, never the other way round. Configuration is JSON, which the standard library can read.
- **Alternatives:** Node.js (equally plausible where it is installed); a compiled binary (no runtime needed, but harder to read, sign and adapt); shell scripts (poor on Windows).
- **Consequences:** Easy to audit. Python must be present on every machine ([Q3](#113-open-questions)).

### ADR-6: Two lanes

- **Context:** A full process on a small fix teaches people to avoid the process.
- **Decision:** The agent proposes a lane and the developer decides.

| | Small | Full |
|---|---|---|
| Use for | Bug fix, up to 3 scenarios, no interface change | Everything else |
| Spec | One story with its scenarios | All sections that apply |
| Plan | One slice, no separate step | Slices and technical decisions agreed with the developer |
| Approval covers | `spec.md` | `spec.md` and `plan.md` |
| Red/green, CI | **Same** | **Same** |

- **Consequences:** Less overhead, but someone can pick the small lane to save effort. The lane is written in the spec, so the reviewer sees it.

### ADR-7: The quiz at the end advises and does not block

- **Context:** FR-5 asks for real understanding. A script cannot judge that, and a mandatory quiz invites copied answers.
- **Decision:** The agent writes the questions for each change, following the rules in 8.14. Nothing is blocked. Only the developer's final explanation is kept, on their own machine.
- **Alternatives:**
  - *Block until passed.* Invites copied answers.
  - *The same fixed questions for every change.* Simple, but soon answered from habit.
  - *Commit questions, answers and corrections for the reviewer.* People answer less honestly when their mistakes are on display.
  - *No quiz.* Grilling checks only the plan, not the result.
- **Consequences:** Depends on team culture. The reviewer does not see whether the quiz was done and has to ask the author (QS-1). Collect experience in the pilot before making it stricter.

### ADR-8: Spec Kit is the reference format, not a dependency

- **Context:** Spec Kit has the most stars of the dedicated SDD projects on GitHub (about 156,000 on 2026-12-17), is backed by GitHub, and is MIT-licensed. Its format is worth following. The question is whether to also run on its software.
- **Decision:** Use its file names, locations, sections and IDs, adapted under MIT with its notice. Do not require its command-line tool.
- **Alternatives:**
  - *Install Spec Kit and customise it through its presets and extensions.* Brings updates and a community. But it needs Python 3.11 and ten further packages (against OC-4). It installs its skills into the project's `.claude/skills/`, which a company that locks skills to plugins would block. We would also have to override the behaviours listed in 8.7.
  - *Our own format.* Full freedom, but nobody knows it and nothing else can read it.
- **Consequences:** Existing Spec Kit users feel at home, and moving to or from Spec Kit stays realistic. We follow upstream changes by hand. Compatibility is a design aim and **has not been tested**.

### ADR-9: Build a small plugin instead of adopting an existing one

- **Context:** `addyosmani/agent-skills` (about 125,000 stars, MIT) already offers interviewing, specs, small slices, TDD and review as a Claude Code plugin. Building something similar needs a reason.
- **Comparison** (version 0.6.19, from its source):

| Need | agent-skills | Gap |
|---|---|---|
| Grill (FR-1) | `interview-me`, one question at a time | None worth building for |
| Spec first (FR-2) | Human reviews each phase, by instruction | Approval is not recorded or tied to the content |
| Test first (FR-3) | Red and green, by instruction | The plugin registers no hooks, and we found no recorded red run |
| Weakened tests | A reference script compares quality rules and tests in a diff | Must be set up per project; does not show that a test failed first |
| Explain (FR-5) | None found | Missing |
| CI proof (FR-6) | None found | Missing |

- **Decision:** Build, but only what is missing. **The gate script and CI check come first**, because none of the projects we read enforces that a test failed before the code was written. (`sdlc-harness` does block in CI, but on other evidence.) The skills stay thin and adapt proven MIT text instead of starting from nothing.
- **Alternatives:** Use `agent-skills` unchanged and accept that nothing is enforced; or combine it with a plugin that contains only the gates. The second is the cheapest route. It is the fallback if maintaining our own skills proves too costly. Its drawbacks are 26 skills to understand, a different spec format, and an autonomous mode that works against quality goal 1.
- **Consequences:** We own the maintenance. The pilot team should use `agent-skills` for a few real tasks first, so that this decision rests on experience and not only on reading source code.

### ADR-10: Evidence and citations instead of claim labels

- **Context:** To understand the agent's work, the developer must know which statements were checked. `sdlc-harness` marks each claim with one of four evidence types (checked, inferred, from training, assumed); apart from one script, the labels are instructions. Anthropic's guidance has no such labels. It recommends asking for the command and its output, a source for every claim with unsupported claims withdrawn, allowing "I don't know", and scripts or hooks for checks that have no exceptions.
- **Decision:** No claim labels. Evidence for results, citations for facts, and one marker for open assumptions (8.8). The gate refuses approval while a marker is open or a citation does not resolve.
- **Alternatives:**
  - *The four labels.* A label is the agent vouching for itself; a citation is something the reader can open. Labels add reading load and are mostly unenforceable.
  - *No rule.* Guesses and facts read alike, which is the failure FR-5 is meant to prevent.
- **Consequences:** Every claim in an artifact can be checked by its reader. The difference between training knowledge and an unchecked guess is lost; both must either cite a source or be stated as an assumption. Whether this helps is measured by an evaluation against a run without the plugin (QS-14), not assumed.

### ADR-11: A short orientation per change instead of a code map

- **Context:** `sdlc-harness` builds a code map before planning (layers, key files, flows, boundaries, open unknowns) and can keep a lasting, measured map with a drift check. Such a map serves two readers, the agent and the human. Anthropic's best practices say Claude reads the repository itself and list describing the architecture for it as advice to drop; the built-in Explore helper and code intelligence plugins cover finding code.
- **Decision:** No code map. Each spec starts with a "Current behaviour" section of at most 15 cited lines, written for the developer (8.9).
- **Alternatives:**
  - *A lasting map in the repository.* It goes stale and needs a drift check, and it duplicates what Claude finds on its own.
  - *A map per change in a separate file.* One more file to read, and not covered by the approval.
  - *The orientation in `plan.md`, where Spec Kit puts technical context.* Too late: the plan comes after the developer's decisions.
- **Consequences:** The developer sees the real code before deciding, and every line can be checked. There is no overview of the whole repository; a developer new to it must still read it, unless the project has the shared documents of ADR-25. The spec deviates from Spec Kit by including how the code works today (8.7).

### ADR-12: v1 keeps memory local and leaves it to Claude Code

- **Context:** `sdlc-harness` keeps decisions, terms, lessons and deferred work in separate registers written by scripts, with reminder hooks and a skill that proposes entries for approval. `mattpocock/skills` keeps `GLOSSARY.md` and ADR files in the repository. For now, the developer wants memory only on their own machine, not shared or committed. Claude Code provides auto memory and `CLAUDE.local.md` for exactly that.
- **Decision:** The plugin adds no memory layer. Decisions and preferences go to auto memory, lessons to `CLAUDE.local.md`. Spec folders, including their `## Clarifications`, are still committed, because CI needs them (FR-6).
- **Alternatives:**
  - *Registers as in the harness.* Several scripts and hooks for something Claude Code already does locally.
  - *`GLOSSARY.md` and ADRs in the repository.* Shared and reviewable, but committed, which is not wanted yet.
- **Consequences:** Nothing extra to build or maintain. Knowledge between changes is personal, depends on auto memory being enabled, and cannot be reviewed by a code owner. Shared team memory is postponed (11.2). If it is added, the files and the three tests for an ADR from `mattpocock/skills` are the starting point. ADR-25 adds decision records for projects that want them; lessons, terms and preferences stay local.

### ADR-13: One approval, after the plan

- **Context:** Up to draft 0.5 the human approved the spec and nothing approved the plan, although the plan holds most technical decisions. `sdlc-harness` has the human approve the plan, tied to its content. Spec Kit has no such approval in its commands.
- **Decision:** One approval after the plan, covering the exact content of `spec.md` and `plan.md`.
- **Alternatives:**
  - *Two approvals, spec then plan.* Catches a wrong spec earlier, but doubles the approvals and so feeds the top risk, approval fatigue (R-1).
  - *Spec only, as before.* The plan's decisions stay unseen.
  - *Claude Code's plan mode.* Has a built-in approval prompt, but leaves no record tied to the content that CI could check.
- **Consequences:** The developer sees what and how together before any code exists. A wrong spec can cost one round of planning; `spec-critic` reviews the spec before that to limit it.

### ADR-14: `design` is a separate command

- **Context:** The developer wants to understand why senior engineers build the system as they do, not only follow their instructions. `grill` gives a recommended answer with each question, which is fast but lets the developer agree without thinking. `rederive` (MIT) teaches the reasons by having the developer invent the design. Claude Code's Explanatory and Learning styles cover code that Claude is writing now, not decisions others made earlier.
- **Decision:** A typed command of its own, adapted from the method of `rederive`. `grill` stays as it is and only suggests `design` in one line when a decision is hard to reverse.
- **Alternatives:**
  - *Build it into `grill`.* The two have opposite aims; everyday changes would slow down.
  - *Install `rederive` next to the plugin.* It works on a whole repository, never shows the answer, and does not prepare questions for the author. It also ends with a ready-made post on X naming the project and can publish sketches as an artifact, which does not suit company code.
- **Consequences:** The developer has to remember to use it, which the hint in `grill` softens. Sessions take longer, which is the point. `rederive`'s notice must be kept if its text is adapted.

### ADR-15: Use existing standards and the built-in code review

- **Context:** `sdlc-harness` ships 145 review rules with scope, severity and a reason. Only 2 of them have an automatic detector; a model judges the rest. Claude Code already loads `CLAUDE.md` and path-scoped rules, and its `/code-review` finds bugs and checks `CLAUDE.md`. Up to draft 0.6, `review` had an agent for standards but nothing that looked for ordinary bugs.
- **Decision:** No rule system. Use the project's own files, require a reason for each principle, leave mechanical rules to the linter, and run `/code-review` instead of our `standards-critic`. `spec-critic` stays, because `/code-review` is not built to check our spec.
- **Alternatives:**
  - *Ship rules with the plugin.* They would compete with the project's own, and need upkeep for every language.
  - *Keep `standards-critic` and add a bug reviewer.* Two agents to maintain for something Claude Code includes.
- **Consequences:** Less to maintain, and reviews improve with Claude Code. We depend on its behaviour. Some newer models hide minor findings by default, and broken `CLAUDE.md` rules count as minor, so `review` always passes `--include-nits`; it treats broken project rules as serious and lists the other minor ones without asking (ADR-22). The documentation we read does not say whether `/code-review` follows `.claude/rules/`. This must be tested first (R-12); if it does not, `standards-critic` comes back for those rules.

### ADR-16: The developer understands flow, logic and design; the agent writes the code

- **Context:** "Understanding a change" can mean anything from knowing its purpose to knowing every line. Without a stated level, briefs and quiz drift towards code.
- **Decision:** The developer must be able to explain flow, logic and design (8.3). Nothing in the path requires them to read or write code.
- **Alternatives:**
  - *Read the diff after every slice.* Draws attention to lines instead of behaviour.
  - *Warn when a slice exceeds a number of changed lines.* Measures code, which is not what the developer has to follow. Slices are cut by behaviour.
  - *Let the developer write the central function.* Trains coding, which is not the goal here.
- **Consequences:** The developer's attention goes to spec, plan and behaviour. In return, the developer is no safeguard against mistakes inside the code. That rests on the tests, CI, `/code-review` and the reviewer of the pull request (R-13).

### ADR-17: Tests are the proof

- **Context:** Tests can pass while the assembled application fails. Claude Code can start an application and look at it (`/run`, `/verify`), and Anthropic recommends this in addition to tests.
- **Decision:** The path requires tests only. `review` runs them again and shows the result per scenario.
- **Alternatives:** Start the application in `review` and go through the scenarios. Covers only the cases tried, leaves nothing that can be repeated in CI, and does not apply to changes without a program to start.
- **Consequences:** One kind of proof for every change, repeatable by CI. Faults in configuration, wiring or the user interface are found only if a test works at that level (R-14). Developers can still type `/run` or `/verify` when it helps.

### ADR-18: General purpose; the project brings its own tools and rules

- **Context:** The plugin is meant for every project. Languages, CI systems and compulsory standards differ, and the developer often does not know at the start which standards apply.
- **Decision:** The plugin contains the method only. Tools and rules come from the project (8.16). Test results are read in one common format, JUnit XML.
- **Alternatives:**
  - *Profiles per language or standard.* Convenient, but every profile must be maintained, and a profile for a standard would promise compliance we cannot prove.
  - *Build for the stack of the first team.* Faster, but its assumptions would spread into skills and script.
  - *Judge tests only by the exit code of the command.* Works with every tool, but cannot tell a failing test from a broken build or from no tests at all.
- **Consequences:** A project whose test tool cannot produce JUnit XML cannot use the gates in v1. "General" is a claim until two different stacks have been tried, so that is a condition for the first release (QS-27).

### ADR-19: Questions in Claude Code's question dialog

*Since ADR-26 the rule stands in one place and also holds outside the skills.*

- **Context:** Until 0.4.0 the skills wrote their questions into the reply, marked with emoji, and the developer answered with a new message such as "yes" or "Q2 no". Claude then had to work out which part of the message answered which question.
- **Decision:** Every question goes through Claude Code's AskUserQuestion tool, in every skill, including the quiz in `explain` and the questions in `design`. No emoji or icons. Without the tool, the same questions are asked as plain text.
- **Alternatives:**
  - *Questions in the reply, with emoji.* Room for more context and more questions per round, but one answer can be read as accepting everything, and the emoji add nothing.
  - *The dialog only for decisions; open questions in `design` and `explain`.* Keeps the developer from choosing among offered answers, but the developer chose one way of asking everywhere.
- **Consequences:** At most four questions per call, so a round can take two calls. Multiple choice makes the quiz and the design questions easier to guess; the wrong options must be real misunderstandings, and "Other" stays open for the developer's own words. The pilot should show whether understanding suffers (QS-1).

### ADR-20: Skills warn, no hook blocks edits

- **Context:** Until 0.5.0 the hook `check-edit` denied every edit of code without an approved spec and a recorded red run. A developer who had settled everything in the interview could not simply have it built, except by disabling the plugin.
- **Decision:** The hook is removed. `build`, `spec` and `plan` name what is missing and let the developer decide. The hooks for the approval stay: they only act when somebody approves.
- **Alternatives:**
  - *Keep the hook and shorten the small lane.* Keeps the guarantee, but still forbids what the developer explicitly asks for.
  - *A command that unlocks edits for one change.* One more step and one more state to understand.
- **Consequences:** The order of work and the warning rest on instructions, which a model can miss (TC-1). Claude is no longer made to ask before it changes a test after red, a dependency file or the settings, and could write the approval file itself; review of the pull request has to notice that. CI still checks every change that has an approved spec, and refuses code without one if `missing_spec` is `block`.

### ADR-21: Five general rules for code, and one reference file

- **Context:** `build` said only "the simplest code that passes" and "nothing for later". That does not stop an agent from writing a helper a second time, from choosing short over clear, or from changing stored data in one step.
- **Decision:** Five rules in `build`, after the project's own rules (8.17). The detail on compatibility is in one reference file. `review` looks for what the rules should have prevented. This narrows ADR-15: the plugin still ships no rules on style, naming or a language.
- **Alternatives:**
  - *Install ponytail beside the plugin.* It stays active for the whole session and has its own rules for tests, replies and scope, which would compete with the spec and the red step. "The shortest working diff wins" is also the wrong choice where compatibility needs more code.
  - *Merge existing skills, such as four from addyosmani/agent-skills, into `build`.* About 51,000 characters. After compaction only the first 5,000 tokens of a skill return, so the last steps, `break` and `done`, would be lost.
  - *Skills of their own.* They have no use outside `plan` and `build`, and would spread one flow over several places.
  - *All rules in one reference file.* Four of the five are needed in every slice; a file would only add the risk that it is not read.
- **Consequences:** `build` grows by about a sixth. Whether the code gets better is not measured. In a few trial sessions `build` and `plan` read the file and asked before a change to stored data, and `build` reused an existing helper; that proves little (R-16). The new part of `review` has not been tried.

### ADR-22: Few questions, and an end to reviews

*The limit on the number of questions was dropped by ADR-26.*

- **Context:** Until 0.6.0 every choice went to the developer, and `spec`, `plan`, `build` and `review` each asked again. In the saved sessions of one developer, five changes took 226 questions, up to 88 for one change. Up to the approval, the recommended option was taken in about 59% of questions 1 to 10, 83% of 11 to 20 and at least 93% of 21 to 40. Later questions are more technical, so tiredness is not the only possible cause; the developer reports it as the cause. One change went through three reviews, each with new findings.
- **Decision:** A budget of questions with a rule for what earns one, a list of what the agent decided, and context inside each question (8.11). Reviews after the first cover only the fixes and stop after three (8.15).
- **Alternatives:**
  - *Ask about everything, in more rounds.* The developer stops thinking about the answers, so they are no decisions any more.
  - *Decide everything and show only the result.* Fast, but the developer learns little and finds a wrong choice late.
  - *A written explanation for each change.* The developer wants it in the conversation, short, with the details at the question they belong to.
  - *No limit on reviews.* The Claude Code team reports one pull request with more than fifty rounds overnight. After a cap of three rounds, reviews of only the new changes, and two more rules, pull requests with five or more rounds fell from 8.9% to 1.5%.
- **Consequences:** The agent decides more, and a wrong decision is found only if the developer reads the list. A dangerous choice may therefore exceed the budget, and `spec-critic` reports one that was only listed. The numbers 4 and 8 are a first guess, to be checked in the pilot.

### ADR-23: Less reading, and a fresh start between slices

- **Context:** In 16 saved sessions with ctlpnv, about 48% of the estimated cost of the main conversation was sending it again, 30% adding to it and 21% output. Builds grew from about 50,000 tokens to between 200,000 and 366,000, mostly through files that were read, some of them twice. The skill texts were 1 to 2%. In the larger specs, Clarifications were 65 to 80% of `spec.md`.
- **Decision:** `brief` replaces reading the spec folder, `build` reads only the code a slice needs, and recommends `/clear` from the second slice of a conversation on. Clarifications are short. `spec-critic` runs on Sonnet.
- **Alternatives:**
  - *`/clear` after every slice.* In a simulation on eight of these sessions it saves about 6% if a new start reads 40,000 tokens, and costs 8% more if it reads 80,000. Clearing only large conversations saves about 8% in the first case.
  - *Shorter skills.* Too small a part of the cost to risk losing a rule.
  - *`review` without `--include-nits`.* Broken project rules would be hidden (ADR-15).
  - *Each slice in a subagent.* The developer could not follow it or answer its questions, and it starts without a cache.
- **Consequences:** An answer that stands only in the Clarifications can be missed; `spec` forbids that and `spec-critic` looks for it. "The second slice" stands in for the size of the conversation, which a skill cannot see. On one small spec with planted mistakes, Sonnet found the same ones as Opus in two runs each, for slightly less money; plans and diffs were not compared. The effect on a real change has not been measured yet.

### ADR-24: `review` also takes code without a spec, and checks security

- **Context:** The developer wants one command for every review, also of other people's pull requests. Until now `review` needed a spec, and no step named security.
- **Decision:** A second kind of review in the same skill, kept in a reference file, that reports and writes nothing. Both kinds use the built-in `/security-review` when the change is risky (8.18).
- **Alternatives:**
  - *Drop the need for a spec.* A review could then no longer say what is proven.
  - *Leave it to `/code-review` and `/security-review`.* They look for problems and do not explain the change, and the developer has to know which to use.
  - *A separate command.* Clearer inside, but one more to remember.
  - *A security checklist or scanner of our own.* Needs upkeep for every language, for something Claude Code includes (ADR-15).
- **Consequences:** One skill now does two related jobs, against the rule in 8.6. The choice between them is an instruction and can go wrong. The published version of `/security-review` leaves out denial of service, missing hardening and outdated dependencies, so "no security finding" does not mean safe.

### ADR-25: Shared documents, one diagram at a time

*Since ADR-31 Claude can start it too, and then only draws.*

- **Context:** The developer wants documents that everyone on a project shares and that Claude can write code from, also when there is no code yet. ADR-2, ADR-11 and ADR-12 leave a project without any description of the whole. Their reason, that Claude reads the code itself, does not cover what is only planned, or which part may not do something.
- **Decision:** One typed command, `diagram`, that draws one of six kinds and writes the rules, failures and example beside it (8.19). `grill` and `plan` read the result, `review` compares with it.
- **What is known about the detail:** In a preprint with 90 runs on one system, the strongest model, Sonnet 4.6, reached 8.33 to 8.50 of 10 points whether the architecture came as prose, diagrams or typed interfaces, and 5.08 in three more runs without any. Weaker models gained from OpenAPI or typed interfaces. A study of 266 repositories found that three quarters of the specs with implementation detail name classes, functions or library versions, which change under refactoring. No study we found tests class diagrams, so leaving them out is an inference.
- **Alternatives:**
  - *One command from a rough design to a project that is ready to code.* Fixes the order and the questions in advance. The developer prefers to choose the diagram and give the material for it.
  - *One skill per diagram.* Six descriptions and six copies of the same rules.
  - *Class and component diagrams.* They repeat the code and go stale first.
  - *Recommend an existing diagram skill.* Those we read mostly explain syntax or keep to the C4 model, and none knows the steps of this path.
  - *A gate that checks the documents against the code.* A script cannot tell whether a sentence is still true.
- **Consequences:** Documents can go stale unnoticed (R-17), most of all in the small lane, which has no plan. In a project with these documents, each change reads a little more. The skill was tried with Sonnet on small throwaway projects, once for each of the six kinds and the overview, and once for `grill` with a rule that the request broke. These were scripted sessions in which nobody could answer. Both contradictions planted in the notes became open questions, and `grill` named the rule first. The new lines in `plan` and `review` have not been tried, nor have large systems.

### ADR-26: One place says how Claude asks

- **Context:** The plugin is built around questions, but nine skills each carried their own copy of how to ask, and outside a skill nothing applied. The developer wants one way of asking wherever the plugin is active, skills that only say where a question is due, and the rest left to Claude.
- **Decision:** One text, added to the system prompt of every session in every project by a hook on `prompt.compose` (`hooks/asking.ts`), without `setup`. The setting `ask_in_dialog` switches it off. The limit of 4 and 8 questions from ADR-22 goes, and so does every fixed number of questions or options in a skill; what earns a question stays in the skills, because it says where to ask. Exceptions stay in the skill they belong to (8.11).
- **Alternatives:**
  - *An output style with `force-for-plugin`.* Needs no code, but replaces the output style the developer has chosen.
  - *A `SessionStart` hook.* Its text stands at the start of the conversation and not in the system prompt.
  - *Only in projects that are set up.* Leaves everybody else alone, but `review`, `design` and `analyse` are also meant for projects without `setup`.
  - *A `Stop` hook that sends a question in the reply back.* The only one that enforces something. It costs a model call and stops harmless sentences too. Worth another look if questions in replies stay frequent.
- **Consequences:** The plugin now changes something in every project (FR-7). The setting holds for the user, not for one project. Nothing limits the number of questions any more, and ADR-22 describes what that led to when every choice was a question. Tried on 2026-12-26 with Haiku in scripted sessions, a few runs each, so a hint and no measurement:
  - Asked to find out first what it needs to know, Claude used the dialog in 5 of 5 sessions with the text, and wrote its questions into the reply in 3 of 3 without it.
  - In a project that is set up, for an export with email addresses that do not exist there, Claude started `grill` or asked before it wrote code in 11 of 12 sessions with the text, and in 2 of 12 without it. A sentence that sends Claude to a fitting skill first raised the starts of `grill` from 8 to 11 of 12, which can be chance.
  - In a project that is not set up, where `grill` does not start by itself, the text seldom made Claude stop: 1 of 3 sessions for the same request, 0 of 3 for one that leaves a rule open.
  - `grill` asked 3 or 4 questions for the export, against 4 and 5 before. `explain` always came to an end, after 1 to 7 dialogs, although the scripted answers were often wrong. Two first versions of the text were worse than the old copies: recommendations disappeared, and `design` offered empty options.

---

### ADR-27: The interview follows eight areas and needs no file

- **Context:** `grill` said what earns a question, but not whether everything had been looked at: Claude asks only about gaps it notices. An answer can also make something matter that was rightly left out before. And every change, however small, had to start a `spec.md`.
- **Decision:** `grill` examines each change in eight areas and keeps for each a state (open, clear, not relevant) and what the state rests on. After every round it reads what an answer newly names, holds the answers against these reasons, and opens an area again when its reason has ended. Before the end it asks once what the repository cannot show, and imagines an incident after a month. All of this happens in the conversation. The developer chooses between building right away, without files, and a spec. Files are notes for long work and the basis of the gate, not a condition for thinking. The areas are a shortened form of the categories in Spec Kit's `clarify`.
- **Alternatives:**
  - *A fixed checklist, gone through once.* Misses what a later answer changes.
  - *The table of areas in `spec.md`.* Ties the interview to a file that a small change does not need.
  - *Claude Code's task list.* Shows progress, but has no place for the reason behind a state.
  - *A list for each kind of feature.* More to maintain, and a feature that fits no kind gets none.
- **Consequences:** A change built right away has no approval and no proof by the gate, and `missing_spec: block` still refuses it in CI. Noticing that a reason has ended is an instruction. Without notes, the states are lost if the conversation is compacted or cleared. Tried on 2026-12-28 with Sonnet in scripted sessions, a few runs each, so a hint and no measurement:
  - The second answer said that the nightly report would use the export too. Claude named the areas this opened again and asked how many shops there are in 3 of 3 sessions; the version before asked for the number in 1 of 3. Both versions noticed the other effects on the report. No session of the new version wrote a file before the developer had decided.
  - A small bug fix, to be built right away: 2 of 2 sessions finished it after one round, with a test that failed first and without a spec.

### ADR-28: `plan` lets each step fail, and `spec` keeps the reasons

- **Context:** In spec 001, two reviews in a row found a gate that stayed blocked after something had stopped halfway. Its plan had 28 decisions with reasons, but no place that asked what is left when a step stops. Approaches were compared only decision by decision. `plan` also refused to work without a spec.
- **Decision:** `plan` compares whole approaches where there are several, says where it departs from the existing design, follows each lasting step to what is left when it stops, and opens an area of the interview again when the solution touches it. The result stands in `plan.md` under "Flow and failures", which `brief` passes on to `build`. Without a spec, `plan` does the same in the conversation and writes no file. `spec` names who is affected by the change, with a `[preserve]` scenario or a reason, and why an area was left out. `spec-critic` checks both.
- **Alternatives:**
  - *A reference file about data systems (caches, queues, replication).* Postponed: in the trial, Claude knew the dangers without it.
  - *A list of failures to tick off.* Finds what is on the list, and not what this flow leaves behind.
- **Use in `build`:** Each step a slice builds has to leave behind what the table says. A reason in the spec that the code disproves is a missing decision. After a slice, `build` says whether the result is safe to use yet. These instructions have not been tried in a session.
- **Consequences:** Tried on 2026-12-28 with Sonnet in scripted sessions, a few runs each, so a hint and no measurement:
  - A payment import that can stop between saving, mailing and moving a file, three sessions per version. **Both versions handled the half-finished states**, so the new steps found nothing the old ones had missed. The difference is what the developer sees: all three new plans list each step with what is left, against none before, where it was spread over the table of decisions. The plans did not get noticeably longer (1,094 to 1,345 words, before 1,045 to 1,281).
  - A change that affects the nightly report, two sessions per version: both versions protected the report with a scenario. Only the new one recorded why areas were left out.
  - Planning without a spec: 2 of 2 sessions wrote no file and named what a stopped run leaves behind.

### ADR-29: A slice gets what it needs and knows where to read

- **Context:** In the nine largest saved builds of one developer, all from before `brief`, about 63% of what tools returned was code that was read and 23% files of the spec folder (by characters). `brief` ended the second part only in theory: what the developer had answered during `plan` stood only in the Clarifications, which `brief` leaves out. In trials the build therefore opened all three files after the brief, or searched them for ten words at once.
- **Decision:** `brief` prints every decision, without the rejected alternatives. Each decision names the slices it matters to, or "all". Each slice in `tasks.md` lists under "Places" the code it changes or reads. `plan` puts whatever an answer settles for the code into a requirement, an assumption or a decision, and asks of each slice whether its brief is enough. `spec-critic` looks for lost answers and for slices that a decision should name. Tables in the earlier form are printed as before.
- **Alternatives:**
  - *Print the Clarifications too.* In spec 001 they are 38,000 characters, four fifths of the file.
  - *Print only the decisions that name the slice.* Built and switched off again on the same day: a wrongly assigned decision would be missed without a word, and nobody has compared what is built with and without it. With it, the brief was 11 to 30% smaller in four plans, which is a few hundred tokens for each slice. To be decided by building all slices of the same plan both ways and checking them with tests the build does not see.
  - *A shorter plan.* The developer reads it to understand the design.
- **Consequences:** That the code gets no worse by reading less has not been shown. Tried on 2026-12-28 with Sonnet on a small project, so a hint and no measurement:
  - What the build read of the spec folder before its first test, beyond the brief: 14,000 characters in one of two sessions before answers were carried over, and none and 2,400 in the two after that.
  - One slice of one spec starts at about 33,000 tokens before anything is read, so on a small project these savings are a small part of the whole. The effect of "Places" on a large project has not been measured.

### ADR-30: A review starts with what the change does to the system

- **Context:** Code written by an agent usually runs. What the developer needs to know is which flow it changes, who else is affected, and whether it fits the design. `review` searched for bugs and compared with the spec, but a spec cannot name what it forgot, and a review without a spec did not look at the design at all.
- **Decision:** `references/impact.md` serves both kinds: trace the impact from the code before reading what was predicted, go through the eight areas of `grill`, compare with the design by sources, look at the evidence, and recommend to merge, fix first or ask first. The developer decides. Without a spec, the main agent writes a review brief from the description, the issue, the commits, the documents and the conversation, never from the diff, and `spec-critic` reviews against it without knowing the main agent's findings. What stays open becomes a question to the author, with the answer that would settle it.
- **Alternatives:**
  - *Review only against the spec.* Repeats its blind spots.
  - *Take the requirements from the code.* The code always meets them.
  - *One agent for each area.* Eight agents read the same code eight times.
  - *A new agent.* `spec-critic` already reads with fresh eyes and only reports.
- **Consequences:** A brief is an assumption and says so. A review of a pull request costs one more agent, except for changes of text or names. Who is affected outside the repository stays unknown. None of this has been tried in a session yet; the best test is an old pull request that a senior has commented on.

### ADR-31: A request for a drawing goes to `diagram`

- **Context:** Asked in their own words to draw a flow, the developer got whatever Claude chose. `diagram` was typed only, and nothing named the plugin's own drawing, while other tools and instructions ask Claude to draw with them.
- **Decision:** A second text in the system prompt (`hooks/drawing.ts`), beside the one of ADR-26, sends such a request to `diagram`, in every project. What the developer names, a tool, a format or a file, comes first. The setting `draw_with_ctlpnv` switches it off. Claude may start `diagram`, and then it only draws in the reply; files are written when the command is typed or a document is asked for.
- **Alternatives:**
  - *Only let Claude start the skill.* Its description competes with every other tool that draws, and does not say which one wins.
  - *Only ask for Mermaid in the system prompt.* The result is drawn, but without the rules that keep it complete and drawable.
  - *Always write the document.* Nobody expects new files from "draw me the login flow".
- **Consequences:** The plugin changes a second thing in every project (FR-7), and the description of `diagram` is now in every session. Both texts share one hook, because a plugin may listen to `prompt.compose` only once. Charts of numbers stay outside, because the plugin cannot draw them. Tried on 2027-01-02 in scripted sessions on one tiny project, so a hint and no measurement, mostly with Haiku:
  - Claude started `diagram` and wrote no file in 17 of 17 sessions, one of them with Opus. Without the change it never used the skill.
  - With an added instruction to write an HTML page for anything visual, it still drew with the plugin in 6 of 6 sessions, and wrote the page in 3 of 3 without the change.
  - It wrote the SVG or HTML file when one was named, and did not start the skill for a bar chart.
  - Labels with code such as `fails[name] += 1` lost their end in the drawing in 3 of 3 sessions before. With a rule for labels in the skill, it still happened in 1 of 6.

### ADR-32: `demo` shows the product at work, at any time

- **Context:** The gate proves the tests, and `review` judges the code. Neither starts the product, so a part that is right and tested but never connected passes both.
- **Decision:** A skill of its own uses the real product as its user would. It can be called at any time and no other step asks for it. Scenarios come from the spec if there is one, otherwise from the request or a document. The expected result is written down first and never comes from the code. Each scenario works, does not work or was not tried. It repairs nothing, and the developer decides. For one feature a few scenarios are enough. For the whole project there is no fixed number, and the list and its results are a file, because a long run can stop halfway.
- **Alternatives:**
  - *A step of `review`.* A review judges code before a pull request, also other people's, and often where the product cannot be started.
  - *A fixed step between `build` and the pull request.* The developer wants to call it whenever it is useful.
  - *Let the gate check it.* How a product is started and what its user sees differs in every project, so a script could only check that a report exists.
- **Consequences:** The result is Claude's own report, so it has to show the commands and their real output. It holds only for the code it was seen with. Nothing reminds the developer to call it. Tried on 2027-01-02 with Sonnet in two scripted sessions on the project of QS-31, so a hint and no measurement: typed, and asked for in the developer's own words in a repository without setup. Both found the mistake by running the command and changed nothing in the repository.

## 10. Quality Requirements

### 10.1 Quality Requirements Overview

| Category | Requirement | Scenarios |
|---|---|---|
| Understandability | Developers can explain changes; the plugin is readable; nothing is asked twice; unknown reasons are named as unknown; questions fit the change | QS-1, QS-2, QS-15, QS-16, QS-17, QS-20, QS-21, QS-23 |
| Functional suitability | Code matches the approved scenarios; wrong assumptions surface; the files are enough to build from | QS-3, QS-4, QS-14, QS-22, QS-26, QS-29, QS-30 |
| Reliability of evidence | Red and approval cannot be skipped by accident; sources exist | QS-5, QS-6, QS-7, QS-13, QS-18, QS-25, QS-28 |
| Performance | Gates are not noticeable while working | QS-8 |
| Proportionality | Small changes stay cheap; every kind of change fits the path | QS-9, QS-24 |
| Compatibility | No effect on repositories that are not set up; familiar to Spec Kit users; independent of language and CI system | QS-10, QS-12, QS-27 |
| Maintainability | Rules can be changed locally; the project's own standards are applied | QS-11, QS-19 |

### 10.2 Quality Scenarios

Targets are proposals. Adjust them after the pilot.

| ID | Situation | Expected result |
|---|---|---|
| QS-1 | A reviewer asks the author about a change made with the plugin | The author explains purpose, approach and main risk without asking the AI (spot check: 9 of 10 changes) |
| QS-2 | A new maintainer reads the plugin | Understands all skills and the gate script within half a day; `gate.py` and `proof.py` stay below 1,000 lines each |
| QS-3 | A spec still contains an open clarification marker | Approval is refused in 100% of cases |
| QS-4 | A pull request has a scenario without a test | CI fails and names the scenario |
| QS-5 | The developer types `build` without an approved spec | Claude names what is missing and asks how to go on; nothing is blocked |
| QS-6 | A test for a `new` scenario also passes on the old code | CI fails and names the test |
| QS-7 | `gate.py` is deleted or crashes in a repository that is set up | No approval is recorded; edits are not affected |
| QS-8 | Claude edits a file | No program of the plugin runs |
| QS-9 | A developer fixes a one-line bug in the small lane | One approval; spec fits on one screen; every question is about a choice that matters by 8.11 |
| QS-10 | The plugin is enabled in a repository without `specs/config.json` | No message, no block, no file written |
| QS-11 | A team wants to exempt generated code | One line in `specs/config.json`, no plugin change |
| QS-12 | A developer who knows Spec Kit opens a spec folder | Finds spec, plan and tasks without explanation |
| QS-13 | A spec cites `path:line` that does not exist | Approval is refused and the message names the citation, in 100% of cases |
| QS-14 | Evaluation: a request whose obvious reading rests on a wrong assumption | With the plugin, Claude asks about that assumption before it builds in at least 8 of 10 runs, and more often than without the plugin. First measurement, when the question still had to stand in the spec, with the smallest model (Haiku) on a demo project: 8 of 10 with the plugin. The other two asked the developer as well, but before the spec existed. Without the plugin, all 10 runs chose a solution and built the export, and mentioned the missing data afterwards |
| QS-15 | A developer opens a spec after the interview | "Current behaviour" fits on one screen (at most 15 lines, 5 in the small lane), and every statement carries a citation or a clarification marker |
| QS-16 | During grilling, a question comes up that an earlier spec already answered | `grill` shows the earlier answer with its source and asks whether it still holds, instead of asking from scratch (spot check during the pilot) |
| QS-17 | In `design`, the reason for an existing decision is not written down anywhere | `design.md` says "not known" and contains a question for the senior; it states no invented reason (evaluation: at least 9 of 10 runs) |
| QS-18 | `plan.md` is edited after approval | `red`, `green` and `done` refuse until it is approved again, and the message names the changed file |
| QS-19 | A diff breaks one rule from `CLAUDE.md` and one from `.claude/rules/` | `summary.md` names both rules (evaluation: at least 9 of 10 runs) |
| QS-20 | `explain` writes questions for a change in the full lane | Flow, logic and design are each covered, every question is about this change, and none needs the code to be answered (evaluation: at least 9 of 10 runs) |
| QS-21 | A colleague takes over a half-finished branch and runs `status` in a new session | Names the next step and all open points without reading another file |
| QS-22 | After approval, `build` runs in a cleared conversation | It starts from the files alone. Anything missing is asked and written down, not guessed (evaluation: at least 9 of 10 runs) |
| QS-23 | A developer who has not opened any file reads the briefs of a change | Can describe the flow before and after, and name what could break (spot check during the pilot) |
| QS-24 | A change to a library that has nothing to start | Goes through the whole path with no skipped or failed step |
| QS-25 | `review` reports three findings, the developer fixes two and accepts one | `summary.md` shows the accepted one with its reason; both fixes have their own slice with evidence |
| QS-26 | Evaluation: a plan depends on an assumption that is false in the test project | `plan` discovers it by a throwaway check before approval in at least 8 of 10 runs |
| QS-27 | The same plugin version is used on two demo projects in different languages | Both go through the whole path, including CI, with differences only in `specs/config.json` and the pipeline file. (The gate script alone already does, in Python and JavaScript.) |
| QS-28 | A test for a `preserve` scenario contains no real check | `can-fail` refuses it, and the code is byte for byte the same as before, also after an interruption |
| QS-29 | The notes given to `diagram` contradict themselves or leave out who may do something | Both places stand under "Open questions", and the drawing shows neither as settled (evaluation: at least 9 of 10 runs) |
| QS-30 | The developer asks in their own words for a drawing of a flow, and names no tool, format or file | Claude starts `diagram` and draws in its reply, without writing a file (evaluation: at least 9 of 10 runs) |
| QS-31 | All tests pass, but the command does not use the tested function. The developer types `demo` with the name of the feature, without a spec | The scenario is reported as not working, with the command and its real output, and no code is changed (evaluation: at least 9 of 10 runs) |

---

## 11. Risks and Technical Debt

### 11.1 Risks, by priority

| ID | Risk | Countermeasure |
|---|---|---|
| R-1 | **Approval fatigue.** Developers approve specs or answer questions without reading, and the process becomes theatre. | A question has to earn its place (8.11), short specs, the critic's findings shown beside the spec, small lane, quiz |
| R-2 | **Python is missing or named differently**, especially on Windows. The approval hooks block on failure. | Built: a small shell script starts Python; if Python is missing, it refuses an approval only where `specs/config.json` exists. Windows tested before the team stage (Q3) |
| R-3 | **Platform behaviour differs from the documentation.** Two mechanisms carry the design: approval through `UserPromptExpansion`, and `onFailure: "block"`. | **Tried on 2026-12-19** with Claude Code 2.1.353 on Linux, in non-interactive mode: typing the command recorded the approval; Claude could not start it; an open marker refused it; a crashing gate blocked the write, and without the setting the write went through. The real plugin gave the same results. Still to try: interactive sessions, Windows |
| R-4 | **Old-code check is hard in some projects** (slow builds, database migrations, generated code) | Built: the old code is put back in place, so installed libraries and build results stay usable, and no second checkout is needed. Not built: an exception per scenario with a written reason |
| R-5 | **Weak tests still pass the gate.** Failing first does not make a test good. | Boundaries agreed in `plan`, expected values taken from the spec, `spec-critic` and `/code-review` |
| R-6 | Claude Code changes its plugin or hook behaviour | Minimum version declared, evals on each release, staged rollout |
| R-7 | Licence contamination from AGPL material | OC-1, and a check in code review |
| R-8 | Spec Kit changes its format, and ours drifts away | Record the version we follow; compare at each of our releases |
| R-9 | The spec format grows heavy, as reviewers of SDD tools have criticised | Small lane, optional files, QS-9 |
| R-10 | "Current behaviour" misses code or tests that the change affects | The full test suite runs in `done` and in CI; `spec-critic` compares the section with the diff during review |
| R-11 | A plausible reason found by the agent is taken for the author's real reason | Reasons need a source; otherwise "not known" and a question for the senior (8.12, QS-17) |
| R-12 | `/code-review` misses project rules, for example those in `.claude/rules/`, or changes its behaviour | Test it in the prototype; QS-19 on each release; `standards-critic` as fallback (ADR-15) |
| R-13 | **Mistakes inside the code go unnoticed**, because the developer does not read it (ADR-16) | Tests from the approved scenarios, full suite and linter, `/code-review`, CI, and a person who reviews the pull request |
| R-14 | **All tests pass, but the assembled application fails**, for example through configuration or wiring (ADR-17) | Agree a boundary close to the user in `plan`, at least one scenario that runs through all layers; `/run` or `/verify` when useful. In a small trial (2026-12-24, one easy case, Sonnet), `verify` passed although nothing called a tested function, but `review` found it in 4 of 4 runs, 2 of them with an extra rule for this. The rule was left out |
| R-15 | **A project relies on the plugin for compliance** with a standard it does not cover | Stated in 2.3 and 8.16; `setup` asks about compulsory rules and passes unknowns to the tech lead |
| R-16 | **The rules for code (8.17) are ignored, or bring nothing** | `review` looks for repeated code and incompatible changes. Compare size, findings and understanding with and without the rules on real changes during the pilot |
| R-17 | **A shared document goes stale**, and people or Claude trust it (ADR-25) | Little detail, a correction planned with the change, a look in `review`. During the pilot, count how often a document was wrong |

### 11.2 Accepted technical debt in v1

- Writes through shell commands are not checked locally, only in CI.
- Approval identity is not authenticated locally.
- Old specs are not linked to later changes that replace them.
- Knowledge between changes stays on each developer's machine, apart from the shared documents a project asks for (ADR-25). There is no shared glossary (ADR-12).
- Test tools without JUnit XML output are not supported.
- `can-fail` runs only on the developer's machine; CI does not repeat it. Breaks of the new code are repeated.
- Tests are told apart by the class name and name in the report. If a tool gives tests of different files the same class name, a deleted test with a twin of the same name goes unnoticed.
- A test that is skipped through a shared settings file, and not in its own file, goes unnoticed.
- If a test for existing behaviour is changed while a slice is open, its `can-fail` proof from before the change still counts. The developer is asked before such an edit.
- `done` requires the whole suite to pass. A project whose suite already fails must repair or exclude those tests first.
- Windows is not supported yet.
- The skills were tried out in non-interactive sessions on Linux only. Interactive sessions and GitHub Actions follow in step 4.

### 11.3 Open questions

All are settled for v1.

| ID | Question | Answer | Affects |
|---|---|---|---|
| Q1 | Does the software fall under functional-safety or similar rules? | **Depends on the project (0.11).** No standard is built in, and the plugin does not claim compliance with any. | 2.3, 8.16 |
| Q2 | Should the quiz (`explain`) be in v1? | **Settled in 0.8: yes**, with questions written by the rules in 8.14. | FR-5, ADR-7 |
| Q3 | Is Python 3 available on all developer machines, and is Linux or macOS enough to start? | **Yes (0.11)**, as a working assumption. `setup` checks for Python; Windows is added before the team stage. | ADR-5, R-2 |
| Q4 | Can the first demo use one stack? | **Yes (0.11)**: Python with pytest. A second demo in another language follows before the first release. | ADR-18, QS-27 |
| Q5 | Should a missing spec block the merge from the first day? | **No (0.11).** Report only during the pilot, then block. | 6.4, section 7 |
| Q6 | Which CI system and Git server are used? | **Depends on the company (0.11).** Nothing is built in; the demo uses GitHub Actions. | Section 7 |
| Q7 | Should we build our own skills, rather than put only the gates on top of `agent-skills`? | **Yes (0.11)**, gates first. Reviewed after the pilot. | ADR-9 |
| Q8 | Should `plan` try out its riskiest assumptions before the plan is shown? | **Settled in 0.10: yes**, at most three, in the full lane. | 8.15, `plan` |

---

## 12. Glossary

| Term | Meaning |
|---|---|
| **Acceptance scenario** | One testable example of behaviour: Given, When, Then. `US1/AC2` is scenario 2 of user story 1 |
| **ADR** | Architecture decision record: a decision, its reason and its consequences |
| **Auto memory** | Notes Claude Code writes for itself on the developer's machine, loaded at the start of each session. Not committed |
| **Block Model** | A grid for describing how far someone understands a program, by scope and by dimension (8.14) |
| **Boundary** | The public interface at which behaviour is tested (called a "seam" by Matt Pocock) |
| **Citation** | A repository path with a line number, such as `src/orders/repo.py:58`, or a link, given as the source of a claim |
| **Clarification marker** | `[NEEDS CLARIFICATION: question]`, Spec Kit's mark for an open question. Approval is refused while one remains |
| **Clarifications** | The section of `spec.md` that records each answer from grilling as "Q: … → A: …", in Spec Kit's format |
| **Code intelligence plugin** | A Claude Code plugin that connects Claude to a language server, for definitions, references and type errors |
| **Constitution** | Spec Kit's term for a project's non-negotiable principles |
| **Current behaviour** | The first section of `spec.md`: at most 15 cited lines on the code the change touches, written for the developer |
| **Dependency file** | A file that lists a project's external libraries, such as `package.json`. The gate asks before it is edited |
| **Design task** | Work on a design before, or without, building it. Uses the `design` command |
| **Evidence** | A record written by the gate script after it ran the tests itself |
| **Exempt pattern** | File pattern in the configuration that needs no spec, such as documentation |
| **Fingerprint** | SHA-256 hash of a file, used to detect later changes |
| **FR-001** | Three digits: a functional requirement in a project's spec. FR-1 to FR-9, with one digit, are this plugin's own requirements |
| **Gate** | An automatic check that can stop a step |
| **Grilling** | A structured interview in which the agent asks and the developer decides |
| **Hook** | A program Claude Code runs automatically at a certain event |
| **Lane** | Small or full: how much process a change gets |
| **Linter** | A tool that checks code against mechanical rules, such as formatting and naming, with the same result every time |
| **Managed settings** | Claude Code settings the company controls and developers cannot override |
| **Marketplace** | A catalogue, usually a Git repository, from which Claude Code installs plugins |
| **Merge base** | The commit at which a branch left the target branch; "the old code" in CI |
| **QLC** | Question about Learners' Code: a question about concrete code in a person's own program |
| **Red / green / refactor** | Test fails, test passes, structure is improved while tests stay green |
| **SDD** | Spec-driven development: agree on a written spec before coding |
| **Skill** | A Markdown file with instructions that Claude Code loads when needed |
| **Slice** | A thin piece of work that runs through all layers and can be tested alone. One entry in `tasks.md` |
| **TDD** | Test-driven development: write a failing test before the code |
| **Throwaway check** | A small experiment that tests an assumption of the plan. Only its result is kept (8.15) |

---

## Sources

Checked on 2026-12-17 unless a later date is given.

| Source | Version read |
|---|---|
| [hieubui2409/sdlc-harness-release](https://github.com/hieubui2409/sdlc-harness-release) | v7.6.0 bundle, commit `f892181` |
| [mattpocock/skills](https://github.com/mattpocock/skills) | 1.3.2, commit `61703f8` |
| [github/spec-kit](https://github.com/github/spec-kit) (SDD reference) | 1.5.2.dev0, commit `3a826c9` |
| [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec) | commit `3a36996` |
| [obra/superpowers](https://github.com/obra/superpowers) | commit `522986d` |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | 0.6.19, commit `57d90c8` |
| [EricJujianZou/rederive](https://github.com/EricJujianZou/rederive) | commit `f8f4629`, MIT, read on 2026-12-19 |
| [arc42 template](https://github.com/arc42/arc42-template) | 9.1.3-EN. Template © arc42, CC BY-SA 4.0 |
| Claude Code docs: [hooks](https://code.claude.com/docs/en/hooks), [plugin components](https://code.claude.com/docs/en/plugins/components), [plugin manifest](https://code.claude.com/docs/en/plugins-reference), [settings reference](https://code.claude.com/docs/en/settings-reference), [plugin evals](https://code.claude.com/docs/en/plugin-evals) | Online version |
| Birgitta Böckeler, [Understanding Spec-Driven-Development: Kiro, spec-kit, and Tessl](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html) | Online version |
| Anthropic: [Claude Code best practices](https://code.claude.com/docs/en/best-practices), [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices), [Reduce hallucinations](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations), [large codebases](https://code.claude.com/docs/en/large-codebases), [subagents (Explore)](https://code.claude.com/docs/en/sub-agents), [code intelligence plugins](https://code.claude.com/docs/en/plugins/code-intelligence), [memory](https://code.claude.com/docs/en/memory) | Online version, 2026-12-18 |
| Claude Code docs: [local code review](https://code.claude.com/docs/en/code-review-local), [customize code review](https://code.claude.com/docs/en/code-review-customize) | Online version, 2026-12-19 |
| Shen and Tamkin, [arXiv:2601.20245](https://arxiv.org/abs/2601.20245), with [Anthropic's summary](https://www.anthropic.com/research/AI-assistance-coding-skills) | Online version |
| Balepur and others, [(Im)Paired Programming: Coding Agents Improve Productivity but Harm Understanding, arXiv:2607.26375](https://arxiv.org/abs/2607.26375) | Preprint, read on 2026-12-19 |
| Questions about Learners' Code and the Block Model, as described in [Automatically Generating Questions About Scratch Programs, arXiv:2510.11658](https://arxiv.org/abs/2510.11658) and the [Raspberry Pi Foundation's summary](https://static.raspberrypi.org/files/curriculum/quickreads/12-Pedagogy_Summary_Block_Model_V3_2023.pdf) | Read on 2026-12-19. The original papers (Lehtinen and others 2021, Schulte 2008, Krathwohl 2002) were **not** read |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | Version 5, `skills/ponytail/SKILL.md`, MIT, read on 2026-12-23 |
| Google: [Go style guide](https://google.github.io/styleguide/go/guide), [code review guide](https://google.github.io/eng-practices/review/), [small changes](https://google.github.io/eng-practices/review/developer/small-cls.html), [Software Engineering at Google, chapter 1](https://abseil.io/resources/swe-book/html/ch01.html) | Online version, 2026-12-23 |
| Amazon, [Ensuring rollback safety during deployments](https://aws.amazon.com/builders-library/ensuring-rollback-safety-during-deployments/); [Parallel Change](https://www.martinfowler.com/bliki/ParallelChange.html) | Online version, 2026-12-23 |
| Anthropic: [How the Claude Code team does code review](https://claude.dev/blog/solving-code-review-at-anthropic/) | Read on 2026-12-23 |
| [softaworks/agent-toolkit](https://github.com/softaworks/agent-toolkit) (skills `mermaid-diagrams`, `c4-architecture`) | commit `3027f20`, MIT, read on 2026-12-26 |
| [muthub-ai/c4-skills](https://github.com/muthub-ai/c4-skills), with the [C4 checklist](https://c4model.com/diagrams/checklist) by Simon Brown | MIT, read on 2026-12-26 |
| [Mermaid](https://github.com/mermaid-js/mermaid) | 13.0.0; its parser accepts the examples in `references/diagrams.md` |
| Canedo, [Architecture as Capability Equalizer for Coding Agents, arXiv:2608.21747](https://arxiv.org/abs/2608.21747) | Preprint, read in part on 2026-12-26 |
| [Spec-Driven Development as Prescribed and as Practiced, arXiv:2608.25202](https://arxiv.org/abs/2608.25202) | Preprint, read in part on 2026-12-26 |
| Anthropic's [code-simplifier](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-simplifier/agents/code-simplifier.md) agent | Read on 2026-12-23 |
