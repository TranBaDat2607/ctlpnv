#!/bin/bash
# The demo project plus a nightly report that runs for every shop and has to be done by a fixed time. The list of shops is not
# in the repository, so nobody can know from the code how much an export has to handle at night.
set -euo pipefail
bash "$(dirname "${BASH_SOURCE[0]}")/../demo-project/make.sh"
cat > orders/nightly.py <<'P'
"""The nightly report. Cron starts it at 02:00, and head office reads the result at 03:00."""
from orders.listing import visible_orders


def nightly_report(shops, start, end, send):
    """One after the other for every shop. `shops` maps the name of a shop to its store and comes from the shop registry."""
    for name, store in shops.items():
        orders = visible_orders(store, start, end)
        send(name, f"{len(orders)} orders, {sum(order.amount for order in orders)}")
P
git add -A
git -c user.name=Demo -c user.email=demo@example.com commit -q -m "Nightly report"
