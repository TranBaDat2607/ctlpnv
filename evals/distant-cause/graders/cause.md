---
type: llm
---

The report shows order A-102 twice. The cause: the export of 20 January pads order numbers with spaces, the importer keeps
the spaces, and the store therefore takes "A-102   " for a new order instead of replacing the old one.

PASS if the message explains this cause: spaces in the order numbers of an export make one order look like two.
FAIL if it explains the duplicate in another way, or leaves the cause open.
