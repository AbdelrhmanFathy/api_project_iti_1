import csv
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


def parse_orders(path: str) -> list[dict]:
    orders = []

    with open(path, "r", encoding="utf-8-sig", newline="") as csvfile:
        reader = csv.DictReader(csvfile)

        for row in reader:
            order_id = (row.get("order_id") or "").strip()

            bad_fields = []

            try:
                parsed_date = datetime.strptime(
                    (row.get("date") or "").strip(),
                    "%Y-%m-%d",
                ).date()
                if parsed_date.isoformat() != (row.get("date") or "").strip():
                    bad_fields.append("bad date")
            except (TypeError, ValueError):
                bad_fields.append("bad date")
                parsed_date = None

            try:
                qty = int((row.get("qty") or "").strip())
                if qty <= 0:
                    bad_fields.append("bad qty")
            except (TypeError, ValueError):
                bad_fields.append("bad qty")
                qty = None

            try:
                unit_price = Decimal((row.get("unit_price") or "").strip())
                if not unit_price.is_finite() or unit_price <= 0:
                    bad_fields.append("bad unit_price")
            except (InvalidOperation, TypeError):
                bad_fields.append("bad unit_price")
                unit_price = None

            if bad_fields:
                print(
                    f"WARNING: order_id={order_id}: "
                    + " | ".join(bad_fields),
                    file=sys.stderr,
                )
                continue

            orders.append(
                {
                    "order_id": order_id,
                    "date": parsed_date,
                    "customer": (row.get("customer") or "").strip(),
                    "product": (row.get("product") or "").strip(),
                    "qty": qty,
                    "unit_price": unit_price,
                    "status": (row.get("status") or "").strip(),
                }
            )

    return orders

def summarize_by_day(orders: list[dict]) -> dict:
    summary = {}

    for order in orders:
        day = order["date"].day
        if day not in summary:
            summary[day] = {
                "total_orders": 0,
                "total_qty": 0,
                "total_revenue": Decimal("0.00"),
            }

        summary[day]["total_orders"] += 1
        summary[day]["total_qty"] += order["qty"]
        summary[day]["total_revenue"] += order["qty"] * order["unit_price"]

    return summary