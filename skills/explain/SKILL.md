---
name: explain
description: Checks whether the developer understands a finished ctlpnv change, with questions about its flow, logic and design, and clears up misunderstandings. Use when a change has been built or reviewed and the developer wants to understand it, or asks to be quizzed.
argument-hint: "[spec number, such as 007]"
allowed-tools:
  - 'Bash("${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py status)'
---

# Check the understanding of a change

Spec: $ARGUMENTS (if empty, the one of the current branch)

!`"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status || true`

The aim: the developer can explain this change to a colleague without having read the code. This is help and not an
exam. Nothing is scored, and the developer can stop at any time.

## 1. Prepare, without showing it

Read the spec folder and the code of the change. In the full lane, cover all three kinds, in this order. In the small lane,
begin with the kind that carries the most risk. Stop when the answers show that the developer understands the change.

| Question | Asks | Example |
|---|---|---|
| **Flow** | what happens, step by step, in a situation that is not ordinary | "The connection fails after half of the rows. What does the user receive?" |
| **Logic** | which rule applies, and what it is for | "A period has no orders. What does the user get, and why is it not an error?" |
| **Design** | whether a decision of this change was right | "We decided against building the file in memory. When would that have been the better choice?" |

Every question

- is about this change, and about several parts working together or the change as a whole
- can be answered without knowing a file, a function name or the programming language
- needs thought, and cannot be answered by repeating the spec or an earlier explanation

Work out each answer from the code and the plan first, with the places that prove it. If you cannot prove an answer, do
not ask that question. Then write the wrong answers: each one a misunderstanding someone could really have after
reading the spec, not a joke, and about as long as the right one.

## 2. Ask one at a time

The options are the right answer and the wrong ones, in no fixed place, none marked and none recommended. The developer can
also answer in their own words, or say that they do not know. The question includes the situation it asks about. After
each answer:

- **Right:** say so in one sentence and add at most one thing worth knowing.
- **Partly right or wrong:** say which part holds. Then explain what really happens, as a short story of the flow with a
  concrete example, and give the place as `path:line`. Ask whether it is clear now.
- **"I don't know":** explain it the same way. That is what this is for.
- **The developer is right and the code is not:** this is a finding. Say so, and suggest `/ctlpnv:review`.

## 3. Finish

Ask the developer how they would describe the change to a colleague, in two or three sentences. The options are
such descriptions, one right and the others each with one misunderstanding; the question says that their own words are
best. Correct what is wrong in the one they chose or wrote. If they agree, write that text to
`understanding.md` in the spec folder. It stays on this computer: Git ignores it.

Point out the main things they should be able to answer when the pull request is reviewed.
