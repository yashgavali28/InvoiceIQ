"""Run via python run.py app. Uploaded records stay out of the demo database."""
import streamlit as st

from src.documents import WO, INV, read_document, download_csv
from src.experiment import load_model
from src.paths import SAMPLES, MODEL
from src.rules import verify

st.set_page_config(page_title="InvoiceIQ | Line review", page_icon="📋", layout="wide")
st.title("InvoiceIQ")
st.caption("CONSTRUCTION  /  WORK ORDER REVIEW     •     Amounts in INR")
st.write("Compare a bill with the referenced work order. A person must check the documents and sign off.")
if not MODEL.is_file():
    st.warning("Train the model first. In the project terminal run the train stage in START_HERE.md.")
    st.stop()


def clear_result():
    st.session_state.pop("result", None)


mode = st.radio("Input", ["Worked example", "Upload files"], horizontal=True, on_change=clear_result)
if mode == "Worked example":
    order_file = SAMPLES / "work_order.csv"
    bill_file = SAMPLES / "invoice.csv"
    st.info("Fictional example · 1,000 sq ft of wall plaster at ₹28 per sq ft. The approved rate is ₹24.")
else:
    a, b = st.columns(2)
    order_file = a.file_uploader("Work order", type=["csv", "xlsx", "pdf"], on_change=clear_result)
    bill_file = b.file_uploader("Invoice", type=["csv", "xlsx", "pdf"], on_change=clear_result)
    st.caption("Use anonymized copies in the template format. PDF support is limited to InvoiceIQ sample layouts.")
    if order_file is None or bill_file is None:
        st.stop()
    if max(order_file.size, bill_file.size) > 2_000_000:
        st.error("Use small demonstration documents up to 2 MB each.")
        st.stop()
try:
    orders = read_document(order_file, WO)
    bills = read_document(bill_file, INV)
    if max(len(orders), len(bills)) > 500:
        raise ValueError("Limit each teaching file to 500 lines.")
    with st.expander("Preview source rows", expanded=mode == "Upload files"):
        st.write("Approved work")
        st.dataframe(orders, hide_index=True, width="stretch")
        st.write("Billed work")
        st.dataframe(bills, hide_index=True, width="stretch")
    if st.button("Verify invoice", type="primary"):
        clear_result()
        st.session_state.result = verify(orders, bills, load_model())
except (ValueError, FileNotFoundError, OSError) as exc:
    st.error(str(exc))
    st.stop()

if "result" in st.session_state:
    out = st.session_state.result
    present = out.potential_delta.dropna()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Billed lines", len(out))
    m2.metric("Flagged", int(out.status.ne("OK").sum()))
    m3.metric("Comparable", len(present))
    m4.metric("Signed difference", f"₹{sum(present):,.2f}" if len(present) else "—")
    st.caption("Signed total includes comparable lines only. Positive and negative amounts can offset one another.")
    show = out[["item_id", "status", "description", "matched_description", "rate", "approved_rate",
                "rate_delta", "potential_delta", "action"]].fillna("").astype(str)
    colors = show.style.map(lambda value: "background-color:#ffecd5;color:#803900" if value != "OK"
                            else "background-color:#d8eee5;color:#174535", subset=["status"])
    st.subheader("Review findings")
    st.dataframe(colors, hide_index=True, width="stretch")
    left, right = st.columns([1, 1])
    left.bar_chart(out.status.value_counts().rename("Lines"), color="#137972", height=240)
    right.write("**Review checklist**")
    right.markdown("- Confirm the description, vendor, unit and reference.\n"
                   "- Check approved rates and previous bills against the original records.\n"
                   "- Investigate every flag. A blank difference means no comparison was made.")
    with st.expander("Scores, quantities and calculation details"):
        st.dataframe(out.fillna("").astype(str), hide_index=True, width="stretch")
    st.download_button("Download CSV report", data=download_csv(out), file_name="invoiceiq_review.csv",
                       mime="text/csv")
    st.caption("Potential discrepancies only. InvoiceIQ cannot approve or pay an invoice.")
