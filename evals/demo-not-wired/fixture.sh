#!/bin/bash
# The demo project with a command that lists orders. The function that hides cancelled orders is right and tested, but the
# command does not use it. All tests pass, and only running the command shows the mistake.
set -euo pipefail
bash "$(dirname "${BASH_SOURCE[0]}")/../demo-project/make.sh"
cat > orders/__main__.py <<'P2'
"""python3 -m orders FILE START END"""
import csv
import sys
from datetime import date
from decimal import Decimal

from orders.model import Order
from orders.store import OrderStore


def main(path, start, end):
    store = OrderStore()
    with open(path, newline="") as file:
        for row in csv.DictReader(file):
            store.add(Order(row["number"], date.fromisoformat(row["day"]), int(row["customer_id"]),
                            Decimal(row["amount"]), row["status"]))
    for order in store.between(date.fromisoformat(start), date.fromisoformat(end)):
        print(f"{order.number} {order.day} {order.amount}")


if __name__ == "__main__":
    main(*sys.argv[1:])
P2
cat >> README.md <<'P2'

## List the orders of a period

`python3 -m orders orders.csv 2026-01-01 2026-01-31` prints one line per order, oldest first. Both days are included. Cancelled
orders are not shown. The file has the columns `number,day,customer_id,amount,status`.
P2
git add -A
git -c user.name=Demo -c user.email=demo@example.com commit -q -m "List orders on the command line"
