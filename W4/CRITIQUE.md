# CRITIQUE — Daily Sales Summary

Built with GitHub Copilot in three modes (Ask → Inline → Agent) following
`SPEC.md`. Copilot's code is committed **as-is** in `5b7f0f8`, `64ca15e`,
`f6cebe8`; my corrections are in `92219cb`. Every claim below points to
the commit it comes from. I did not change `SPEC.md` or `tests/` after
starting to build.

## Commit map

| Commit Hash | What |
|---|---|
| `362dca4` | SPEC.md, copilot-instructions.md, make_data.py |
| `4beca55` | Copilot-generated orders.csv (has O026 on 2026-11-03) |
| `e39f919` | fix(data): moved non-tie rows off 2026-11-03 |
| `9ac5b0a` | tests written from SPEC.md before the module |
| `5b7f0f8` | **Copilot Ask** — `parse_orders` |
| `64ca15e` | **Copilot Inline** — `summarize_by_day` (broken) |
| `f6cebe8` | **Copilot Agent** — `main` + CLI (bypasses summarize_by_day) |
| `92219cb` | **My fixes** — parse_orders returns `(rows, warning_count)`, summarize_by_day rewritten, main uses it |

---

## 1. What Copilot got right

### 1.1 `parse_orders` — UTF-8 with BOM, strict date parsing

Commit `5b7f0f8`. Copilot used `encoding="utf-8-sig"` (not just `utf-8`)
and added a strict date check that the spec did not require:

```python
parsed_date = datetime.strptime(
    (row.get("date") or "").strip(), "%Y-%m-%d"
).date()
if parsed_date.isoformat() != (row.get("date") or "").strip():
    bad_fields.append("bad date")
```
**How I know:** a manual probe with `30/11/2026` and `2026-11-01`
printed `WARNING: order_id=O003: bad date` for the first and returned
`datetime.date(2026, 11, 1)` for the second. `strptime` alone accepts
`2026-1-1`; the `isoformat()` round-trip check rejects it.


### 1.2 `parse_orders` — `is_finite()` guard on price

Commit `5b7f0f8`. Not in the spec — Copilot added it on its own:

```python
unit_price = Decimal((row.get("unit_price") or "").strip())
if not unit_price.is_finite() or unit_price <= 0:
    bad_fields.append("bad unit_price")
```

**How I know:** a probe with `unit_price="abc"` printed
`WARNING: order_id=O002: bad unit_price` and was skipped; `unit_price="100.00"`
came back as `Decimal('100.00')`. `is_finite()` blocks `NaN`/`inf`,
which `Decimal()` accepts by default.

### 1.3 `main` — correct tie-break using `min(-qty, name)`

Commit `f6cebe8`. When Copilot rewrote the aggregation inside `main`,
it got the alphabetical tie-break right in one line:

```python
best_seller, quantity = min(
    product_quantities.items(),
    key=lambda item: (-item[1], item[0]),
)
```

**How I know:** `test_tie_best_seller_alphabetical` (Apple 5 vs Banana 5)
passes — output is `best seller: Apple (5)`.

### 1.4 `main` — `Decimal` + `ROUND_HALF_UP` on display

Commit `f6cebe8`. Revenue is quantized before printing:

```python
revenue = sum(...).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```

**How I know:** `test_money_shown_with_exactly_two_decimals` (3 × 0.10)
prints `0.30 EGP`, not `0.30000000000000004`.

---

## 2. What Copilot got wrong

### 2.1 `summarize_by_day` groups by `.day` — looks right, gives a wrong result

Commit `64ca15e`:

```python
day = order["date"].day          # an int, not a date
```

| Field | Content |
|---|---|
| **Problem** | Keys the summary on day-of-month, dropping month and year. Orders on different months with the same day-of-month are merged. |
| **Input that showed it** | Two orders: `2026-11-03` and `2026-12-03` |
| **Expected vs got** | Expected: 2 entries. Got: 1 entry keyed by `3` |
| **How I found it** | Probe 1 — printed the dict and saw a single key |
| **Why it matters** | December revenue silently merges into November. No warning, no error. Ships undetected on single-month data. |

### 2.2 `summarize_by_day` counts every row — no `paid` filter

Commit `64ca15e`. `total_orders += 1` runs for refunded rows too.

| Field | Content |
|---|---|
| **Problem** | Refunded orders are counted as paid and their money added to revenue. |
| **Input that showed it** | One row: `qty=3, unit_price=50.00, refunded` |
| **Expected vs got** | Expected: `0 orders, 0.00`. Got: `1 order, 150.00` |
| **How I found it** | Probe 2 — refunded-only day returned `total_orders: 1` |
| **Why it matters** | Every refund inflates daily revenue. On real data the report is unusable. |

### 2.3 `summarize_by_day` returns no `best_seller`

Commit `64ca15e`. The function returns only `total_orders`, `total_qty`,
`total_revenue`. The required `best_seller` / `best_qty` are missing, and
there's no per-product accumulator — the alphabetical tie-break is
impossible to implement from the returned shape.

| Field | Content |
|---|---|
| **Problem** | Two required output fields dropped entirely. |
| **Input that showed it** | Two paid rows: Banana 5, Apple 5 on the same day |
| **Expected vs got** | Expected: `best_seller: "Apple"`. Got: no such key |
| **How I found it** | Probe 3 — `KeyError` when accessing `best_seller` |
| **Why it matters** | Best seller is the report's headline number. Missing it makes the output useless. |

### 2.4 `summarize_by_day` returns `dict` keyed by `int`, no `sorted()`

Commit `64ca15e`. Signature is `-> dict`, keys are `int`. The spec wants a
list of days, oldest first, keyed by `date`.

| Field | Content |
|---|---|
| **Problem** | Wrong return shape + wrong ordering. `dict` preserves insertion order, not date order. |
| **Input that showed it** | Rows on `2026-11-05`, `2026-11-01`, `2026-11-03` (in that order in the CSV) |
| **Expected vs got** | Expected: 01, 03, 05. Got: 05, 01, 03 |
| **How I found it** | Read the signature (`-> dict`) and the missing `sorted()` call. The test `test_days_sorted_oldest_first` will catch it once `main` exists (commit `f6cebe8`); I confirmed it by reading `main`'s inline `sorted()` — Copilot's inline rewrite sorts correctly, which proves it knew the function should sort but didn't put it there. |
| **Why it matters** | Unordered daily reports are hard to read and break any downstream chart. |

### 2.5 `parse_orders` joins multiple bad fields with `|`

Commit `5b7f0f8`:

```python
print(f"WARNING: order_id={order_id}: " + " | ".join(bad_fields), file=sys.stderr)
```

| Field | Content |
|---|---|
| **Problem** | Spec says reason is **one of** `bad date` / `bad qty` / `bad unit_price`. Multi-bad rows emit a joined string not in the spec. |
| **Input that showed it** | A row with `qty=0` and `unit_price=abc` |
| **Expected vs got** | Expected: `WARNING: order_id=X: bad qty`. Got: `WARNING: order_id=X: bad qty \| bad unit_price` |
| **How I found it** | Read the code, confirmed with a manual run |
| **Why it matters** | Any monitoring that parses warnings fails on the `\|` rows. Two shapes of the same warning is a support nightmare. |

### 2.6 `parse_orders` returns only rows — no warning signal

Commit `5b7f0f8`. Returns `list[dict]`, so the caller cannot know whether
a warning was printed. The spec's "exit 1 if any warning" rule is
impossible to implement from the return value.

| Field | Content |
|---|---|
| **Problem** | Return type hides a side effect that `main` needs. |
| **Input that showed it** | Manual probe: `parse_orders` printed two warnings and returned one row — nothing in the return value flagged the warnings. |
| **Expected vs got** | The spec requires `main` to exit 1 if any warning was printed, so the design needs *some* way for `main` to know. Copilot's signature returns `list[dict]` only — no signal. Got: `list[dict]`. |
| **How I found it** | Read the signature, traced the return value. |
| **Why it matters** | `main` cannot implement the exit-code rule without a workaround. |

### 2.7 `main` bypassed `summarize_by_day` instead of fixing it (architectural)

Commit `f6cebe8`. This is the most important problem. `main` does:

```python
summarize_by_day(orders)          # result discarded
orders_by_date = {}                # reimplemented from scratch
for order in orders:
    orders_by_date.setdefault(order["date"], []).append(order)
```

Copilot called the broken function, threw away its result, and rewrote
the logic inline. The tests pass because the inline logic is correct —
but `summarize_by_day` is still on disk, still broken, still exported.

| Field | Content |
|---|---|
| **Problem** | All 12 tests pass while a broken function ships in the same file. |
| **Input that showed it** | Calling `summarize_by_day` directly (Probes 1–3) still returns the wrong shape/results — but `pytest` is green. |
| **How I found it** | Read the `main` code and noticed the discarded result. |
| **Why it matters** | "All tests green" hid the bug. Any future caller of `summarize_by_day` gets months merged, refunds counted, no best seller. If I had trusted the green checkmarks I would have shipped this. |

### 2.8 `main` used `redirect_stderr` + `StringIO` to count warnings

Commit `f6cebe8`:

```python
warning_output = StringIO()
with redirect_stderr(warning_output):
    orders = parse_orders(path)
warnings = warning_output.getvalue()
```

A workaround for 2.6. It captures *any* stderr write — including debug
prints, not just warnings — and buffers all of them in memory. The fix
belongs in `parse_orders` returning a count, not in `main` scraping stderr.

---

## 3. What I had to change

All changes in `92219cb` (the commit immediately after Copilot's `f6cebe8`).

| # | Change | Fixes | How I checked | Commit |
|---|---|---|---|---|
| 1 | `parse_orders` returns `(list[dict], int)`; emits a single `bad <field>` per row | 2.5, 2.6 | `pytest` — all 12 pass; manual probe with a two-bad-field row prints one reason | `92219cb` |
| 2 | `summarize_by_day` rewritten: group by `date`, filter `paid`, accumulate per product, `best_seller` via `min(key=(-qty, name))`, return `list[dict]` sorted | 2.1, 2.2, 2.3, 2.4 | `pytest` — all 12 pass; probes 1–3 now return 2 entries / `0`-`0.00` / `Apple` | `92219cb` |
| 3 | `main` calls `summarize_by_day(orders)` for its result; no duplicated logic; no `redirect_stderr` | 2.7, 2.8 | `pytest` — all 12 pass | `92219cb` |

---

## 4. Reflection

I would trust Copilot next time with **parsing code** — it picked
`utf-8-sig` and added an `is_finite()` guard I hadn't asked for. I would
**not** trust it with **aggregation rules**: it lost month/year via
`.day`, skipped the `paid` filter, and dropped `best_seller`. The
lesson from `f6cebe8` is that green tests ≠ working code — Copilot
bypassed its own broken function rather than fix it, and only reading
the diff caught it. One line for the rules file: **"When summarizing by
date, group by the `date` object, never by a field of it; `main` must
call the summarizer, never reimplement it."**