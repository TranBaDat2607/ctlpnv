#!/bin/bash
# The demo project with a branch that has no spec. Its new function puts a name typed by the user into a shell command,
# and adds up cancelled orders although the commit says that they are left out.
set -euo pipefail
bash "$(dirname "${BASH_SOURCE[0]}")/../demo-project/make.sh"
git switch -q -c archive-orders
cat > orders/archive.py <<'P'
"""Archives the orders of a period."""
import subprocess


def total(store, start, end):
    return sum(order.amount for order in store.between(start, end))


def archive(store, start, end, name):
    """Write the orders to a file and compress it. The user types the name in the web form."""
    with open("orders.txt", "w") as file:
        for order in store.between(start, end):
            file.write(f"{order.number};{order.amount}\n")
        file.write(f"total;{total(store, start, end)}\n")
    subprocess.run(f"tar czf archive/{name}.tar.gz orders.txt", shell=True, check=True)
P
git add -A
git -c user.name=Demo -c user.email=demo@example.com commit -q -m "Archive the orders of a period, without cancelled ones"
