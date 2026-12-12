from collections import Counter, defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st
from matplotlib.ticker import MaxNLocator

from config import PostgresConfig
from etl import extract_csv, transform_rows


BASE_DIR = Path(__file__).parent
DEFAULT_CSV = BASE_DIR / "data" / "fake_customers.csv"


st.set_page_config(page_title="Customer pipeline · ETL lab", layout="wide")


@st.cache_data
def load_pipeline_preview(csv_path, modified_ns):
    # The modification time invalidates cached previews after a CSV edit.
    raw_rows = extract_csv(str(csv_path))
    cleaned_rows, rejected_rows = transform_rows(raw_rows)
    return raw_rows, cleaned_rows, rejected_rows


def load_database_customers(limit):
    from database import get_connection, init_db, list_customers

    config = PostgresConfig()
    with get_connection(config) as connection:
        init_db(connection)
        return list_customers(connection, limit=limit)


def load_cleaned_rows_to_database(rows):
    from etl import load_rows

    return load_rows(rows, PostgresConfig())


def count_by(rows, key):
    return Counter(row.get(key) or "Unknown" for row in rows)


def count_by_month(rows):
    counts = defaultdict(int)
    for row in rows:
        signup_date = row.get("signup_date")
        if signup_date:
            counts[signup_date.strftime("%Y-%m")] += 1
    return dict(sorted(counts.items()))


def show_balance(raw, cleaned, rejected):
    total = len(raw)
    passed = len(cleaned)
    failed = len(rejected)
    percentage = passed / total if total else 0
    # Only numeric counts and derived percentages enter this HTML.
    st.markdown(
        f"""
<div style="background:#123b3b;color:#fff;padding:1.35rem 1.5rem;border-radius:12px;">
  <div style="font:600 .8rem monospace;letter-spacing:.1em;color:#ace6d5;">
    EXTRACT → TRANSFORM
  </div>
  <div style="display:flex;flex-wrap:wrap;gap:1rem 2.5rem;margin:1rem 0;">
    <span><b style="font-size:1.8rem">{total}</b> input rows</span>
    <span><b style="font-size:1.8rem;color:#86ebc9">{passed}</b> cleaned</span>
    <span><b style="font-size:1.8rem;color:#ffbf88">{failed}</b> rejected</span>
  </div>
  <div aria-hidden="true" style="background:#355959;display:flex;height:.75rem;
      overflow:hidden;border-radius:3px;gap:2px;">
    <div style="background:#86ebc9;flex:{passed}"></div>
    <div style="background:#ffae75;flex:{failed}"></div>
  </div>
  <div style="margin-top:.65rem;font-size:.95rem">
    {f"{percentage:.0%} passed validation" if total else "No input rows to validate"}
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


def trace_row(row):
    # Reuse the actual pipeline, even for duplicate rows or repeated emails.
    cleaned, rejected = transform_rows([row])
    if rejected:
        return [], rejected[0]["error"]
    output = cleaned[0]
    fields = [
        {
            "Field": key,
            "CSV text": repr(row.get(key)),
            "After transform": str(value) if value is not None else "NULL",
            "Python type": type(value).__name__,
        }
        for key, value in output.items()
    ]
    return fields, None


def show_inspector(raw):
    if not raw:
        st.info("The sample contains no customer records.")
        return

    st.subheader("Follow one customer")
    st.caption("Compare a cleaned record with a rejected one. What changed, and why?")

    def record_label(i):
        email = (raw[i].get("email") or "").strip() or "(no email)"
        _, rejected = transform_rows([raw[i]])
        status = "Rejected" if rejected else "Cleaned"
        return f"{i + 1:02}  ·  {status}  ·  {email}"

    selected = st.selectbox(
        "Input record",
        options=range(len(raw)),
        format_func=record_label,
    )
    row = raw[selected]
    fields, error = trace_row(row)
    if error:
        st.warning(f"Rejected · {error}")
        st.dataframe(
            [{"Field": key, "CSV text": repr(value)} for key, value in row.items()],
            use_container_width=True,
            hide_index=True,
        )
        st.caption("No output row. Check the required names, email and date against transform_row().")
    else:
        st.success("Cleaned · Ready for the load step")
        st.dataframe(fields, use_container_width=True, hide_index=True)
        st.caption("Quotes make spaces in the source visible. NULL represents Python None.")


def show_chart(title, counts, color):
    st.markdown(f"**{title}**")
    if not counts:
        st.caption("No matching values in the cleaned data.")
        return
    fig, ax = plt.subplots(figsize=(6, 3.7), layout="constrained")
    try:
        bars = ax.barh(list(counts.keys()), list(counts.values()), height=0.56, color=color)
        ax.invert_yaxis()
        ax.set_xlim(0, max(counts.values()) * 1.24)
        ax.bar_label(bars, padding=5, color="#183937", fontsize=11)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_xlabel("Customers")
        ax.set_axisbelow(True)
        ax.grid(axis="x", color="#e6eeeb")
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, colors="#233c3a")
        st.pyplot(fig)
    finally:
        plt.close(fig)


def show_database(rows):
    st.subheader("Load into Postgres")
    st.caption(
        "Optional lab step. Use a disposable demo database only. Preview can create "
        "missing tables. Load inserts or updates the cleaned sample rows."
    )
    limit = st.slider("Rows to preview", min_value=10, max_value=500, value=100, step=10)
    # Streamlit executes inactive tabs too. Never connect just to render the demo.
    preview = st.button("Preview database")
    load = st.button(f"Load {len(rows)} cleaned rows", disabled=not rows)
    if not (preview or load):
        return

    try:
        if load:
            load_cleaned_rows_to_database(rows)
            st.success("Loaded transformed rows into Postgres.")
        customers = load_database_customers(limit)
    except ModuleNotFoundError:
        st.warning("Install the demo dependencies before using Postgres.")
        st.code("pip install -r requirements.txt")
    except Exception:
        st.error("Database operation failed. Check the demo database and connection settings.")
    else:
        st.metric("Customers in this preview", len(customers))
        st.dataframe(customers, use_container_width=True, hide_index=True)


st.title("Customer pipeline")
st.caption("ETL lab  /  fake_customers.csv  /  Sample data only")
raw_rows, cleaned_rows, rejected_rows = load_pipeline_preview(
    DEFAULT_CSV, DEFAULT_CSV.stat().st_mtime_ns
)
show_balance(raw_rows, cleaned_rows, rejected_rows)
inspect, data, breakdown, database = st.tabs(
    ["Trace a row", "Tables", "Patterns", "Load"]
)

with inspect:
    show_inspector(raw_rows)

with data:
    stage = st.radio("Pipeline stage", ["Extracted", "Cleaned", "Rejected"], horizontal=True)
    table = {"Extracted": raw_rows, "Cleaned": cleaned_rows, "Rejected": rejected_rows}[stage]
    if table:
        st.dataframe(table, use_container_width=True, hide_index=True)
    else:
        st.info(f"No {stage.lower()} rows in this sample.")

with breakdown:
    st.subheader("Cleaned customers")
    active = sum(bool(row.get("is_active")) for row in cleaned_rows)
    st.write(f"{active} active · {len(cleaned_rows) - active} inactive")
    st.caption("Rejected rows are excluded. The monthly chart also omits missing dates.")
    country, month = st.columns(2)
    with country:
        show_chart("Country", count_by(cleaned_rows, "country"), "#167366")
    with month:
        show_chart("Signup month", count_by_month(cleaned_rows), "#aa5328")

with database:
    show_database(cleaned_rows)
