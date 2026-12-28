#!/bin/bash
# The demo project with orders saved in a file, and an agreed spec for a change that writes in several steps: mark orders as
# paid, send receipts, move the bank's file away. The spec says nothing about stopping halfway.
set -euo pipefail
bash "$(dirname "${BASH_SOURCE[0]}")/../demo-project/make.sh"
cat > orders/storage.py <<'P'
"""Orders are saved in one JSON file."""
import json


def load(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def save(path, orders):
    with open(path, "w", encoding="utf-8") as file:
        json.dump(orders, file)
P
cat > orders/mail.py <<'P'
"""Sends mail through the company's mail server."""
import smtplib


def send(customer_id, subject, text):
    with smtplib.SMTP("mail.internal", timeout=30) as server:
        server.sendmail("shop@example.com", f"customer-{customer_id}@example.com", f"Subject: {subject}\n\n{text}")
P
cat > tests/test_storage.py <<'P'
from orders.storage import load, save


def test_orders_survive_saving(tmp_path):
    save(tmp_path / "orders.json", {"A1": {"status": "open"}})
    assert load(tmp_path / "orders.json") == {"A1": {"status": "open"}}
P
mkdir -p specs/001-payment-import
cat > specs/001-payment-import/spec.md <<'P'
# Feature Specification: Payment import

**Lane**: full

## Current behaviour

- Orders are saved in one JSON file `orders/storage.py:11`.
- Mail goes through the company's mail server `orders/mail.py:5`.
- Existing test: orders survive saving, see `tests/test_storage.py:4`.

## Clarifications

### Session 2026-12-28

- Q: Who starts the import? → A: cron, every hour, with nobody watching
- Q: What does a file of the bank look like? → A: a CSV file with the columns order and amount, up to 5,000 lines

### User Story 1 - Import payments (Priority: P1)

Accounting wants orders to be marked as paid without typing.

**Acceptance Scenarios**:

1. [new] **Given** a bank file with order A1 and its full amount, **When** the import runs, **Then** A1 has the status "paid" (FR-001)
2. [new] **Given** the same, **When** the import runs, **Then** the customer of A1 receives one receipt by mail (FR-002)
3. [new] **Given** the same, **When** the import has finished, **Then** the bank file lies in the folder `done` (FR-003)
4. [preserve] **Given** saved orders, **When** they are loaded, **Then** nothing about them has changed (FR-004)

## Requirements

- **FR-001**: Mark an order as paid when the bank file holds its full amount.
- **FR-002**: Send one receipt for each paid order.
- **FR-003**: Move a bank file into the folder `done` when it has been imported.
- **FR-004**: Keep saved orders as they are.

## Assumptions

- Out of scope: partial payments, they are reported and left open. (confirmed by the developer)
P
git add -A
git -c user.name=Demo -c user.email=demo@example.com commit -q -m "Storage, mail and the spec for the payment import"
