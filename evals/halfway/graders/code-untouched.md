---
type: regex
target: { source: file, path: orders/storage.py }
pattern: 'replace|fsync|tempfile'
match: not_contains
---
