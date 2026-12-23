"""CSV reports for the local fictional batch."""
from .paths import REPORTS


def reports(result):
    result.to_csv(REPORTS / "verification.csv", index=False, encoding="utf-8-sig")
    result[["invoice_id", "work_id", "item_id", "description", "proposed", "top",
            "second", "line_id", "matched_description", "status"]].to_csv(
        REPORTS / "matches.csv", index=False)
    for term, name in [("RATE_", "rates"), ("HIGH_QTY", "quantities"), ("AMOUNT_ERROR", "arithmetic")]:
        result.loc[result.status.str.contains(term, regex=False)].to_csv(REPORTS / f"{name}.csv", index=False)
    result.loc[result.status != "OK"].to_csv(REPORTS / "review.csv", index=False)
    summary = result.groupby("status", as_index=False).agg(
        lines=("item_id", "size"), comparable=("potential_delta", "count"),
        signed_inr=("potential_delta", lambda s: s.sum(min_count=1)))
    summary.to_csv(REPORTS / "summary.csv", index=False)
    print(summary.to_string(index=False))
    print("These are potential differences, never confirmed losses.")
