import subprocess
import sys
from pathlib import Path

import pytest

MODULE = Path(__file__).resolve().parent.parent / "daily_sales.py"
HEADER = "order_id,date,customer,product,qty,unit_price,status\n"


def run_module(tmp_path, csv_text):
    """Write csv_text to a temp orders.csv, run the module, return (stdout, stderr, code)."""
    csv_file = tmp_path / "orders.csv"
    csv_file.write_text(csv_text, encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(MODULE), str(csv_file)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return proc.stdout, proc.stderr, proc.returncode


# --- 1. Happy path + aggregation ----------------------------------------

def test_simple_paid_day(tmp_path):
    csv = HEADER + "O001,2026-11-01,Alice,Widget,2,100.00,paid\n"
    out, err, code = run_module(tmp_path, csv)
    assert code == 0
    assert err == ""
    # NOTE: spec literally says "N paid orders" — always plural, even for 1.
    assert out.strip() == "2026-11-01: 1 paid orders, 200.00 EGP, best seller: Widget (2)"


def test_multiple_paid_rows_aggregate(tmp_path):
    csv = HEADER + (
        "O001,2026-11-01,Alice,Widget,2,100.00,paid\n"
        "O002,2026-11-01,Bob,Widget,1,50.00,paid\n"
    )
    out, err, code = run_module(tmp_path, csv)
    assert code == 0
    assert out.strip() == "2026-11-01: 2 paid orders, 250.00 EGP, best seller: Widget (3)"


def test_money_shown_with_exactly_two_decimals(tmp_path):
    csv = HEADER + "O001,2026-11-01,Alice,Widget,3,0.10,paid\n"
    out, err, code = run_module(tmp_path, csv)
    # 3 * 0.10 = 0.30 — must display as "0.30" not "0.3000000..." or "0.3"
    assert "0.30 EGP" in out


# --- 2. Day with rows but no paid orders --------------------------------

def test_refunded_only_day_still_appears(tmp_path):
    csv = HEADER + "O001,2026-11-02,Alice,Widget,3,50.00,refunded\n"
    out, err, code = run_module(tmp_path, csv)
    assert code == 0
    assert out.strip() == "2026-11-02: 0 paid orders, 0.00 EGP, best seller: -"


# --- 3. Tie-break -------------------------------------------------------

def test_tie_best_seller_alphabetical(tmp_path):
    csv = HEADER + (
        "O001,2026-11-03,Alice,Banana,5,10.00,paid\n"
        "O002,2026-11-03,Bob,Apple,5,10.00,paid\n"
    )
    out, err, code = run_module(tmp_path, csv)
    assert code == 0
    assert "best seller: Apple (5)" in out  # Apple < Banana alphabetically


# --- 4. Bad rows → warning + exit 1, but good rows still count ----------

def test_bad_unit_price_warns_and_exit1(tmp_path):
    csv = HEADER + (
        "O001,2026-11-04,Alice,Widget,1,10.00,paid\n"
        "O005,2026-11-04,Bob,Widget,1,abc,paid\n"
    )
    out, err, code = run_module(tmp_path, csv)
    assert code == 1
    assert "WARNING: order_id=O005: bad unit_price" in err
    assert "2026-11-04: 1 paid orders, 10.00 EGP" in out  # good row survives


def test_bad_date_warns_and_exit1(tmp_path):
    csv = HEADER + "O006,30/11/2026,Alice,Widget,1,10.00,paid\n"
    out, err, code = run_module(tmp_path, csv)
    assert code == 1
    assert "WARNING: order_id=O006: bad date" in err


def test_bad_qty_warns(tmp_path):
    csv = HEADER + "O007,2026-11-04,Alice,Widget,0,10.00,paid\n"
    out, err, code = run_module(tmp_path, csv)
    assert code == 1
    assert "WARNING: order_id=O007: bad qty" in err


# --- 5. Empty file -----------------------------------------------------

def test_empty_file_no_output_exit0(tmp_path):
    out, err, code = run_module(tmp_path, HEADER)
    assert code == 0
    assert out == ""
    assert err == ""


# --- 6. Encoding -------------------------------------------------------

def test_arabic_customer_name_is_read_correctly(tmp_path):
    csv = HEADER + "O001,2026-11-04,أحمد محمود,Widget,1,99.99,paid\n"
    out, err, code = run_module(tmp_path, csv)
    assert code == 0
    assert "99.99 EGP" in out


# --- 7. Sorting --------------------------------------------------------

def test_days_sorted_oldest_first(tmp_path):
    csv = HEADER + (
        "O001,2026-11-05,Alice,Widget,1,10.00,paid\n"
        "O002,2026-11-01,Bob,Widget,1,10.00,paid\n"
        "O003,2026-11-03,Carol,Widget,1,10.00,paid\n"
    )
    out, err, code = run_module(tmp_path, csv)
    lines = [l for l in out.splitlines() if l.strip()]
    assert lines[0].startswith("2026-11-01:")
    assert lines[1].startswith("2026-11-03:")
    assert lines[2].startswith("2026-11-05:")


# --- 8. Status case-insensitivity ---------------------------------------

def test_status_case_insensitive(tmp_path):
    csv = HEADER + "O001,2026-11-01,Alice,Widget,1,10.00,PAID\n"
    out, err, code = run_module(tmp_path, csv)
    assert code == 0
    assert "1 paid orders" in out