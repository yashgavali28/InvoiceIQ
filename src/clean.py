"""Fixed spelling and unit rules. No corpus statistics are learned here."""
import re
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import pandas as pd

from .documents import WO, INV, schema

WORDS = {
    "walls": "wall", "ceilings": "ceiling", "gypsm": "gypsum", "plastering": "plaster",
    "painting": "paint", "painted": "paint", "int": "interior", "internal": "interior",
    "inside": "interior", "ext": "exterior", "outside": "exterior", "external": "exterior",
    "priming": "primer", "primar": "primer", "divider": "partition", "ply": "plywood",
    "al": "aluminium", "aluminum": "aluminium", "windows": "window", "doors": "door",
    "mirrors": "mirror", "labor": "labour", "worker": "labour", "charges": "charge",
    "installation": "install", "fitting": "install", "fixing": "install", "fit": "install",
    "partitions": "partition", "applying": "apply", "application": "apply",
}
STOP = {"the", "to", "a", "an", "of", "on", "in", "for", "and", "vertical"}
UNITS = {
    "sqft": "sqft", "ft2": "sqft", "sft": "sqft", "squarefeet": "sqft", "squarefoot": "sqft",
    "sqm": "sqm", "m2": "sqm", "squaremetre": "sqm", "squaremeter": "sqm",
    "nos": "nos", "no": "nos", "pcs": "nos", "piece": "nos", "pieces": "nos",
    "day": "day", "days": "day",
}


def normalize(value):
    tokens = re.findall(r"[a-z0-9]+", str(value).lower())
    words = [WORDS.get(t, t) for t in tokens if t not in STOP]
    # Local convention. Review this synonym with a domain expert before reuse.
    if "gypsum" in words and "finish" in words:
        words = ["plaster" if w == "finish" else w for w in words]
    return " ".join(words)


def standard_unit(value):
    key = re.sub(r"[\s.]+", "", str(value).lower().replace("²", "2"))
    return UNITS.get(key, "")


def number(value, key):
    """INR to two decimals, quantities to three. Accept plain or grouped decimals."""
    s = str(value).strip()
    if key in {"amount", "rate", "approved_rate"}:
        s = re.sub(r"^(?:₹|INR)\s*", "", s, flags=re.I)
    pattern = r"(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?"
    if not re.fullmatch(pattern, s):
        raise ValueError(f"Invalid or missing {key}")
    try:
        d = Decimal(s.replace(",", ""))
    except InvalidOperation as exc:
        raise ValueError(f"Invalid {key}") from exc
    places = 3 if "qty" in key else 2
    if (d > 999999999 or (d == 0 and key != "prior_qty")
            or d != d.quantize(Decimal(1).scaleb(-places))):
        raise ValueError(f"Out of range or too many decimal places in {key}")
    return d


def money(d):
    return d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def clean(frame, approved=False):
    fields = WO if approved else INV
    data = schema(frame, fields)
    data["text"] = data.description.map(normalize)
    data["uom"] = data.unit.map(standard_unit)
    columns = ["max_qty", "prior_qty", "approved_rate"] if approved else ["qty", "rate", "amount"]
    issues = [[] for _ in range(len(data))]
    for col in columns:
        converted = []
        for pos, raw in enumerate(data[col]):
            try:
                converted.append(number(raw, col))
            except ValueError:
                issues[pos].append("INVALID_" + col.upper())
                converted.append(None)
        data[col] = pd.Series(converted, dtype=object)
    for idx, row in data.iterrows():
        check = ["vendor_id", "work_id", "line_id"] if approved else ["invoice_id", "vendor_id", "invoice_no", "item_id"]
        if any(not row[c] for c in check):
            issues[idx].append("MISSING_ID")
        if not row.work_id:
            issues[idx].append("MISSING_REF")
        if not row.text:
            issues[idx].append("MISSING_TEXT")
        if not row.uom:
            issues[idx].append("INVALID_UNIT")
        if approved and not issues[idx] and row.prior_qty > row.max_qty:
            issues[idx].append("INVALID_PRIOR")
    data["issue"] = ["|".join(row) for row in issues]
    if approved:
        if data.line_id.duplicated().any() or data.groupby("work_id").vendor_id.nunique().gt(1).any():
            raise ValueError("Work-order line IDs must be unique. Each order needs one vendor.")
        bad = data.loc[data.issue != "", ["line_id", "issue"]]
        if not bad.empty:
            raise ValueError(f"Repair invalid work-order lines first: {bad.head().to_dict('records')}")
    return data
