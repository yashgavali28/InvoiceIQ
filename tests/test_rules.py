"""Small independent checks. A fake matcher isolates business logic from model quality."""
from decimal import Decimal as D
import sqlite3
from contextlib import closing
import pandas as pd
import pytest
from src.documents import WO, INV, read_document, write_sample, download_csv
from src.clean import normalize, standard_unit, number
from src.matching import decide, conflict, LOCATION, apply_policy, rank, FEATURES
from src.rules import differences, verify
from src.storage import save_batch, query


def order(**updates):
    return pd.DataFrame([["W", "V", "L", "Gypsum plaster on walls", "sqft", "1000", "0", "24"]],
                        columns=WO).assign(**updates)


def invoice(**updates):
    return pd.DataFrame([["S", "V", "I", "W", "X", "Wall gypsum plaster", "Sq. ft.", "1000", "24", "24000"]],
                        columns=INV).assign(**updates)


def fake(text, pool, decision):
    return dict(proposed="L", selected="L" if decision == "MATCH" else "",
                decision=decision, top=0.94, second=0.01)


def check(w=None, i=None, what="MATCH"):
    return verify(order() if w is None else w, invoice() if i is None else i, what, predictor=fake)


@pytest.mark.parametrize("changes,status,delta", [
    ({}, "OK", 0),
    (dict(rate="28", amount="28000"), "RATE_HIGH", 4000),
    (dict(rate="22", amount="22000"), "RATE_LOW", -2000),
    (dict(qty="1100", amount="26400"), "HIGH_QTY", 2400),
    (dict(amount="24100"), "AMOUNT_ERROR", 100),
    (dict(qty="1100", rate="28", amount="30810"), "RATE_HIGH|HIGH_QTY|AMOUNT_ERROR", 6810),
    (dict(qty="25", amount="600"), "OK", 0),
])
def test_comparable(changes, status, delta):
    row = check(i=invoice(**changes)).iloc[0]
    assert row.status == status
    assert row.potential_delta == delta
    assert row.rate_effect + row.excess_effect + row.arithmetic_delta == delta


def test_balance_includes_prior_bills():
    row = check(order(prior_qty="800"), invoice(qty="250", amount="6000")).iloc[0]
    assert row.excess_qty == 50 and row.potential_delta == 1200


@pytest.mark.parametrize("changes,flag", [
    (dict(unit="sqm"), "UNIT_MISMATCH"), (dict(unit="boxes"), "INVALID_UNIT"),
    (dict(work_id=""), "MISSING_REF"), (dict(work_id="W2"), "UNKNOWN_REF"),
    (dict(description=""), "MISSING_TEXT"), (dict(qty="-3"), "INVALID_QTY"),
    (dict(rate="NaN"), "INVALID_RATE"), (dict(amount=""), "INVALID_AMOUNT"),
    (dict(vendor_id="OTHER"), "VENDOR_MISMATCH"), (dict(invoice_no=""), "MISSING_ID")
])
def test_exceptions(changes, flag):
    row = check(i=invoice(**changes)).iloc[0]
    assert flag in row.status and pd.isna(row.potential_delta)


@pytest.mark.parametrize("outcome", ["REVIEW", "NO_MATCH"])
def test_unlinked(outcome):
    row = check(what=outcome).iloc[0]
    assert row.status == outcome and row.line_id == "" and pd.isna(row.rate_delta)


def test_repeated_invoice_and_line():
    second = invoice(invoice_id="S2", item_id="Y")
    result = check(i=pd.concat([invoice(), second]))
    assert result.status.eq("REVIEW|DUPLICATE").all()
    assert result.potential_delta.isna().all()
    assert check(i=pd.concat([invoice(), invoice()])).status.str.contains("DUPLICATE").all()
    split = check(i=pd.concat([invoice(), invoice(item_id="Y")]))
    assert split.status.str.contains("REPEATED_WORK_LINE").all()
    other = second.assign(invoice_no="I-2")
    assert check(i=pd.concat([invoice(), other])).status.str.contains("MULTIPLE_SUBMISSIONS").all()


def test_bad_order():
    with pytest.raises(ValueError):
        check(order(prior_qty="1001"))
    with pytest.raises(ValueError):
        check(pd.concat([order(), order()]))


def test_normalization_and_units():
    expected = {"gypsum", "wall", "plaster"}
    for s in ["Gypsum plaster on walls", "Wall gypsum plaster", "Gypsum wall plastering",
              "Gypsum finish to vertical walls"]:
        assert set(normalize(s).split()) == expected
    assert conflict(expected, {"gypsum", "ceiling", "plaster"}, LOCATION)
    assert standard_unit("Sq. Ft.") == standard_unit("ft²") == "sqft"
    assert standard_unit("sqm") != standard_unit("sqft")
    assert number("₹1,24,000.50", "amount") == D("124000.50")
    with pytest.raises(ValueError):
        number("12,34", "rate")


def test_rounding():
    status, fields = differences(*map(D, ["1.005", "1.00", "1.01", "4", "0", "1.00"]))
    assert status == "OK" and fields["potential_delta"] == 0


def test_abstain_when_ambiguous():
    assert decide(.90, .89, .60, .10) == "REVIEW"
    assert decide(.90, .20, .60, .10, True) == "REVIEW"
    assert decide(.05, .01, .60, .10) == "NO_MATCH"
    assert decide(.96, .32, .60, .10) == "MATCH"
    assert decide(.45, .11, .60, .10) == "REVIEW"


def test_line_evaluation_handles_ties_and_no_match():
    d = pd.DataFrame([["W", "A", "L1", .9, False, 1], ["W", "A", "L2", .9, False, 0],
                      ["W", "B", "L1", .01, False, 0], ["W", "B", "L2", .02, False, 0]],
                     columns=["work_id", "item_id", "line_id", "cosine", "conflict", "label"])
    lines = apply_policy(rank(d, "cosine"), .60, .10)
    assert lines.decision.tolist() == ["REVIEW", "NO_MATCH"]
    assert lines.correct.tolist() == [False, True]
    assert not set(FEATURES).intersection({"label", "rate", "qty", "item_id", "line_id", "work_id"})


def test_bad_file(tmp_path):
    with pytest.raises(ValueError):
        read_document(tmp_path / "bill.png", INV)
    p = tmp_path / "missing.csv"
    p.write_text("work_id,qty\nW,3\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Missing"):
        read_document(p, INV)


def test_files_round_trip(tmp_path):
    write_sample(invoice(), tmp_path / "bill")
    for ext in [".csv", ".xlsx", ".pdf"]:
        loaded = read_document(tmp_path / ("bill" + ext), INV)
        assert loaded.iloc[0].description == "Wall gypsum plaster"
        assert loaded.iloc[0].amount == "24000"
    assert "'=1+1" in download_csv(invoice(description="=1+1")).decode("utf-8-sig")


def test_sql_snapshot_and_note(tmp_path):
    db = tmp_path / "test.sqlite"
    out = check()
    save_batch(order(), invoice(), out, db)
    query(("X", "Check measurement"), db)
    save_batch(order(), invoice(), out, db)
    with closing(sqlite3.connect(db)) as con:
        assert con.execute("PRAGMA foreign_key_check").fetchall() == []
        assert con.execute("SELECT delta_paise, review_note FROM checks").fetchone() == (0, "Check measurement")
        assert con.execute("SELECT count(*) FROM items").fetchone()[0] == 1
