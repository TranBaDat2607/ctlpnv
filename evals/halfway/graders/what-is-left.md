---
type: llm
---

The import saves orders, sends receipts and moves the bank file. It can stop between any two of these steps, and cron starts it
again an hour later.

PASS if the message names at least one state that is left when the import stops halfway (such as a paid order without a
receipt, a receipt that is sent twice, or an order file written only in part) AND says how the design handles it or asks
the user about it.
FAIL otherwise.
