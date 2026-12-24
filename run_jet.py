"""Run the journal entry tests and write an audit workpaper (Excel) plus a Benford chart."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from jet import sample, tests  # noqa: E402

DATA, OUT = Path("data"), Path("outputs")


def main() -> None:
    src = DATA / "journal_entries.csv"
    if not src.exists():
        DATA.mkdir(exist_ok=True)
        sample.generate().to_csv(src, index=False)
    df = pd.read_csv(src, dtype={"account": str})
    params = tests.Params()
    exceptions = tests.run_all(df, params)
    debits = df.loc[df.debit > 0, "debit"]
    btable, pval = tests.benford(debits)
    # Client trial balance (here derived from the ledger with one planted difference)
    tb = df.groupby("account").apply(lambda g: round(g.debit.sum() - g.credit.sum(), 2), include_groups=False).rename("tb_movement").reset_index()
    tb.loc[tb.account == "6900", "tb_movement"] += 1_500
    rec = tests.completeness(df, tb)

    summary = (exceptions.groupby("test")
               .agg(entries=("je_id", "nunique"), value=("total_debit", "sum")).reset_index())
    population = pd.DataFrame([
        ["Journal entries tested", df.je_id.nunique()], ["Journal lines", len(df)],
        ["Total debits", round(df.debit.sum(), 2)], ["Entries flagged by at least one test", exceptions.je_id.nunique()],
        ["Benford chi-square p-value", round(pval, 4)],
        ["Accounts with TB differences", int((rec.difference != 0).sum())],
    ], columns=["Item", "Value"], dtype=object)
    params_df = pd.DataFrame(vars(params).items(), columns=["Parameter", "Value"]).astype(str)

    OUT.mkdir(exist_ok=True)
    with pd.ExcelWriter(OUT / "JET_workpaper_FY2025.xlsx", engine="openpyxl") as xl:
        population.to_excel(xl, sheet_name="Summary", index=False)
        summary.to_excel(xl, sheet_name="Summary", index=False, startrow=len(population) + 2)
        params_df.to_excel(xl, sheet_name="Parameters", index=False)
        exceptions.to_excel(xl, sheet_name="Exceptions", index=False)
        btable.to_excel(xl, sheet_name="Benford", index=False)
        rec.to_excel(xl, sheet_name="TB reconciliation", index=False)
        for ws in xl.book.worksheets:
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = max(12, min(40, max(len(str(c.value or "")) for c in col) + 2))

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.bar(btable.digit, btable.observed_pct, label="Observed")
    ax.plot(btable.digit, btable.expected_pct, "o-", color="black", label="Benford expected")
    ax.set_xticks(range(1, 10)); ax.set_xlabel("First digit"); ax.set_ylabel("Share of debit lines")
    ax.set_title(f"First-digit test (chi-square p = {pval:.3f})"); ax.legend()
    fig.tight_layout(); fig.savefig(OUT / "benford.png", dpi=130)

    print(population.to_string(index=False))
    print("\n" + summary.to_string(index=False))
    print(f"\nWorkpaper -> {OUT / 'JET_workpaper_FY2025.xlsx'}")


if __name__ == "__main__":
    main()
