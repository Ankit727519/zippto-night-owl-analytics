import streamlit as st
import pandas as pd
import plotly.express as px

from components.database import load_report


def render():

    st.title("🛡️ Data Quality")

    st.caption("Data cleaning and validation report")

    report = load_report("final_cleaning_report.json")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Raw Records",
        f"{report['raw_rows']:,}"
    )

    col2.metric(
        "Duplicates Removed",
        f"{report['total_duplicates_removed']:,}"
    )

    col3.metric(
        "UTC Records",
        f"{report['raw_utc_rows']:,}"
    )

    col4.metric(
        "Cleaned Orders",
        f"{report['cleaned_delivered_orders']:,}"
    )

    st.divider()

    st.subheader("Data Cleaning Process")

    st.markdown("""
    1. Removed exact duplicate records.
    2. Standardized city names using store IDs.
    3. Converted UTC timestamps to IST.
    4. Removed normalized duplicate records.
    5. Excluded test orders.
    6. Separated delivered, cancelled and refunded orders.
    7. Linked refunds with original order IDs.
    8. Classified orders into day and night periods.
    """)

    st.subheader("Raw Record Distribution")

    data = pd.DataFrame({
        "Category": [
            "Delivered Orders",
            "Duplicates Removed",
            "Test Orders",
            "Refund Records",
            "Cancelled Orders"
        ],
        "Records": [
            report["cleaned_delivered_orders"],
            report["total_duplicates_removed"],
            report["test_orders_removed"],
            report["cleaned_refund_rows"],
            report["cancelled_orders"]
        ]
    })

    fig = px.pie(
        data,
        names="Category",
        values="Records",
        hole=0.5
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Cleaning Report")

    table = pd.DataFrame(
        list(report.items()),
        columns=["Metric", "Value"]
    )

    st.dataframe(
        table,
        hide_index=True,
        width="stretch"
    )

    st.subheader("Validation Results")

    if report["unmatched_refunds"] == 0:

        st.success(
            "All refund records are linked to original orders."
        )

    else:

        st.warning("Unmatched refund records detected.")

    if data["Records"].sum() == report["raw_rows"]:

        st.success("All raw records are accounted for.")

    else:

        st.error("Record count mismatch detected.")