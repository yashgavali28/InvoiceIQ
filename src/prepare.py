"""Validate a labeled development corpus. Operational uploads use rules.verify instead."""
import pandas as pd
from .documents import read_document, WO, INV
from .clean import clean
from .paths import RAW, CLEAN, DATA, KEYS, TEMPLATES, SPLITS, make_dirs

IDS = ["work_id", "item_id", "line_id"]


def csv_text(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def prepare():
    make_dirs()
    w = clean(read_document(RAW / "work_orders.csv", WO), approved=True)
    i = clean(read_document(RAW / "invoices.csv", INV))
    keys = csv_text(KEYS / "lines.csv")
    if i.issue.ne("").any() or i.item_id.duplicated().any() or keys.item_id.duplicated().any():
        raise ValueError("Each training row needs valid data and one unique item_id. Check the line key.")
    if set(i.item_id) != set(keys.item_id) or set(keys["split"]) != set(SPLITS):
        raise ValueError("The line key must cover all items and all three splits.")
    if keys.groupby("work_id")["split"].nunique().gt(1).any():
        raise ValueError("An entire order must stay in one split.")
    if i.groupby("invoice_id").work_id.nunique().gt(1).any():
        raise ValueError("An invoice cannot span work orders in this exercise.")
    labeled = i.merge(keys, on=["work_id", "item_id"], validate="one_to_one")
    if len(labeled) != len(i):
        raise ValueError("Invoice work_id and item_id must agree with the line key.")
    left = labeled[["work_id", "vendor_id", "item_id", "text", "true_line_id", "split"]]
    right = w[["work_id", "vendor_id", "line_id", "text"]]
    pairs = left.merge(right, on=["work_id", "vendor_id"], suffixes=("_invoice", "_work"))
    if set(pairs.item_id) != set(i.item_id):
        raise ValueError("Some invoice lines have no candidates. Check order and vendor references.")
    pairs["label"] = pairs.line_id.eq(pairs.true_line_id).astype(int)
    expected = set(keys.loc[keys.true_line_id != "", "item_id"])
    if set(pairs.loc[pairs.label == 1, "item_id"]) != expected:
        raise ValueError("Some true_line_id values are outside the referenced order.")
    w.to_csv(CLEAN / "work_orders.csv", index=False)
    i.to_csv(CLEAN / "invoices.csv", index=False)
    for name in SPLITS:
        part = pairs.loc[pairs["split"] == name, IDS + ["text_invoice", "text_work", "label"]]
        part = part.sort_values(IDS).reset_index(drop=True)
        part.to_csv(DATA / name / "pairs.csv", index=False)
        part[IDS + ["label"]].to_csv(KEYS / f"{name}.csv", index=False)
        blank = part.assign(label="")
        blank.to_csv(TEMPLATES / f"{name}_blank.csv", index=False)
        print(f"{name}: {part.work_id.nunique()} orders, {part.item_id.nunique()} lines, {len(part)} pairs")


def load_pairs(name, manual=False):
    """An optional complete human-labeled training file overrides synthetic training labels."""
    frame = csv_text(DATA / name / "pairs.csv")
    if manual:
        custom = csv_text(DATA / "train" / "manual.csv")
        if len(custom) != len(frame):
            raise ValueError("Manual file must cover every training pair exactly once.")
        frame = frame.drop(columns="label").merge(custom[IDS + ["label"]], on=IDS,
                                                 how="left", validate="one_to_one")
    if not frame.label.isin(["0", "1"]).all():
        raise ValueError("Label every pair with 0 or 1. Check manual IDs and blank cells.")
    frame["label"] = frame.label.astype(int)
    if frame.groupby("item_id").label.sum().gt(1).any():
        raise ValueError("At most one true work line per billed item in this corpus.")
    return frame
