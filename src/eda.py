"""Development exploration restricted to orders in the training partition."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from .paths import RAW, CLEAN, CHARTS, REPORTS
from .prepare import load_pairs, csv_text


def save(fig, name):
    fig.tight_layout()
    fig.savefig(CHARTS / name, dpi=155, bbox_inches="tight")
    plt.close(fig)


def eda():
    train = load_pairs("train")
    ids = set(train.work_id)
    def subset(folder, stem):
        d = csv_text(folder / (stem + ".csv"))
        return d.loc[d.work_id.isin(ids)].copy()

    checks = []
    for name, key in [("work_orders", "line_id"), ("invoices", "item_id")]:
        raw = subset(RAW, name)
        print(name, raw.shape, "\n", raw.head(2).to_string(index=False))
        print(raw.dtypes)
        for col in raw:
            checks.append(dict(table=name, column=col, rows=len(raw),
                               blanks=int(raw[col].str.strip().eq("").sum()),
                               duplicate_rows=int(raw.duplicated().sum()),
                               repeated_line_ids=int(raw[key].duplicated().sum())))
    pd.DataFrame(checks).to_csv(REPORTS / "quality_train.csv", index=False)
    w, i = subset(CLEAN, "work_orders"), subset(CLEAN, "invoices")
    for frame, cols in [(w, ["max_qty", "prior_qty", "approved_rate"]), (i, ["qty", "rate", "amount"])]:
        frame[cols] = frame[cols].apply(pd.to_numeric, errors="raise")
        if not np.isfinite(frame[cols].to_numpy()).all():
            raise ValueError("Non-finite numeric data.")
    i.groupby("uom")[["qty", "rate", "amount"]].describe().to_csv(REPORTS / "statistics_train.csv")
    totals = i.groupby("invoice_id", as_index=False).amount.sum()
    totals.to_csv(REPORTS / "invoice_values_train.csv", index=False)
    categories = w.description.value_counts().rename_axis("activity").reset_index(name="lines")
    categories.to_csv(REPORTS / "activities_train.csv", index=False)
    sns.set_theme(style="whitegrid", context="notebook")
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.barplot(data=categories, y="activity", x="lines", color="#117D78", ax=ax)
    ax.set(title="Approved activities in training orders", xlabel="Work-order lines", ylabel="")
    save(fig, "activities.png")
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))
    sns.boxplot(data=i, x="uom", y="qty", ax=axes[0], color="#8DD4BF")
    sns.boxplot(data=i, x="uom", y="rate", ax=axes[1], color="#6B9FD4")
    sns.histplot(data=totals, x="amount", bins=8, ax=axes[2], color="#246179")
    axes[0].set(xlabel="Billed unit", ylabel="Quantity", title="Quantity by unit")
    axes[1].set(xlabel="Billed unit", ylabel="INR per billed unit", title="Rate by unit")
    axes[2].set(xlabel="Invoice amount in INR", title="Invoice value")
    save(fig, "billing.png")
    # Use known training links for an audit exercise only, never as model inputs.
    actual = train.loc[train.label == 1, ["item_id", "line_id"]]
    linked = i.merge(actual, on="item_id", how="left").merge(w, on="line_id", how="left",
                                                             suffixes=("_inv", "_wo"))
    found = linked.line_id.notna()
    compatible = found & linked.uom_inv.eq(linked.uom_wo)
    counts = pd.Series({
        "No labeled item": (~found).sum(),
        "Unit differs": (found & ~compatible).sum(),
        "Rate differs": (compatible & linked.rate.ne(linked.approved_rate)).sum(),
        "Above balance": (compatible & (linked.qty > linked.max_qty-linked.prior_qty)).sum(),
        "Arithmetic": (~np.isclose(linked.amount, linked.qty * linked.rate, rtol=0, atol=0.005)).sum(),
    }, name="count")
    counts.to_csv(REPORTS / "signals_train.csv")
    fig, ax = plt.subplots(figsize=(8, 4))
    counts.plot.barh(ax=ax, color="#C36532")
    ax.set(title="Potential issues using training labels", xlabel="Lines, flags may overlap")
    save(fig, "signals.png")
    print("Training-only summaries in reports/ and charts in visualizations/.")
