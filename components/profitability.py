import streamlit as st
import plotly.express as px
import pandas as pd

from components.database import run_query, load_report


def render():

    st.title("💰 Profitability Analysis")

    st.caption("Day vs Night financial performance")

    # Get revenue and variable costs

    data = run_query("""
        SELECT
            o.order_period,
            COUNT(*) AS total_orders,

            SUM(
                0.22 * (o.gmv - o.discount)
                + o.delivery_fee
            ) AS revenue,

            SUM(r.rider_cost_per_order) AS rider_cost,

            COUNT(*) * 7 AS packaging_cost

        FROM launch_orders o

        JOIN rider_cost r
        ON o.hour = r.hour

        GROUP BY o.order_period
    """)

    # Get fixed night store cost

    report = load_report("advanced_analysis.json")

    fixed_cost = report["night_fixed_cost"]

    data["store_cost"] = 0.0

    data.loc[
        data["order_period"] == "night",
        "store_cost"
    ] = fixed_cost

    # Calculate contribution margin

    data["total_cost"] = (
        data["rider_cost"]
        + data["packaging_cost"]
        + data["store_cost"]
    )

    data["contribution_margin"] = (
        data["revenue"] - data["total_cost"]
    )

    data["margin_per_order"] = (
        data["contribution_margin"]
        / data["total_orders"]
    )

    # Separate day and night data

    day = data[data["order_period"] == "day"].iloc[0]

    night = data[data["order_period"] == "night"].iloc[0]

    # KPI cards

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Day Contribution",
        f"₹{day['contribution_margin'] / 100000:.2f} L"
    )

    col2.metric(
        "Night Contribution",
        f"₹{night['contribution_margin'] / 100000:.2f} L"
    )

    col3.metric(
        "Day Margin / Order",
        f"₹{day['margin_per_order']:.2f}"
    )

    col4.metric(
        "Night Margin / Order",
        f"₹{night['margin_per_order']:.2f}"
    )

    st.divider()

    # Contribution margin chart

    st.subheader("Contribution Margin per Order")

    fig = px.bar(
        data,
        x="order_period",
        y="margin_per_order",
        color="order_period",
        text_auto=".2f",
        color_discrete_map={
            "day": "#22C55E",
            "night": "#EF4444"
        },
        labels={
            "order_period": "Order Period",
            "margin_per_order": "Margin per Order (₹)"
        }
    )

    st.plotly_chart(fig, width="stretch")

    st.divider()

    # Night cost breakdown

    st.subheader("Night Operating Cost Breakdown")

    costs = pd.DataFrame({
        "Cost": [
            "Rider Cost",
            "Packaging Cost",
            "Store Cost"
        ],
        "Amount": [
            night["rider_cost"],
            night["packaging_cost"],
            night["store_cost"]
        ]
    })

    fig = px.pie(
        costs,
        names="Cost",
        values="Amount",
        hole=0.5
    )

    st.plotly_chart(fig, width="stretch")

    st.divider()

    # Financial table

    st.subheader("Detailed Financial Report")

    st.dataframe(
        data.round(2),
        hide_index=True,
        width="stretch"
    )

    # Business insight

    st.subheader("Key Business Insight")

    if night["contribution_margin"] < 0:

        st.error(
            "Night delivery is currently loss-making. "
            "Fixed store operating costs are a major reason."
        )

    else:

        st.success("Night delivery is profitable.")