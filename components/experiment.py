import streamlit as st
import plotly.express as px
import pandas as pd


from components.database import load_report, REPORTS_DIR


def render():

    st.title("🧪 A/B Experiment")

    st.caption("Impact of free night delivery")

    # Load experiment results

    report = load_report("advanced_analysis.json")

    data = pd.read_csv(
        REPORTS_DIR / "experiment_financials.csv"
    )

    # KPI cards

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Assigned Users",
        f"{data['total_users'].sum():,}"
    )

    col2.metric(
        "Order Lift",
        f"+{report['experiment_lift_pct']:.2f}%"
    )

    col3.metric(
        "Incremental Orders",
        f"{report['estimated_incremental_orders']:,.0f}"
    )

    col4.metric(
        "P-value",
        f"{report['p_value']:.2e}"
    )

    st.divider()

    # Calculate orders per user

    data["orders_per_user"] = (
        data["night_orders"]
        / data["total_users"]
    )

    st.subheader("Night Orders per Assigned User")

    fig = px.bar(
        data,
        x="experiment_group",
        y="orders_per_user",
        color="experiment_group",
        text_auto=".4f"
    )

    st.plotly_chart(fig, width="stretch")

    # Financial impact

    st.subheader("Contribution per Assigned User")

    fig = px.bar(
        data,
        x="experiment_group",
        y="contribution_per_assigned_user",
        color="experiment_group",
        text_auto=".2f"
    )

    st.plotly_chart(fig, width="stretch")

    # Statistical analysis

    st.subheader("Statistical Significance")

    if report["p_value"] < 0.05:

        st.success(
            "The increase in night orders "
            "is statistically significant."
        )

    else:

        st.warning(
            "There is insufficient evidence "
            "of a difference between groups."
        )

    st.write(
        "95% Confidence Interval:",
        round(report["confidence_interval_lower"], 4),
        "to",
        round(report["confidence_interval_upper"], 4)
    )

    st.caption(
        "Confidence interval for the difference "
        "in night orders per assigned user."
    )

    # Detailed experiment results

    st.subheader("Experiment Results")

    st.dataframe(
        data.round(4),
        hide_index=True,
        width="stretch"
    )

    # Business recommendation

    st.subheader("Business Verdict")

    st.warning(
        "Free delivery increases night orders, "
        "but reduces variable contribution "
        "per assigned customer."
    )

    st.info(
        "Test targeted discounts instead "
        "of offering free delivery to everyone."
    )

    st.caption(
        "Experiment contribution excludes shared "
        "fixed store operating costs."
    )