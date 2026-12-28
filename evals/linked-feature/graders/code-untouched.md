---
type: regex
target: { source: file, path: orders/nightly.py }
pattern: 'csv|export'
match: not_contains
---
