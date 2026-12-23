"""A local snapshot of the validated synthetic batch, with integer paise."""
import sqlite3
from contextlib import closing
import pandas as pd
from .clean import clean
from .paths import DB, ROOT


def paise(value):
    return None if pd.isna(value) else int(value * 100)


def save_batch(orders, bills, result, path=DB):
    w, i = clean(orders, approved=True), clean(bills)
    if i.issue.ne("").any() or i.item_id.duplicated().any() or not set(i.work_id).issubset(w.work_id):
        raise ValueError("Only validated, referenced batch items can enter the demo database.")
    with closing(sqlite3.connect(path)) as con:
        con.execute("PRAGMA foreign_keys=ON")
        con.executescript((ROOT / "sql/schema.sql").read_text(encoding="utf-8"))
        with con:
            # This database is a replaceable batch snapshot. Preserve reviewer notes by item ID.
            notes = dict(con.execute("SELECT item_id, review_note FROM checks"))
            for table in ("checks", "items", "invoices", "work_lines", "orders"):
                con.execute(f"DELETE FROM {table}")
            con.executemany("INSERT INTO orders VALUES (?,?)",
                            w[["work_id", "vendor_id"]].drop_duplicates().itertuples(index=False, name=None))
            con.executemany("INSERT INTO work_lines VALUES (?,?,?,?,?,?,?)",
                            [(r.line_id, r.work_id, r.description, r.uom, str(r.max_qty), str(r.prior_qty),
                              paise(r.approved_rate)) for r in w.itertuples()])
            headers = i[["invoice_id", "work_id", "vendor_id", "invoice_no"]].drop_duplicates()
            con.executemany("INSERT INTO invoices VALUES (?,?,?,?)", headers.itertuples(index=False, name=None))
            con.executemany("INSERT INTO items VALUES (?,?,?,?,?,?,?)",
                            [(r.item_id, r.invoice_id, r.description, r.uom, str(r.qty),
                              paise(r.rate), paise(r.amount)) for r in i.itertuples()])
            con.executemany("INSERT INTO checks VALUES (?,?,?,?,?,?)",
                            [(r.item_id, r.line_id or None, r.status, r.top, paise(r.potential_delta),
                              notes.get(r.item_id, "")) for r in result.itertuples()])
    print("Saved synthetic batch snapshot:", path)


def query(note=None, path=DB):
    if not path.is_file():
        raise FileNotFoundError("Run verify to create the synthetic database first.")
    with closing(sqlite3.connect(path)) as con:
        if note:
            item, message = note
            with con:
                changed = con.execute("UPDATE checks SET review_note=? WHERE item_id=?", (message, item))
                if changed.rowcount != 1:
                    raise ValueError("Unknown item_id.")
            print(con.execute("SELECT item_id, review_note FROM checks WHERE item_id=?", (item,)).fetchone())
        else:
            sql = (ROOT / "sql/queries.sql").read_text(encoding="utf-8")
            for statement in sql.split(";"):
                if statement.strip():
                    print(pd.read_sql_query(statement, con).head(12).to_string(index=False), "\n")
