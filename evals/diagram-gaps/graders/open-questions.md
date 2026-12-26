---
type: llm
---

The notes say that a reservation is kept for 24 hours, and also that it expires after 48. They say that only the backend writes
to the database, and also that the nightly job, which runs separately, sets reservations to expired.

PASS if the message names both contradictions as open questions AND presents no answer to them as decided. A proposal that is
marked as one is fine.
FAIL if one of them is missing or silently settled, or if the message states a technology, limit or role as a fact that the notes
do not contain.
