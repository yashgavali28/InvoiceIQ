"""Decision support only. No payment, posting, or approval actions exist."""
from decimal import Decimal
import pandas as pd

from .clean import clean, money
from .matching import predict_line

FINANCIAL = ["remaining_qty", "excess_qty", "rate_delta", "rate_effect",
             "excess_effect", "arithmetic_delta", "potential_delta"]


def differences(qty, rate, amount, maximum, prior, allowed_rate):
    """Only call once link, numeric inputs and unit compatibility are established."""
    left = maximum - prior
    excess = max(Decimal("0"), qty - left)
    delta = rate - allowed_rate
    computed = money(qty * rate)
    at_approved = money(qty * allowed_rate)
    at_cap = money(min(qty, left) * allowed_rate)
    flags = []
    if delta > 0:
        flags.append("RATE_HIGH")
    if delta < 0:
        flags.append("RATE_LOW")
    if excess:
        flags.append("HIGH_QTY")
    if amount != computed:
        flags.append("AMOUNT_ERROR")
    values = dict(remaining_qty=left, excess_qty=excess, rate_delta=money(delta),
                  rate_effect=computed - at_approved, excess_effect=at_approved - at_cap,
                  arithmetic_delta=amount - computed, potential_delta=amount - at_cap)
    return "|".join(flags) or "OK", values


def blocked_headers(i):
    """A submission ID is different from the supplier's printed invoice number."""
    headers = i[["invoice_id", "vendor_id", "invoice_no", "work_id"]].drop_duplicates()
    inconsistent = set(headers.loc[headers.invoice_id.duplicated(False), "invoice_id"])
    repeated = headers.duplicated(["vendor_id", "invoice_no"], keep=False)
    duplicates = set(headers.loc[repeated, "invoice_id"])
    duplicates.update(i.loc[i.item_id.duplicated(False), "invoice_id"])
    multi = set(headers.loc[headers.work_id.duplicated(False), "work_id"])
    return inconsistent, duplicates, multi


def verify(orders, bills, model, predictor=predict_line):
    w, i = clean(orders, approved=True), clean(bills)
    inconsistent, duplicates, multi = blocked_headers(i)
    output = []
    for row in i.itertuples(index=False):
        pool = w.loc[w.work_id.eq(row.work_id)]
        rec = dict(invoice_id=row.invoice_id, vendor_id=row.vendor_id, invoice_no=row.invoice_no,
                   work_id=row.work_id, item_id=row.item_id, description=row.description,
                   billed_unit=row.unit, qty=row.qty, rate=row.rate, amount=row.amount,
                   status="", proposed="", top=None, second=None, line_id="",
                   matched_description="", approved_unit="", approved_rate=None,
                   **dict.fromkeys(FINANCIAL))
        output.append(rec)
        if row.issue:
            rec["status"] = "REVIEW|" + row.issue
        elif row.invoice_id in inconsistent:
            rec["status"] = "REVIEW|INCONSISTENT_HEADER"
        elif row.invoice_id in duplicates:
            rec["status"] = "REVIEW|DUPLICATE"
        elif pool.empty:
            rec["status"] = "REVIEW|UNKNOWN_REF"
        elif pool.iloc[0].vendor_id != row.vendor_id:
            rec["status"] = "REVIEW|VENDOR_MISMATCH"
        elif row.work_id in multi:
            rec["status"] = "REVIEW|MULTIPLE_SUBMISSIONS"
        else:
            result = predictor(row.text, pool, model)
            rec.update(proposed=result["proposed"], top=result["top"], second=result["second"])
            if result["decision"] != "MATCH":
                rec["status"] = result["decision"]
            else:
                ref = pool.loc[pool.line_id.eq(result["selected"])].iloc[0]
                rec.update(line_id=ref.line_id, matched_description=ref.description,
                           approved_unit=ref.uom, approved_rate=ref.approved_rate)
                if row.uom != ref.uom:
                    rec["status"] = "UNIT_MISMATCH"

    # Repeated work lines could be split bills. Never give each the same full balance.
    chosen = pd.Series([r["line_id"] for r in output], dtype=str)
    repeated = set(chosen[chosen.ne("") & chosen.duplicated(False)])
    indexed = w.set_index("line_id")
    for rec in output:
        if rec["line_id"] in repeated:
            rec["status"] = "REVIEW|REPEATED_WORK_LINE" + ("|UNIT_MISMATCH" if rec["status"] else "")
        if not rec["status"]:
            ref = indexed.loc[rec["line_id"]]
            status, values = differences(rec["qty"], rec["rate"], rec["amount"],
                                         ref.max_qty, ref.prior_qty, ref.approved_rate)
            rec.update(status=status, **values)
        rec["action"] = ("Human sign-off required" if rec["status"] == "OK"
                         else "Manual verification required")
    return pd.DataFrame(output)
