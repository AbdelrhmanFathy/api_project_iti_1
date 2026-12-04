import csv
import sys
from datetime import date, datetime
from decimal import Decimal, InvalidOperation,ROUND_HALF_UP


def parse_orders(path: str) -> tuple[list[dict], int]:
    orders = []
    warning_count = 0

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
                reason = bad_fields[0]  
                print(f"WARNING: order_id={order_id}: {reason}", file=sys.stderr)               
                warning_count += 1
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

    return orders, warning_count

def summarize_by_day(orders: list[dict]) -> list[dict]:
    by_date: dict[date, list[dict]] = {}
    for order in orders:
        by_date.setdefault(order["date"], []).append(order)

    result = []
    for day in sorted(by_date):
        paid = [o for o in by_date[day] if o["status"].strip().lower() == "paid"]
        if not paid:
            result.append({"date": day, "paid_count": 0,
                           "revenue": Decimal("0.00"),
                           "best_seller": None, "best_qty": 0})
            continue
        revenue = sum((o["qty"] * o["unit_price"] for o in paid),
                      Decimal("0")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        quantities: dict[str, int] = {}
        for o in paid:
            quantities[o["product"]] = quantities.get(o["product"], 0) + o["qty"]
        best_seller, best_qty = min(quantities.items(),
                                    key=lambda kv: (-kv[1], kv[0]))
        result.append({"date": day, "paid_count": len(paid),
                       "revenue": revenue, "best_seller": best_seller,
                       "best_qty": best_qty})
    return result


def main() -> None:
    path = sys.argv[1]
    orders, warning_count = parse_orders(path)     # ← no redirect_stderr
    for row in summarize_by_day(orders):
        if row["paid_count"] == 0:
            print(f"{row['date'].isoformat()}: 0 paid orders, 0.00 EGP, best seller: -")
        else:
            print(f"{row['date'].isoformat()}: {row['paid_count']} paid orders, "
                  f"{row['revenue']:.2f} EGP, "
                  f"best seller: {row['best_seller']} ({row['best_qty']})")
    sys.exit(1 if warning_count else 0)
    
    
if __name__ == "__main__":
    main()