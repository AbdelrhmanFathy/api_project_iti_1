# Daily Sales Summary

A small Python module that reads `orders.csv` and prints, for each day:
the number of **paid** orders, the **revenue in EGP**, and the
**best-selling product by quantity**.

Built for the Nool Week 4 task ("Build It with Copilot, Then Critique It")
using GitHub Copilot in three modes (Ask → Inline → Agent). See
`CRITIQUE.md` for the review of Copilot's code.

---

## Requirements

- Python **3.11+** (developed on 3.13)
- Standard library only — no external runtime dependencies
- `pytest` for running the tests

```bash
pip install pytest
```

## Quick start
```bash
# 1. Generate the synthetic dataset (~30 rows, fixed seed 42)
python make_data.py

# 2. Run the module on the generated data
python daily_sales.py orders.csv

# 3. Run the test suite (12 tests)
pytest tests/ -v
```
## Commands
```bash
python make_data.py
```
Creates orders.csv in the current directory with 30 synthetic rows
(UTF-8, no BOM). Uses random.seed(42) so every run produces an
identical file — the commit history stays reproducible.

The generated file deliberately includes every tricky row from
SPEC.md:

| Tricky row | Where in orders.csv |
|---|---|
| A day with paid orders | 2026-11-01 (O001–O004, O007, O024) |
| A day with only refunded orders | 2026-11-02 (O008–O010, O016, O019, O020) |
| A tie for best seller | 2026-11-03: Apple (5) vs Banana (5) → Apple |
| `unit_price=abc` | O005 |
| `date=30/11/2026` (invalid format) | O006 |
| Arabic customer names | O001, O003, O007, O015, O023, O029 |
| Paid row with an Arabic customer | O001, O007, O015, O029 |

## Run the module
```bash
python daily_sales.py orders.csv
```
Prints one line per calendar day, oldest first:
```text
2026-11-01: 6 paid orders, 675.19 EGP, best seller: Apple (5)
2026-11-02: 0 paid orders, 0.00 EGP, best seller: -
2026-11-03: 2 paid orders, 505.35 EGP, best seller: Apple (5)
2026-11-04: 1 paid orders, 481.56 EGP, best seller: Headphones (4)
2026-11-05: 2 paid orders, 602.79 EGP, best seller: Notebook (13)
2026-11-06: 4 paid orders, 972.92 EGP, best seller: Banana (13)
2026-11-07: 2 paid orders, 44.23 EGP, best seller: Banana (2)
```

Days with rows but no paid orders still appear with 0 paid orders, 0.00 EGP, best seller: -.

Warnings (`bad date` / `bad qty` / `bad unit_price`) go to stderr:
```text
WARNING: order_id=O005: bad unit_price
WARNING: order_id=O006: bad date
```

Exit code: `0` if no warnings, `1` if at least one row produced a
warning. **The generated dataset triggers the `1` path via O005 and
O006** — running `python daily_sales.py orders.csv` on the shipped
file exits with `1` even though the output on stdout is complete.
This is intentional: the spec treats bad rows as "partial success,
but signal it."


## Run the tests
```bash
pytest tests/ -v
```
12 tests. Expected output ends with:
```text
12 passed in ~0.8s
```

The tests were written before the module existed, so they exercise
the CLI contract (stdout, stderr, exit code) via subprocess — the
module's internal function names are not part of the test contract.

## Test coverage:

| Test | What it checks |
|---|---|
| `test_simple_paid_day` | Basic aggregation and output format |
| `test_multiple_paid_rows_aggregate` | Sums multiple paid rows for the same day |
| `test_money_shown_with_exactly_two_decimals` | Decimal math, `0.30 EGP` not `0.3000000...` |
| `test_refunded_only_day_still_appears` | Day with rows but no paid orders → `0, 0.00, -` |
| `test_tie_best_seller_alphabetical` | Alphabetical tie-break (Apple < Banana) |
| `test_bad_unit_price_warns_and_exit1` | Warning + exit 1 + good rows survive |
| `test_bad_date_warns_and_exit1` | `30/11/2026` rejected, exit 1 |
| `test_bad_qty_warns` | `qty=0` rejected, exit 1 |
| `test_empty_file_no_output_exit0` | Header-only file → no output, exit 0 |
| `test_arabic_customer_name_is_read_correctly` | UTF-8 customer name survives |
| `test_days_sorted_oldest_first` | Output is sorted by date, not insertion order |
| `test_status_case_insensitive` | `PAID` treated the same as `paid` |


## Project layout

```text
.
├── SPEC.md                        # the spec, written before any code
├── .github/
│   └── copilot-instructions.md    # rules given to Copilot
├── make_data.py                   # generates orders.csv (seeded)
├── orders.csv                     # synthetic data (30 rows)
├── daily_sales.py                 # the module (~106 lines)
├── tests/
│   └── check.py                   # 12 tests, written before the module
├── PROMPTS.md                     # every Copilot prompt + outcome
├── CRITIQUE.md                    # review of Copilot's code
└── README.md                      # this file
```
## Design notes
Money is Decimal, not float. Decimal("0.10") * 3 is exactly
Decimal("0.30"); 0.1 * 3 in float is 0.30000000000000004. The
output is quantized to 2 decimals with ROUND_HALF_UP at display time.

CSV is read with encoding="utf-8-sig". Plain "utf-8" works for
our generated file, but a CSV saved from Excel as "CSV UTF-8" starts
with a BOM, which would corrupt the first column name. utf-8-sig
strips it silently.

Bad rows are never silently dropped. Each bad row prints a warning
to stderr and the process exits with code 1 at the end, so callers
can detect partial success.

Only paid rows count. Status is compared after .strip().lower()
so PAID, paid and paid are equivalent. Refunded rows still
appear as "a day that has rows" (so the day shows 0, 0.00, -).

Tie-break for best seller is alphabetical, implemented as
min(quantities.items(), key=lambda kv: (-kv[1], kv[0])) — highest
qty wins, then lexicographically smallest product name.

## Known limitations
No command-line flags. The module accepts exactly one argument
(the CSV path). Missing or extra arguments raise IndexError /
TypeError rather than a friendly usage message. This is deliberate:
the spec asked for a minimal CLI, and adding a flag parser would be
scope creep.

No streaming. The whole CSV is loaded into memory before
aggregation. Fine for daily reports (thousands of rows); would need
rework for millions.

Dates are printed in ISO format only (YYYY-MM-DD). No locale
formatting.

References
SPEC.md — requirements, rules, and 7 input → output checks

CRITIQUE.md — what Copilot got right, wrong, and what I changed

PROMPTS.md — every prompt sent to Copilot, with mode and outcome

.github/copilot-instructions.md — the 5-line rules file
