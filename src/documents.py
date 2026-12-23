"""Small, structured, local files only. The PDF parser expects our own layout."""
import csv
import io
from pathlib import Path

import pandas as pd

WO = ["work_id", "vendor_id", "line_id", "description", "unit",
      "max_qty", "prior_qty", "approved_rate"]
INV = ["invoice_id", "vendor_id", "invoice_no", "work_id", "item_id",
       "description", "unit", "qty", "rate", "amount"]


def as_text(frame):
    result = frame.fillna("").astype(str)
    result.columns = result.columns.str.strip()
    if result.columns.duplicated().any():
        raise ValueError("Column names must be unique.")
    return result.apply(lambda column: column.str.strip())


def schema(frame, fields):
    d = as_text(frame)
    missing = set(fields) - set(d.columns)
    if missing or d.empty:
        raise ValueError(f"Need at least one row and these columns: {', '.join(fields)}. "
                         f"Missing: {sorted(missing)}.")
    return d[fields].copy().reset_index(drop=True)


def write_sample(df, stem):
    """Three interchangeable representations of the same fictional example."""
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.pdfgen.canvas import Canvas
    df.to_csv(stem.with_suffix(".csv"), index=False)
    df.to_excel(stem.with_suffix(".xlsx"), index=False)
    page = Canvas(str(stem.with_suffix(".pdf")), pagesize=landscape(A4))
    page.setFont("Helvetica-Bold", 18)
    page.drawString(35, 535, "InvoiceIQ   /   " + stem.name.replace("_", " ").title())
    page.setFont("Helvetica", 11)
    page.drawString(35, 509, "Fictional training document   |   Amounts in INR")
    rows = [list(df.columns), *df.astype(str).values.tolist()]
    page.setFont("Courier", 9)
    for i, row in enumerate(rows):
        line = "IQ|" + "|".join(row)
        if len(line) > 141 or i > 18 or any("|" in x for x in row):
            raise ValueError("Sample exceeds the single-page PDF format.")
        page.drawString(35, 470 - 20*i, line)
    page.save()


def read_document(source, fields):
    suffix = Path(source.name).suffix.lower()
    if suffix not in {".csv", ".xlsx", ".pdf"}:
        raise ValueError("Choose CSV, XLSX or an InvoiceIQ sample PDF.")
    try:
        if hasattr(source, "seek"):
            source.seek(0)
        if suffix == ".csv":
            df = pd.read_csv(source, dtype=str, keep_default_na=False, encoding="utf-8-sig")
        elif suffix == ".xlsx":
            df = pd.read_excel(source, dtype=str, keep_default_na=False, engine="openpyxl")
        else:
            from pypdf import PdfReader
            reader = PdfReader(str(source) if isinstance(source, Path) else source)
            if len(reader.pages) != 1:
                raise ValueError("Only single-page sample PDFs are supported.")
            lines = (reader.pages[0].extract_text() or "").splitlines()
            rows = [line.strip()[3:].split("|") for line in lines if line.strip().startswith("IQ|")]
            if len(rows) < 2 or any(len(r) != len(fields) for r in rows):
                raise ValueError("Expected an InvoiceIQ text PDF. Transcribe other layouts to CSV.")
            df = pd.DataFrame(rows[1:], columns=rows[0])
    except Exception as exc:
        raise ValueError(f"Cannot read {suffix} file. {exc}") from exc
    return schema(df, fields)


def download_csv(frame):
    """Quote cells and neutralize spreadsheet formulas in uploaded text."""
    out = io.StringIO()
    writer = csv.writer(out, quoting=csv.QUOTE_ALL)
    writer.writerow(frame.columns)
    for row in frame.fillna("").itertuples(index=False, name=None):
        writer.writerow(["'" + v if isinstance(v, str) and
                         v.lstrip().startswith(("=", "+", "-", "@")) else v for v in row])
    return out.getvalue().encode("utf-8-sig")
