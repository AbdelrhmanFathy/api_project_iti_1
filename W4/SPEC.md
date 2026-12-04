# SPEC — Daily Sales Summary

## Purpose
Read `orders.csv` and print, for each day, the number of paid orders,the revenue in EGP, and the best selling product by quantity.

## Input — `orders.csv`
UTF-8 CSV with a header row:
`order_id,date,customer,product,qty,unit_price,status`

- `order_id`   : string, any non-empty value (used in warnings only)
- `date`       : ISO date `YYYY-MM-DD`, strictly parsed
- `customer`   : string, may be Arabic or English
- `product`    : string
- `qty`        : positive integer
- `unit_price` : decimal number (EGP)
- `status`     : string; only `paid` (case-insensitive after strip) counts

## Output — stdout
One line per calendar day that has at least one valid row,
printed oldest date first, format:
    YYYY-MM-DD: N paid orders, X.XX EGP, best seller: PRODUCT (Q)

- `N` = number of rows with status `paid` on that day
- `X.XX` = sum of (qty × unit_price) over paid rows, 2 decimals
- `PRODUCT` = product with the highest total qty across paid rows that day
- `Q` = that total qty
- If the day has rows but no paid rows:
  `YYYY-MM-DD: 0 paid orders, 0.00 EGP, best seller: -`

## Warnings — stderr
A row that cannot be parsed is **never dropped silently**.
Print exactly one line per bad row and continue:

    WARNING: order_id=<id>: <reason>

`<reason>` is one of: `bad date`, `bad qty`, `bad unit_price`.
Rows with a bad date/qty/unit_price are skipped entirely
(they do not count as "rows on that day" for the output).

## Exit code
- `0` if no row produced a warning
- `1` if at least one row produced a warning

## Rules with numbers
1. Currency is EGP, displayed with 2 decimals, half-up rounding.
2. Money is computed with `decimal.Decimal`, never `float`.
3. `qty` must be an integer > 0.
4. `unit_price` must be a valid `Decimal` and > 0.
5. `status` is compared case-insensitively after `strip()`.
6. Only `paid` rows contribute to count, revenue and best seller.
7. Days are sorted ascending by date.
8. Best seller = max total qty across paid rows for that day;
   tie-break = product whose name comes first alphabetically
   (plain string comparison on the stripped product name).

## Edge cases
- A day that has rows but **only refunded** orders → still printed as
  `0 paid orders, 0.00 EGP, best seller: -`.
- Two products with equal total qty → pick the alphabetically first.
- Row with `unit_price=abc` → `WARNING: order_id=...: bad unit_price`, exit 1.
- Row with `date=30/11/2026` → `WARNING: order_id=...: bad date`, exit 1.
- Customer names in Arabic → must not break; file is UTF-8
  (read with `utf-8-sig` so an Excel BOM does not corrupt the first column).
- Empty CSV (header only) → print nothing, exit 0.

## Checks (input → expected stdout)

1. `2026-11-01, Widget, qty=2, price=100.00, paid`
   → `2026-11-01: 1 paid orders, 200.00 EGP, best seller: Widget (2)`

2. Day 2026-11-02 with only refunded rows (qty 3, price 50.00)
   → `2026-11-02: 0 paid orders, 0.00 EGP, best seller: -`

3. Day 2026-11-03: Apple qty 5 paid + Banana qty 5 paid
   → `best seller: Apple (5)` (alphabetical tie-break)

4. Row `order_id=O005, unit_price=abc`
   → stderr `WARNING: order_id=O005: bad unit_price`, exit code 1

5. Row `order_id=O006, date=30/11/2026`
   → stderr `WARNING: order_id=O006: bad date`, exit code 1

6. Empty file (header only) → no stdout, no stderr, exit 0

7. Customer `أحمد محمود`, qty 1, price 99.99, paid on 2026-11-04
   → `2026-11-04: 1 paid orders, 99.99 EGP, best seller: <product> (1)`
   and the Arabic name must appear correct (no `Ø£ØÙ…Ø¯`).