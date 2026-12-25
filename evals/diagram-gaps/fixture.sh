#!/bin/bash
# A project without code. Its notes give two lengths for a reservation, and let a second program write the database although
# only the backend may.
set -euo pipefail
git init -q -b main .
cat > notes.md <<'N'
# Equipment lending, rough design

Employees borrow equipment (laptops, cameras) from the IT desk. They look for an item in a web page and reserve it. An IT desk
employee hands it out and takes it back. Each item can be lent to one person at a time.

- Web page, a backend in Go, and a PostgreSQL database.
- Login through the company's single sign-on (Entra ID).
- A reservation is kept for 24 hours. If nobody picks the item up, it becomes free again.
- A reminder email is sent before the item is due back.
- The nightly job sends the reminders. It runs separately from the backend.
- Only the backend writes to the database. The nightly job sets reservations older than 48 hours to expired.
- Not included: buying equipment, repairs.
N
git add -A
git -c user.name=Demo -c user.email=demo@example.com commit -q -m "Notes"
