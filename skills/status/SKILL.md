---
name: status
description: Shows where a ctlpnv change stands - what was agreed, what is done, what is open and what comes next. Use when the developer returns to a change, takes over a branch, or asks what is going on or what to do next in a repository that has specs/config.json.
allowed-tools:
  - 'Bash("${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status)'
  - 'Bash(${CLAUDE_PLUGIN_ROOT}/scripts/gate.py status)'
---

# Show where the change stands

!`"${CLAUDE_PLUGIN_ROOT}/scripts/gate.py" status || true`

This is the state according to the files. Read the spec folder it names. Change nothing and run nothing else.

If the repository is not set up, say that `/ctlpnv:setup` is the first step. If no change is in progress, say so in one
sentence and name `/ctlpnv:grill`.

Otherwise answer for someone who comes back after a week and wants to continue quickly, without code:

- **What it is about:** the change and its purpose, in two sentences
- **Agreed:** the two or three decisions that shape it
- **Done:** what the system can already do
- **Open:** unanswered questions, remaining slices as behaviour, accepted findings
- **Next:** one step, with the command to type
