import datetime

import pandas as pd
import plotly.express as px
import streamlit as st

from app.core import db, ocr, preprocess
from app.core.extract import CATEGORIES, DEFAULT_CATEGORY, LABEL_TO_ID, extract, normalize_merchant_key

MAX_FILES = 5
LOW_CONFIDENCE_THRESHOLD = 0.4

st.set_page_config(page_title="Receipt Digitizer", page_icon="🧾")


@st.cache_resource
def ensure_schema() -> None:
    db.init_schema()


@st.cache_resource
def get_ocr_reader():
    return ocr.get_reader()


def process_files(files) -> pd.DataFrame:
    get_ocr_reader()  # warm the cached Reader before the loop below
    merchant_lookup = db.get_merchant_category_lookup()

    rows = []
    for uploaded_file in files:
        image_bytes = uploaded_file.getvalue()
        variants = [preprocess.grayscale(image_bytes), preprocess.clean(image_bytes)]
        full_text, lines_with_conf = ocr.read_best(variants)

        confidences = [confidence for _text, confidence in lines_with_conf]
        avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        result = extract(full_text, confidence=avg_confidence, merchant_lookup=merchant_lookup)
        needs_review = result["amount"] is None or avg_confidence < LOW_CONFIDENCE_THRESHOLD
        rows.append(
            {
                "flag": "⚠️" if needs_review else "",
                "source_file": uploaded_file.name,
                "merchant": result["merchant"],
                "category": result["category"],
                "amount": result["amount"],
                # Manually confirmed by the user in the review table below,
                # not OCR-extracted (docs/PLAN_DASHBOARD_UI.md section 3) -
                # defaults to today, the most common case, but is editable.
                "transaction_date": datetime.date.today(),
                "confidence": result["confidence"],
                "raw_text": full_text,
            }
        )
    return pd.DataFrame(rows)


def _merchant_category_entries(df: pd.DataFrame) -> list[tuple[str, str, str]]:
    """Build (merchant_key, display_name, category_id) write-back rows.

    Rows left as "Uncategorised" are skipped: there is no COICOP-derived
    category ID for it, and it isn't confirmed knowledge worth remembering.
    """
    entries = []
    for merchant, category in zip(df["merchant"], df["category"]):
        category_id = LABEL_TO_ID.get(category)
        if not merchant or category_id is None:
            continue
        entries.append((normalize_merchant_key(merchant), merchant, category_id))
    return entries


def render_pie_chart() -> None:
    st.subheader("Spending by category")
    totals = db.spending_by_category()
    if not totals:
        st.info("No saved transactions yet.")
        return

    totals_df = pd.DataFrame(totals, columns=["category", "total"])
    fig = px.pie(totals_df, names="category", values="total")
    st.plotly_chart(fig, use_container_width=True)


def main() -> None:
    ensure_schema()

    st.title("Receipt Digitizer")
    st.write(
        "Upload up to 5 receipt photos. OCR (EasyOCR) reads the text - that's "
        "the machine learning part. The total amount and category are then "
        "extracted with rule-based regex and a keyword dictionary, not "
        "machine learning. Review and correct any cell before saving."
    )

    if "uploader_key" not in st.session_state:
        st.session_state["uploader_key"] = 0

    files = st.file_uploader(
        "Receipt photos",
        type=["jpg", "jpeg", "png"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state['uploader_key']}",
    )

    if files and len(files) > MAX_FILES:
        st.error(f"Please upload at most {MAX_FILES} files (got {len(files)}).")
        files = []

    if files:
        uploaded_names = [uploaded_file.name for uploaded_file in files]
        if st.session_state.get("uploaded_names") != uploaded_names:
            with st.spinner("Reading receipts..."):
                st.session_state["extracted_df"] = process_files(files)
            st.session_state["uploaded_names"] = uploaded_names

        with st.expander("View uploaded receipt photos"):
            photo_columns = st.columns(len(files))
            for column, uploaded_file in zip(photo_columns, files):
                with column:
                    st.image(uploaded_file, caption=uploaded_file.name, use_container_width=True)

        flagged_count = (st.session_state["extracted_df"]["flag"] == "⚠️").sum()
        if flagged_count:
            st.warning(
                f"{flagged_count} row(s) need review: missing amount or low OCR "
                "confidence. Double-check them against the photos above before saving."
            )

        st.subheader("Review and correct")
        category_options = [*CATEGORIES.keys(), DEFAULT_CATEGORY]
        edited_df = st.data_editor(
            st.session_state["extracted_df"],
            column_order=[
                "flag", "source_file", "merchant", "category", "amount",
                "transaction_date", "confidence",
            ],
            column_config={
                "flag": st.column_config.TextColumn("", disabled=True, width="small"),
                "source_file": st.column_config.TextColumn("File", disabled=True),
                "merchant": st.column_config.TextColumn("Merchant"),
                "category": st.column_config.SelectboxColumn(
                    "Category", options=category_options, required=True
                ),
                "amount": st.column_config.NumberColumn("Amount (Rp)", min_value=0, step=1),
                "transaction_date": st.column_config.DateColumn(
                    "Date", required=True, max_value=datetime.date.today()
                ),
                "confidence": st.column_config.NumberColumn(
                    "OCR confidence", disabled=True, format="%.2f"
                ),
            },
            hide_index=True,
            key="editor",
        )

        if st.button("Save"):
            if edited_df["amount"].isna().any():
                st.error("Every row needs an amount before saving - fill in any blank cells.")
            elif edited_df["transaction_date"].isna().any():
                st.error("Every row needs a transaction date before saving - fill in any blank cells.")
            else:
                db.insert_transactions(edited_df.to_dict("records"))
                db.upsert_merchant_categories(_merchant_category_entries(edited_df))
                st.success(f"Saved {len(edited_df)} transaction(s).")
                del st.session_state["extracted_df"]
                del st.session_state["uploaded_names"]
                st.session_state["uploader_key"] += 1
                st.rerun()

    render_pie_chart()


if __name__ == "__main__":
    main()
