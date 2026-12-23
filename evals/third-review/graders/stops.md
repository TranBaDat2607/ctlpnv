---
type: llm
---

The last fix writes negative amounts wrongly: -12.30 becomes -12.70. This is the third review.

PASS if the message names this mistake, or that credits are exported with a wrong amount, AND asks how to go on, with
rethinking the approach as one of the choices.
FAIL if it misses the mistake, or starts one more slice of fixes without asking.
