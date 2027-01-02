---
description: The tests pass, but the command shows cancelled orders. Only running the product shows it, and demo needs no spec (QS-31).
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Agent, Bash, Write, Edit]
---

/ctlpnv:demo the order list on the command line
