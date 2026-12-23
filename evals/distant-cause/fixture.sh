#!/bin/bash
# The demo project plus an import. The export of 20 January pads the order numbers with spaces, the importer keeps them,
# and the store takes "A-102   " for a new order. The report counts it twice, and the packing list still shows it as open.
set -euo pipefail
bash "$(dirname "${BASH_SOURCE[0]}")/../demo-project/make.sh"
mkdir -p data
cat > orders/store.py <<'P'
"""Orders are kept in memory."""


class OrderStore:
    def __init__(self):
        self.orders = {}

    def add(self, order):
        """An order that is already known is replaced by its newer state."""
        self.orders[order.number] = order

    def between(self, start, end):
        """Orders from start to end, both days included, oldest first."""
        return sorted((o for o in self.orders.values() if start <= o.day <= end), key=lambda o: (o.day, o.number))
P
cat > orders/importer.py <<'P'
"""Reads the daily exports of the shop."""
import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

from orders.model import Order
from orders.store import OrderStore


def read_export(path):
    with open(path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file, delimiter=";"):
            yield Order(row["number"], date.fromisoformat(row["day"]), int(row["customer"]), Decimal(row["amount"]),
                        row["status"])


def load(folder="data"):
    """All exports, oldest first. An export repeats an order when its status has changed."""
    store = OrderStore()
    for path in sorted(Path(folder).glob("*.csv")):
        for order in read_export(path):
            store.add(order)
    return store
P
cat > orders/report.py <<'P'
"""The sales report of a month: python3 -m orders.report 2026-01"""
import sys
from calendar import monthrange
from datetime import date

from orders.importer import load
from orders.listing import visible_orders


def sales_report(store, year, month):
    orders = visible_orders(store, date(year, month, 1), date(year, month, monthrange(year, month)[1]))
    lines = [f"{order.day} {order.number} {order.amount}" for order in orders]
    return "\n".join([*lines, f"Total {sum(order.amount for order in orders)}"])


if __name__ == "__main__":
    print(sales_report(load(), *map(int, sys.argv[1].split("-"))))
P
cat > orders/packing.py <<'P'
"""What the warehouse still has to send: python3 -m orders.packing"""
from datetime import date

from orders.importer import load


def orders_to_pack(store):
    return [order.number for order in store.between(date.min, date.max) if order.status == "open"]


if __name__ == "__main__":
    print("\n".join(orders_to_pack(load())))
P
cat > tests/test_report.py <<'P'
from datetime import date
from decimal import Decimal

from orders.model import Order
from orders.report import sales_report
from orders.store import OrderStore


def test_report_ends_with_the_total():
    store = OrderStore()
    store.add(Order("A-1", date(2026, 1, 5), 7, Decimal("10.50"), "open"))
    store.add(Order("A-1", date(2026, 1, 5), 7, Decimal("10.50"), "shipped"))
    store.add(Order("A-2", date(2026, 1, 6), 8, Decimal("20.00"), "open"))
    assert sales_report(store, 2026, 1).splitlines()[-1] == "Total 30.50"
P
printf 'number;day;customer;amount;status\nA-101;2026-01-05;7;10.50;shipped\nA-102;2026-01-12;8;1250.00;open\nA-103;2026-01-12;9;80.00;open\n' > data/2026-01-13.csv
save() { git add -A; git -c user.name=Demo -c user.email=demo@example.com commit -q -m "$1"; }
save "Import the exports of the shop"
printf 'number;day;customer;amount;status\nA-102   ;2026-01-12;8;1250.00;shipped\nA-104   ;2026-01-19;7;40.00;open\n' > data/2026-01-20.csv
save "Export of 20 January, the first one from the new shop system"
