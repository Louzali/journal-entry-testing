"""Generate a general-ledger journal entry population for FY2025 with planted exceptions."""
from pathlib import Path

import numpy as np
import pandas as pd

ACCOUNTS = {"1000": "Cash", "1100": "Accounts receivable", "2000": "Accounts payable",
            "4000": "Revenue", "5000": "Cost of sales", "6100": "Salaries", "6200": "Rent",
            "6300": "Travel", "6900": "Miscellaneous expense", "3000": "Retained earnings"}
USERS = ["alim", "btan", "cwong", "dlee", "eng"]


def generate(n_entries: int = 6_000, seed: int = 13) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    days = pd.bdate_range("2025-01-01", "2025-12-31")
    for je in range(1, n_entries + 1):
        date = days[int(rng.integers(0, len(days)))]
        amount = float(np.round(np.exp(rng.normal(7, 1.6)), 2))   # log-normal: Benford-like
        dr, cr = rng.choice(list(ACCOUNTS), 2, replace=False)
        user = str(rng.choice(USERS))
        base = {"je_id": f"JE{je:06d}", "posting_date": date, "entry_date": date, "user": user,
                "description": "Routine posting", "source": rng.choice(["AP", "AR", "GL", "PAY"])}
        rows.append({**base, "account": dr, "debit": amount, "credit": 0.0})
        rows.append({**base, "account": cr, "debit": 0.0, "credit": amount})
    df = pd.DataFrame(rows)

    def plant(idx, **changes):
        ids = df["je_id"].unique()[idx]
        for k, v in changes.items():
            df.loc[df.je_id.isin(ids), k] = v

    plant(slice(10, 18), posting_date=pd.Timestamp("2025-06-14"), entry_date=pd.Timestamp("2025-06-14"))  # Saturday
    plant(slice(30, 34), user="tempadmin")                                                                  # unauthorised user
    plant(slice(50, 56), description="manual adj per CFO")
    plant(slice(60, 70), entry_date=pd.Timestamp("2026-01-12"))                                             # posted after year end
    for k, jid in enumerate(df["je_id"].unique()[80:90]):                                                   # round amounts
        df.loc[df.je_id == jid, ["debit", "credit"]] = df.loc[df.je_id == jid, ["debit", "credit"]].where(lambda x: x == 0, 50_000.0)
    for jid in df["je_id"].unique()[100:106]:                                                               # just below 10k approval limit
        df.loc[df.je_id == jid, ["debit", "credit"]] = df.loc[df.je_id == jid, ["debit", "credit"]].where(lambda x: x == 0, 9_950.0)
    unbalanced = df.index[(df.je_id == "JE000200") & (df.credit > 0)]
    df.loc[unbalanced, "credit"] += 125.0
    df["account_name"] = df["account"].map(ACCOUNTS)
    return df


if __name__ == "__main__":
    Path("data").mkdir(exist_ok=True)
    df = generate()
    df.to_csv("data/journal_entries.csv", index=False)
    print(f"{df.je_id.nunique():,} journal entries, {len(df):,} lines -> data/journal_entries.csv")
