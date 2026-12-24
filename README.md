# Journal Entry Testing (Audit Analytics / CAATs)

An automated journal entry testing routine for a financial-statement audit. It takes a client's full general-ledger export, runs a standard set of risk-based tests over 100% of the population, reconciles the ledger to the trial balance, runs a Benford's Law first-digit test and writes an audit workpaper in Excel.

## Tests

| # | Test | Why it matters |
|---|---|---|
| T1 | Unbalanced entries | Debits ≠ credits point to data or system integrity issues |
| T2 | Weekend postings | Activity outside normal business hours |
| T3 | Entered after year end but dated in the period | Possible window dressing / late adjustments |
| T4 | Posted by users outside the authorised list | Segregation of duties |
| T5 | Round amounts (multiples of 1,000) | Estimates and manual adjustments |
| T6 | Just below the approval limit | Splitting to avoid authorisation |
| T7 | Suspicious keywords in the description | Manual adjustments, overrides, plugs |

Plus a **completeness check** (ledger movement vs trial balance per account) and a **Benford first-digit test** with a chi-square p-value.

Thresholds (year end, approval limit, authorised users, keywords) live in one `Params` object and are printed in the workpaper so the routine is documented and reproducible.

## Run it

```bash
pip install -r requirements.txt
python jet/sample.py   # optional: sample ledger with planted exceptions
python run_jet.py      # outputs/JET_workpaper_FY2025.xlsx and outputs/benford.png
pytest -q
```

To use a real ledger, export it to `data/journal_entries.csv` with the columns `je_id, posting_date, entry_date, user, description, account, debit, credit`.

## Workpaper sheets

Summary · Parameters · Exceptions (every flagged entry with its test) · Benford · TB reconciliation

## Stack

Python, pandas, SciPy (chi-square), matplotlib, Excel (openpyxl), pytest
