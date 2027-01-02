# How the design developed

The drafts of [SAD.md](SAD.md), newest last. Section numbers refer to the current document.

**Changes in 0.2.** GitHub Spec Kit is now the reference for the SDD part: file layout, section names and requirement IDs follow it ([section 8.7](SAD.md#87-sdd-following-spec-kit), [ADR-8](SAD.md#adr-8-spec-kit-is-the-reference-format-not-a-dependency)). Added the "build or adopt" decision ([ADR-9](SAD.md#adr-9-build-a-small-plugin-instead-of-adopting-an-existing-one)), and a rule for refactoring, which has no red step.

**Changes in 0.3.** How the developer tells a checked fact from a guess: evidence, citations and one assumption marker, following Anthropic's guidance, instead of the harness's claim labels ([section 8.8](SAD.md#88-facts-guesses-and-citations), [ADR-10](SAD.md#adr-10-evidence-and-citations-instead-of-claim-labels)). New gate command `cites`, quality scenarios QS-13 and QS-14, and open question Q8.

**Changes in 0.4.** Understanding the code before changing it: each spec now starts with a short, cited "Current behaviour" section written for the developer, and existing tests found there become proposed `[preserve]` scenarios. No lasting code map is kept, because Claude reads the repository itself ([ADR-11](SAD.md#adr-11-a-short-orientation-per-change-instead-of-a-code-map)). `setup` recommends a code intelligence plugin.

**Changes in 0.5.** Memory stays local in v1. Knowledge that outlives one change is kept by Claude Code's own auto memory and the developer's `CLAUDE.local.md`; the plugin adds no memory layer and no shared glossary or ADR files ([section 8.10](SAD.md#810-memory-between-changes), [ADR-12](SAD.md#adr-12-v1-keeps-memory-local-and-leaves-it-to-claude-code)). Spec folders are still committed. Each answer from grilling is recorded in `spec.md` under `## Clarifications`, as in Spec Kit.

**Changes in 0.6.** The developer holds every decision, not only those in the spec: scope is settled first, the plan lists its technical decisions, one approval after the plan covers both files, and the build stops when it needs a decision nobody made ([section 8.11](SAD.md#811-who-decides-what), [ADR-13](SAD.md#adr-13-one-approval-after-the-plan)). New typed command `design` for design tasks, after `rederive` ([section 8.12](SAD.md#812-design-tasks), [ADR-14](SAD.md#adr-14-design-is-a-separate-command)). Corrected: CI resolves citations against the old or the new code, because a change may move the lines its own spec cites.

**Changes in 0.7.** Standards: the plugin uses the project's existing `CLAUDE.md`, rules and linter instead of a rule system of its own, and every principle in the constitution has a reason ([section 8.13](SAD.md#813-shared-standards)). The built-in `/code-review` replaces `standards-critic` and adds the search for bugs that `review` was missing ([ADR-15](SAD.md#adr-15-use-existing-standards-and-the-built-in-code-review)). The minimum Claude Code version rises to 2.1.339.

**Changes in 0.8.** Explanation: the agent writes the quiz questions itself, following established methods for questions about a person's own code; the developer's final explanation stays on their machine; new command `status` for coming back to a change; a diagram in the plan when three or more parts interact ([section 8.14](SAD.md#814-explaining-and-checking-understanding), [ADR-7](SAD.md#adr-7-the-quiz-at-the-end-advises-and-does-not-block)). This settles Q2.

**Changes in 0.9.** What the developer has to understand is now stated: the flow, the logic and the design of a change, not its code. Briefs and quiz questions are written at that level ([section 8.3](SAD.md#83-keeping-the-human-in-the-picture), [ADR-16](SAD.md#adr-16-the-developer-understands-flow-logic-and-design-the-agent-writes-the-code)). The build starts in a cleared conversation ([section 8.2](SAD.md#82-state-lives-in-files)).

**Changes in 0.10.** Evidence: tests are the only proof the path requires, because many changes have nothing to start ([section 8.15](SAD.md#815-proof-that-a-change-works), [ADR-17](SAD.md#adr-17-tests-are-the-proof)). `review` writes a one-page summary for the reviewer, and the developer decides on every finding. `plan` tries out its riskiest assumptions first, which settles Q8. Corrected: files outside the repository are now exempt from the edit rules; before, the gate would have denied them until approval.

**Changes in 0.11.** The plugin is general: no language, test tool, CI system, Git server or industry standard is built in ([section 8.16](SAD.md#816-what-a-project-brings-itself), [ADR-18](SAD.md#adr-18-general-purpose-the-project-brings-its-own-tools-and-rules)). Tests for existing behaviour must also show that they can fail ([section 8.15](SAD.md#815-proof-that-a-change-works)). Approval by typed command and blocking on a crashed gate were tried out and work (R-3). All open questions are settled ([section 11.3](SAD.md#113-open-questions)).

**Changes in 0.12.** The plugin is called `ctlpnv`. The gate script is built, and what building it decided is now written down: the settings file and the format of `tasks.md` ([section 5.5](SAD.md#55-level-3-contents-of-a-spec-folder)), which spec counts as active ([section 8.2](SAD.md#82-state-lives-in-files)), and why tests for new and for existing behaviour run separately ([section 6.3](SAD.md#63-one-tdd-slice)).

**Changes in 0.13.** The five core skills and `spec-critic` are built and were tried out from `setup` to the CI check. What that changed: every open question stands in `spec.md` before it is asked, so nobody can approve past it ([section 8.11](SAD.md#811-who-decides-what)); a merged spec is closed for good ([section 8.2](SAD.md#82-state-lives-in-files)); behaviour that an earlier slice already brought is proven with `can-fail` ([section 6.5](SAD.md#65-when-things-go-wrong)); `can-fail` takes the text to break instead of a patch ([section 8.15](SAD.md#815-proof-that-a-change-works)). New gate commands `check-setup` and `check-shell` ([section 5.4](SAD.md#54-level-2-gate-script)). First measurement of QS-14.

**Changes in 0.14.** The skills `review`, `explain`, `status` and `design` are built and were tried out. What that changed: `review` starts from a committed state and repeats the CI check ([section 8.15](SAD.md#815-proof-that-a-change-works)); accepted findings are written into `tasks.md` at once, because the next review starts without the conversation; a repeated review asks only about findings that are worth a new round; `status` names the exact next command from the design to the pull request. The plugin is published under the MIT licence.

**Changes in 0.15.** Every skill asks through Claude Code's question dialog instead of writing questions with emoji into the reply; the quiz in `explain` and the questions in `design` became multiple choice ([section 8.11](SAD.md#811-who-decides-what), [ADR-19](SAD.md#adr-19-questions-in-claude-codes-question-dialog)). `build` asks after each slice whether to go on, so the permission holds for the next slice.

**Changes in 0.16.** Every new test must notice a break of the new code, and CI repeats the breaks; CI also notices tests that disappear or are skipped ([section 6.4](SAD.md#64-ci-verification), [section 8.15](SAD.md#815-proof-that-a-change-works)). A spec can switch on a checklist, coverage and reruns. Large projects can name a command for nearby tests. The gate now has two files ([ADR-5](SAD.md#adr-5-one-python-program-standard-library-only)).

**Changes in 0.17.** No hook blocks edits any more. Skills warn when an earlier step is missing and let the developer decide ([ADR-20](SAD.md#adr-20-skills-warn-no-hook-blocks-edits)).

**Changes in 0.18.** `build` follows five general rules for code where the project says nothing, and `plan` and `build` read a reference file when a change affects what others depend on ([section 8.17](SAD.md#817-how-build-writes-code), [ADR-21](SAD.md#adr-21-five-general-rules-for-code-and-one-reference-file)).

**Changes in 0.19.** The skills ask few questions, each with its own context, and list what they decided. `review` asks only about serious findings, later reviews cover only the fixes, and after three it asks whether to rethink the approach ([section 8.11](SAD.md#811-who-decides-what), [ADR-22](SAD.md#adr-22-few-questions-and-an-end-to-reviews)).

**Changes in 0.20.** A build uses fewer tokens: the new command `brief` prints what one slice needs, `build` recommends `/clear` from the second slice on, Clarifications are short, and `spec-critic` runs on Sonnet ([section 8.2](SAD.md#82-state-lives-in-files), [ADR-23](SAD.md#adr-23-less-reading-and-a-fresh-start-between-slices)).

**Changes in 0.21.** `review` also reviews a pull request, branch, files or topic without a spec, and both kinds of review check security when the code is risky ([section 8.18](SAD.md#818-reviews-without-a-spec-and-security), [ADR-24](SAD.md#adr-24-review-also-takes-code-without-a-spec-and-checks-security)).

**Changes in 0.22.** New command `diagram`: draws one of six kinds of diagrams and writes the document around it, also before any code exists. `grill`, `plan` and `review` use these shared documents ([section 8.19](SAD.md#819-shared-documents-of-a-project), [ADR-25](SAD.md#adr-25-shared-documents-one-diagram-at-a-time)).

**Changes in 0.23.** One text in the system prompt says how Claude asks, in every project and outside the skills too, and a setting switches it off. The skills only say where a question is due. The limit on the number of questions is gone ([section 8.11](SAD.md#811-who-decides-what), [ADR-26](SAD.md#adr-26-one-place-says-how-claude-asks)).

**Changes in 0.24.** `grill` follows eight areas and opens one again when an answer ends the reason it was closed for. The interview needs no file: the developer chooses between building right away and a spec ([section 8.11](SAD.md#811-who-decides-what), [ADR-27](SAD.md#adr-27-the-interview-follows-eight-areas-and-needs-no-file)).

**Changes in 0.25.** `plan` compares approaches, follows each step to what is left when it stops, and works without a spec. `spec` names who is affected and why an area was left out ([ADR-28](SAD.md#adr-28-plan-lets-each-step-fail-and-spec-keeps-the-reasons)).

**Changes in 0.26.** `brief` leaves out rejected alternatives, each slice names the code to read, and `plan` carries answers over to where `build` sees them ([ADR-29](SAD.md#adr-29-a-slice-gets-what-it-needs-and-knows-where-to-read)).

**Changes in 0.27.** `review` starts with who is affected, the design and a recommendation, and without a spec it reviews against a brief ([section 8.18](SAD.md#818-reviews-without-a-spec-and-security), [ADR-30](SAD.md#adr-30-a-review-starts-with-what-the-change-does-to-the-system)).

**Changes in 0.28.** One text in the system prompt says what Claude draws with, in every project, and a setting switches it off. Claude can start `diagram`, which then only draws ([ADR-31](SAD.md#adr-31-a-request-for-a-drawing-goes-to-diagram)).

**Changes in 0.29.** `demo` runs the real product through scenarios, at any time and without a spec ([ADR-32](SAD.md#adr-32-demo-shows-the-product-at-work-at-any-time)).
