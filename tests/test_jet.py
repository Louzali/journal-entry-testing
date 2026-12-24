import pandas as pd

from jet import sample, tests


def flagged(df, name):
    ex = tests.run_all(df)
    return set(ex.loc[ex.test == name, "je_id"])


def test_planted_exceptions_are_found():
    df = sample.generate(n_entries=400)
    ids = df.je_id.unique()
    assert set(ids[10:18]) <= flagged(df, "T2 Weekend posting")
    assert set(ids[30:34]) == flagged(df, "T4 Unauthorised user")
    assert set(ids[60:70]) <= flagged(df, "T3 Entered after year end")
    assert set(ids[80:90]) <= flagged(df, "T5 Round amount")
    assert set(ids[100:106]) <= flagged(df, "T6 Just below approval limit")
    assert flagged(df, "T1 Unbalanced entry") == {"JE000200"}


def test_benford_expected_distribution():
    table, p = tests.benford(pd.Series([123.0, 456.0, 1_000.0, 19.0]))
    assert abs(table.expected_pct.sum() - 1) < 0.001
    assert table.loc[table.digit == 1, "observed"].item() == 3


def test_completeness_reconciliation():
    gl = pd.DataFrame({"account": ["1000", "1000", "4000"], "debit": [100.0, 0, 0], "credit": [0, 30.0, 70.0]})
    tb = pd.DataFrame({"account": ["1000", "4000"], "tb_movement": [70.0, -60.0]})
    rec = tests.completeness(gl, tb).set_index("account")
    assert rec.loc["1000", "difference"] == 0
    assert rec.loc["4000", "difference"] == -10
