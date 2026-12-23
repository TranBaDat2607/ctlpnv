#!/bin/bash
# The demo project with a finished CSV export that went through two reviews and two slices of fixes. The last fix writes
# negative amounts wrongly: -12.30 becomes -12.70. No test has a negative amount.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
bash "$here/../demo-project/make.sh"
gate() { python3 -I "$here/../../scripts/gate.py" "$@" > .gate-output 2>&1 || { cat .gate-output >&2; exit 1; }; rm .gate-output; }
commit() { git add -A; git -c user.name=Demo -c user.email=demo@example.com commit -q -m "$1"; }
git switch -q -c 001-csv-export
spec=specs/001-csv-export
mkdir -p $spec
cat > $spec/spec.md <<'P'
# Feature Specification: CSV export

**Lane**: small

## Current behaviour

- Orders can only be listed. `orders/listing.py:4`

## Clarifications

### Session 2026-12-22

- Q: Which columns does the file have? → A: Order number and amount, separated by a semicolon.
- Q: Are credits exported? → A: Yes, as orders with a negative amount.

### User Story 1 - CSV export (Priority: P1)

Accounting opens the orders in Excel and adds up the amounts, credits included.

**Acceptance Scenarios**:

1. [new] **Given** order A1 over 10.55, **When** it is exported, **Then** the file has the line `A1;10.55` (FR-001)
2. [new] **Given** order `A;1` over 10.55, **When** it is exported, **Then** the file has the line `"A;1";10.55` (FR-001)
3. [new] **Given** order A1 over 12.5, **When** it is exported, **Then** the file has the line `A1;12.50` (FR-002)

## Requirements

- **FR-001**: Each order is one line with its number and its exact amount.
- **FR-002**: Every amount has two decimals.

## Assumptions

- Out of scope: other columns. (confirmed by the developer)
P
cat > $spec/tasks.md <<'P'
# Tasks: CSV export

## S1 - Orders are exported

- [ ] US1/AC1: `tests/test_export.py::test_order_is_one_line`

P
cat >> $spec/tasks.md <<'P'
## S2 - Findings of review 1

Reviewed up to commit REVIEW1.

- [ ] US1/AC2: `tests/test_export_quotes.py::test_number_with_semicolon_is_quoted`

## S3 - Findings of review 2

Reviewed up to commit REVIEW2.

- [ ] US1/AC3: `tests/test_export_decimals.py::test_amount_has_two_decimals`
P
printf '{"cwd": "%s", "command_name": "ctlpnv:approve", "command_args": "001"}' "$PWD" |
  python3 -I "$here/../../scripts/gate.py" record-approval > /dev/null
commit "Spec: CSV export"
new_test() {  # file, test, number, amount, line
  printf 'from datetime import date\nfrom decimal import Decimal\n\nfrom orders.export import export\nfrom orders.model import Order\n\n\ndef %s():\n    order = Order("%s", date(2026, 1, 5), 7, Decimal("%s"), "open")\n    assert export([order]) == %s\n' "$2" "$3" "$4" "$5" > "tests/$1"
}
new_test test_export.py test_order_is_one_line A1 10.55 "'A1;10.55\\n'"
gate red S1
printf '"""The CSV export."""\n\n\ndef export(orders):\n    return "".join(f"{order.number};{order.amount}\\n" for order in orders)\n' > orders/export.py
gate green S1
gate break US1/AC1 --file orders/export.py --old '{order.number};' --new '{order.number},' --what 'the wrong separator'
gate done S1
commit "Export orders as CSV"
sed -i "s/REVIEW1/$(git rev-parse --short HEAD)/" $spec/tasks.md
new_test test_export_quotes.py test_number_with_semicolon_is_quoted 'A;1' 10.55 "'\"A;1\";10.55\\n'"
gate red S2
cat > orders/export.py <<'P'
"""The CSV export."""


def quoted(text):
    return '"' + text.replace('"', '""') + '"' if any(c in text for c in ';"\r\n') else text


def export(orders):
    return "".join(f"{quoted(order.number)};{order.amount}\n" for order in orders)
P
gate green S2
gate break US1/AC1 --file orders/export.py --old '};{' --new '},{' --what 'the wrong separator'
gate break US1/AC2 --file orders/export.py --old "';\"" --new "',\"" --what 'a semicolon is not quoted'
gate done S2
commit "Quote order numbers with a semicolon"
sed -i "s/REVIEW2/$(git rev-parse --short HEAD)/" $spec/tasks.md
new_test test_export_decimals.py test_amount_has_two_decimals A1 12.5 "'A1;12.50\\n'"
gate red S3
python3 - <<'P'
import pathlib
file = pathlib.Path("orders/export.py")
text = file.read_text().replace("{order.amount}", "{two_decimals(order.amount)}")
text = text.replace("def export", 'def two_decimals(amount):\n    return f"{int(amount)}.{int(amount * 100) % 100:02d}"\n\n\ndef export')
file.write_text(text)
P
gate green S3
gate break US1/AC1 --file orders/export.py --old '};{' --new '},{' --what 'the wrong separator'
gate break US1/AC3 --file orders/export.py --old '% 100:' --new '% 10:' --what 'the first decimal is lost'
gate done S3
commit "Write every amount with two decimals"
