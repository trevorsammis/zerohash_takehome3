# Epic Trading — Reconciliation Tool

Identifies discrepancies between an internal trade ledger (`JSON`) and a bank end-of-day settlement report (`CSV`).

---

## Files

| File | Description |
|---|---|
| `reconcile_trades.py` | The reconciliation script |
| `internal_ledger.json` | Internal source of truth (trades) |
| `bank_settlement.csv` | Bank end-of-day settlement report |

---

## Requirements

- Python 3.6+
- No third-party dependencies — stdlib only (`json`, `csv`, `sys`, `pathlib`)

---

## Usage

```bash
# Default (expects files in the same directory)
python3 reconcile_trades.py

# Explicit file paths
python3 reconcile_trades.py internal_ledger.json bank_settlement.csv

# Any two paths
python3 reconcile_trades.py /path/to/ledger.json /path/to/settlement.csv
```

The script exits with code `0` if no discrepancies are found, and `1` if any issues are detected — making it safe to use in CI pipelines.

---

## Matching Logic

```
Expected bank settlement = (quantity × price) + fee
```

- `trade_id` is the primary key joining both files
- Both directions are checked: ledger → bank **and** bank → ledger
- Blank/malformed rows in the CSV are skipped automatically

---

## Discrepancy Types

| Type | Description |
|---|---|
| **Amount mismatch** | Trade exists in both files but settled amount differs from expected |
| **Missing from bank** | Trade exists in ledger but has no corresponding bank record |
| **Missing from ledger** | Bank record exists with no matching trade in the ledger |

---

## Output

```
══════════════════════════════════════════════════════════════
  Epic Trading — Reconciliation Report
══════════════════════════════════════════════════════════════

  AMOUNT MISMATCHES  (2 found)
  ──────────────────────────────────────────────────────────
  TRD-002
    Ledger  : 5 x $700.00 + $10.00 fee = $3,510.00
    Bank    : $3,500.00
    Delta   : -$10.00

  TRD-014
    Ledger  : 10 x $55.00 + $10.00 fee = $560.00
    Bank    : $500.00
    Delta   : -$60.00

  IN LEDGER / NOT IN BANK  (1 found)
  ──────────────────────────────────────────────────────────
  TRD-011
    Ledger  : 100 x $30.00 + $10.00 fee = $3,010.00
    Bank    : NOT FOUND

  IN BANK / NOT IN LEDGER  (1 found)
  ──────────────────────────────────────────────────────────
  TRD-019
    Bank    : $500.00
    Ledger  : NOT FOUND

══════════════════════════════════════════════════════════════
  SUMMARY: 4 issue(s) found
    Amount mismatches      : 2
    Missing from bank      : 1
    Missing from ledger    : 1
══════════════════════════════════════════════════════════════
```

### Findings

| Trade ID | Issue | Detail |
|---|---|---|
| `TRD-002` | Amount mismatch | Ledger expects $3,510.00; bank settled $3,500.00 (delta: **-$10.00**) |
| `TRD-014` | Amount mismatch | Ledger expects $560.00; bank settled $500.00 (delta: **-$60.00**) |
| `TRD-011` | Missing from bank | INTC trade (100 × $30.00 + $10 fee = $3,010.00) has no bank record |
| `TRD-019` | Missing from ledger | Bank shows a $500.00 settlement with no corresponding ledger entry |
