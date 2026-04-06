#!/usr/bin/env python3
"""
reconcile_trades.py
Epic Trading — Internal Ledger vs Bank Settlement Reconciliation Tool

Usage:
    python3 reconcile_trades.py [ledger.json] [settlement.csv]

Defaults:
    python3 reconcile_trades.py internal_ledger.json bank_settlement.csv
"""

import json
import csv
import sys
from pathlib import Path


# ── ANSI colours (disabled on Windows or when piped) ──────────────────────────
def supports_colour():
    return sys.stdout.isatty() and sys.platform != "win32"

RED    = "\033[91m" if supports_colour() else ""
YELLOW = "\033[93m" if supports_colour() else ""
GREEN  = "\033[92m" if supports_colour() else ""
CYAN   = "\033[96m" if supports_colour() else ""
BOLD   = "\033[1m"  if supports_colour() else ""
RESET  = "\033[0m"  if supports_colour() else ""


# ── Loaders ───────────────────────────────────────────────────────────────────

def load_ledger(path: str) -> dict:
    """
    Parse internal_ledger.json.
    Returns {trade_id: {"expected": float, "detail": str}}
    Expected settlement = (quantity * price) + fee
    """
    with open(path) as f:
        records = json.load(f)

    ledger = {}
    for r in records:
        tid      = r["trade_id"].strip()
        expected = round(r["quantity"] * r["price"] + r["fee"], 2)
        detail   = (f'{r["quantity"]} x ${r["price"]:,.2f} + '
                    f'${r["fee"]:,.2f} fee = ${expected:,.2f}')
        ledger[tid] = {"expected": expected, "detail": detail}
    return ledger


def load_bank(path: str) -> dict:
    """
    Parse bank_settlement.csv.
    Returns {trade_id: amount_settled}  — skips blank rows.
    """
    bank = {}
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            tid = row.get("trade_id", "").strip()
            amt = row.get("amount_settled", "").strip()
            if not tid or not amt:          # skip blank/malformed rows
                continue
            bank[tid] = round(float(amt), 2)
    return bank


# ── Reconciliation logic ───────────────────────────────────────────────────────

def reconcile(ledger: dict, bank: dict) -> dict:
    results = {
        "mismatches": [],       # in both files but amounts differ
        "missing_from_bank": [], # in ledger only
        "missing_from_ledger": [],# in bank only
    }

    all_ids = sorted(set(ledger) | set(bank))

    for tid in all_ids:
        in_ledger = tid in ledger
        in_bank   = tid in bank

        if in_ledger and in_bank:
            expected = ledger[tid]["expected"]
            settled  = bank[tid]
            delta    = round(settled - expected, 2)
            if delta != 0:
                results["mismatches"].append({
                    "trade_id": tid,
                    "expected": expected,
                    "settled":  settled,
                    "delta":    delta,
                    "detail":   ledger[tid]["detail"],
                })

        elif in_ledger and not in_bank:
            results["missing_from_bank"].append({
                "trade_id": tid,
                "expected": ledger[tid]["expected"],
                "detail":   ledger[tid]["detail"],
            })

        else:  # in bank only
            results["missing_from_ledger"].append({
                "trade_id": tid,
                "settled":  bank[tid],
            })

    return results


# ── Pretty printer ─────────────────────────────────────────────────────────────

def print_report(results: dict) -> None:
    mismatches  = results["mismatches"]
    miss_bank   = results["missing_from_bank"]
    miss_ledger = results["missing_from_ledger"]

    total_issues = len(mismatches) + len(miss_bank) + len(miss_ledger)

    print(f"\n{BOLD}{'═'*62}{RESET}")
    print(f"{BOLD}  Epic Trading — Reconciliation Report{RESET}")
    print(f"{BOLD}{'═'*62}{RESET}\n")

    # ── Amount mismatches ──────────────────────────────────────────
    header = f"  AMOUNT MISMATCHES  ({len(mismatches)} found)"
    colour = RED if mismatches else GREEN
    print(f"{BOLD}{colour}{header}{RESET}")
    print(f"  {'─'*58}")
    if mismatches:
        for m in mismatches:
            sign = "+" if m["delta"] > 0 else ""
            print(f"  {BOLD}{m['trade_id']}{RESET}")
            print(f"    Ledger  : {m['detail']}")
            print(f"    Bank    : ${m['settled']:,.2f}")
            print(f"    Delta   : {YELLOW}{sign}${m['delta']:,.2f}{RESET}\n")
    else:
        print(f"  {GREEN}All matched amounts are consistent.{RESET}\n")

    # ── Missing from bank ──────────────────────────────────────────
    header = f"  IN LEDGER / NOT IN BANK  ({len(miss_bank)} found)"
    colour = RED if miss_bank else GREEN
    print(f"{BOLD}{colour}{header}{RESET}")
    print(f"  {'─'*58}")
    if miss_bank:
        for m in miss_bank:
            print(f"  {BOLD}{m['trade_id']}{RESET}")
            print(f"    Ledger  : {m['detail']}")
            print(f"    Bank    : {RED}NOT FOUND{RESET}\n")
    else:
        print(f"  {GREEN}No ledger records missing from bank.{RESET}\n")

    # ── Missing from ledger ────────────────────────────────────────
    header = f"  IN BANK / NOT IN LEDGER  ({len(miss_ledger)} found)"
    colour = RED if miss_ledger else GREEN
    print(f"{BOLD}{colour}{header}{RESET}")
    print(f"  {'─'*58}")
    if miss_ledger:
        for m in miss_ledger:
            print(f"  {BOLD}{m['trade_id']}{RESET}")
            print(f"    Bank    : ${m['settled']:,.2f}")
            print(f"    Ledger  : {RED}NOT FOUND{RESET}\n")
    else:
        print(f"  {GREEN}No bank records missing from ledger.{RESET}\n")

    # ── Summary ────────────────────────────────────────────────────
    print(f"{BOLD}{'═'*62}{RESET}")
    status_colour = RED if total_issues else GREEN
    status_label  = f"{total_issues} issue(s) found" if total_issues else "Clean — no discrepancies"
    print(f"  {BOLD}{status_colour}SUMMARY: {status_label}{RESET}")
    print(f"    Amount mismatches      : {len(mismatches)}")
    print(f"    Missing from bank      : {len(miss_bank)}")
    print(f"    Missing from ledger    : {len(miss_ledger)}")
    print(f"{BOLD}{'═'*62}{RESET}\n")


# ── Entry point ────────────────────────────────────────────────────────────────

def main():
    ledger_path = sys.argv[1] if len(sys.argv) > 1 else "internal_ledger.json"
    bank_path   = sys.argv[2] if len(sys.argv) > 2 else "bank_settlement.csv"

    for p in (ledger_path, bank_path):
        if not Path(p).exists():
            print(f"{RED}Error: file not found — {p}{RESET}", file=sys.stderr)
            sys.exit(1)

    ledger  = load_ledger(ledger_path)
    bank    = load_bank(bank_path)
    results = reconcile(ledger, bank)
    print_report(results)

    # exit 1 if any issues found (useful for CI pipelines)
    total = sum(len(v) for v in results.values())
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()
