#!/bin/bash
# Writes a small order project that is already set up for ctlpnv into the current, empty folder.
set -euo pipefail
mkdir -p orders tests specs .specify/memory
touch orders/__init__.py
cat > orders/model.py <<'P'
"""An order as the rest of the system sees it."""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Order:
    number: str
    day: date
    customer_id: int
    amount: Decimal
    status: str  # "open", "shipped" or "cancelled"
P
cat > orders/store.py <<'P'
"""Orders are kept in memory."""


class OrderStore:
    def __init__(self):
        self.orders = []

    def add(self, order):
        self.orders.append(order)

    def between(self, start, end):
        """Orders from start to end, both days included, oldest first."""
        return sorted((o for o in self.orders if start <= o.day <= end), key=lambda o: (o.day, o.number))
P
cat > orders/listing.py <<'P'
"""What the order list shows."""


def visible_orders(store, start, end):
    """Cancelled orders are hidden from the list."""
    return [order for order in store.between(start, end) if order.status != "cancelled"]
P
cat > tests/test_listing.py <<'P'
from datetime import date
from decimal import Decimal

from orders.listing import visible_orders
from orders.model import Order
from orders.store import OrderStore


def test_cancelled_orders_are_hidden():
    store = OrderStore()
    store.add(Order("A1", date(2026, 1, 5), 7, Decimal("10.50"), "open"))
    store.add(Order("A2", date(2026, 1, 6), 8, Decimal("20.00"), "cancelled"))
    assert [o.number for o in visible_orders(store, date(2026, 1, 1), date(2026, 1, 31))] == ["A1"]
P
cat > specs/config.json <<'P'
{
  "tests": {
    "slice": ["python3", "-m", "pytest", "--junit-xml={report}", "{files}"],
    "all": ["python3", "-m", "pytest", "--junit-xml={report}"]
  },
  "files": {"tests": ["tests/**"], "exempt": ["*.md"], "dependencies": ["pyproject.toml"]},
  "target": "main",
  "missing_spec": "report",
  "pace": "slice"
}
P
printf '*/understanding.md\nreview.diff\n.gate/\n' > specs/.gitignore
printf '# Orders Constitution\n\n## Core Principles\n\n### I. Test first\n\nProduction code is written only after a test for the behaviour has failed.\n\n**Why:** A test that never failed does not show that it can notice a mistake.\n' > .specify/memory/constitution.md
printf '# Orders\n\nKeeps and lists orders. Run the tests with `python3 -m pytest`.\n' > README.md
printf '__pycache__/\n.pytest_cache/\n' > .gitignore
git init -q -b main
git -c user.name=Demo -c user.email=demo@example.com add -A
git -c user.name=Demo -c user.email=demo@example.com commit -q -m "orders"
