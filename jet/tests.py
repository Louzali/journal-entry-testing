"""Journal entry tests (CAATs). Each test returns the flagged journal IDs and a reason."""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass
class Params:
    year_end: str = "2025-12-31"
    approval_limit: float = 10_000.0
    below_limit_band: float = 0.05
    round_amount_unit: float = 1_000.0
    authorised_users: tuple = ("alim", "btan", "cwong", "dlee", "eng")
    keywords: tuple = ("manual", "adj", "reversal", "per cfo", "override", "plug")


def _je(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby("je_id")
    return pd.DataFrame({
        "posting_date": g["posting_date"].first(), "entry_date": g["entry_date"].first(),
        "user": g["user"].first(), "description": g["description"].first(),
        "total_debit": g["debit"].sum().round(2), "total_credit": g["credit"].sum().round(2),
    })


def run_all(df: pd.DataFrame, p: Params = Params()) -> pd.DataFrame:
    df = df.copy()
    for c in ("posting_date", "entry_date"):
        df[c] = pd.to_datetime(df[c])
    je = _je(df)
    ye = pd.Timestamp(p.year_end)
    checks = {
        "T1 Unbalanced entry": (je.total_debit - je.total_credit).abs() > 0.01,
        "T2 Weekend posting": je.posting_date.dt.day_of_week >= 5,
        "T3 Entered after year end": (je.posting_date <= ye) & (je.entry_date > ye),
        "T4 Unauthorised user": ~je.user.isin(p.authorised_users),
        "T5 Round amount": (je.total_debit >= p.round_amount_unit) & (je.total_debit % p.round_amount_unit == 0),
        "T6 Just below approval limit": je.total_debit.between(p.approval_limit * (1 - p.below_limit_band), p.approval_limit, inclusive="left"),
        "T7 Suspicious description": je.description.str.lower().str.contains("|".join(p.keywords), regex=True),
    }
    flags = [pd.DataFrame({"je_id": je.index[m], "test": name}) for name, m in checks.items()]
    out = pd.concat(flags, ignore_index=True).merge(je, left_on="je_id", right_index=True)
    return out.sort_values(["test", "je_id"]).reset_index(drop=True)


def benford(amounts: pd.Series) -> tuple[pd.DataFrame, float]:
    """First-digit Benford comparison with a chi-square goodness-of-fit p-value."""
    a = amounts[amounts >= 10].abs()
    first = a.astype(str).str.lstrip("0.").str[0].astype(int)
    observed = first.value_counts().reindex(range(1, 10), fill_value=0)
    expected_p = np.log10(1 + 1 / np.arange(1, 10))
    table = pd.DataFrame({"digit": range(1, 10), "observed": observed.values,
                          "observed_pct": (observed / observed.sum()).round(4).values,
                          "expected_pct": expected_p.round(4)})
    _, pval = stats.chisquare(observed.values, expected_p * observed.sum())
    return table, float(pval)


def completeness(df: pd.DataFrame, trial_balance: pd.DataFrame) -> pd.DataFrame:
    """Roll the journal lines forward per account and compare with the client's trial balance."""
    movement = df.groupby("account").apply(lambda g: round(g.debit.sum() - g.credit.sum(), 2), include_groups=False).rename("gl_movement")
    tb = trial_balance.set_index("account")["tb_movement"]
    rec = pd.concat([movement, tb], axis=1).fillna(0)
    rec["difference"] = (rec.gl_movement - rec.tb_movement).round(2)
    return rec.reset_index()
