CREATE TABLE IF NOT EXISTS orders(
    work_id TEXT PRIMARY KEY,
    vendor_id TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS work_lines(
    line_id TEXT PRIMARY KEY,
    work_id TEXT NOT NULL REFERENCES orders(work_id),
    description TEXT NOT NULL, unit TEXT NOT NULL,
    max_qty TEXT NOT NULL, prior_qty TEXT NOT NULL,
    approved_paise INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS invoices(
    invoice_id TEXT PRIMARY KEY,
    work_id TEXT NOT NULL REFERENCES orders(work_id),
    vendor_id TEXT NOT NULL, invoice_no TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS items(
    item_id TEXT PRIMARY KEY,
    invoice_id TEXT NOT NULL REFERENCES invoices(invoice_id),
    description TEXT NOT NULL, unit TEXT NOT NULL,
    qty TEXT NOT NULL, rate_paise INTEGER NOT NULL, amount_paise INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS checks(
    item_id TEXT PRIMARY KEY REFERENCES items(item_id),
    line_id TEXT REFERENCES work_lines(line_id),
    status TEXT NOT NULL, score REAL, delta_paise INTEGER,
    review_note TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS invoice_identity ON invoices(vendor_id,invoice_no);
