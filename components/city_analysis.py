import streamlit as st
import plotly.express as px

from components.database import run_query


def render():

    st.title("🏙️ City Performance")

    st.caption("City-wise night delivery performance")

    # Get city-wise order data

    data = run_query("""
        SELECT
            o.city,

            COUNT(*) AS night_orders,

            SUM(o.gmv) AS total_gmv,

            AVG(o.gmv) AS average_order_value,

            SUM(
                0.22 * (o.gmv - o.discount)
                + o.delivery_fee
            ) AS revenue,

            SUM(r.rider_cost_per_order) AS rider_cost,

            COUNT(*) * 7 AS packaging_cost

        FROM night_orders o

        JOIN rider_cost r
        ON o.hour = r.hour

        GROUP BY o.city
    """)

    # Get city-wise fixed store costs

    store_costs = run_query("""
        SELECT
            city,

            COUNT(*) AS night_stores,

            COUNT(*) * 56 * 2300 AS store_cost

        FROM stores

        WHERE night_enabled = TRUE

        GROUP BY city
    """)

    # Combine both tables

    data = data.merge(store_costs, on="city")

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
        / data["night_orders"]
    )

    # Sort cities by performance

    data = data.sort_values(
        "margin_per_order",
        ascending=False
    )

    # KPI cards

    best_city = data.iloc[0]

    worst_city = data.iloc[-1]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Cities Operating",
        len(data)
    )

    col2.metric(
        "Best Performing City",
        best_city["city"],
        f"₹{best_city['margin_per_order']:.2f}/order",
        delta_color="off"
    )

    col3.metric(
        "Worst Performing City",
        worst_city["city"],
        f"₹{worst_city['margin_per_order']:.2f}/order",
        delta_color="off"
    )

    st.divider()

    # City filter

    selected_city = st.selectbox(
        "Select City",
        ["All Cities"] + data["city"].tolist()
    )

    if selected_city == "All Cities":

        filtered_data = data

    else:

        filtered_data = data[
            data["city"] == selected_city
        ]

    # Night orders chart

    st.subheader("Night Orders by City")

    fig = px.bar(
        filtered_data,
        x="city",
        y="night_orders",
        color="city",
        text_auto=True
    )

    st.plotly_chart(fig, width="stretch")

    # Contribution margin chart

    st.subheader("Contribution Margin per Night Order")

    fig = px.bar(
        filtered_data,
        x="city",
        y="margin_per_order",
        text_auto=".2f",
        color_discrete_sequence=["#EF4444"]
    )

    st.plotly_chart(fig, width="stretch")

    # Total contribution chart

    st.subheader("Total Contribution by City")

    fig = px.bar(
        filtered_data,
        x="city",
        y="contribution_margin",
        color_discrete_sequence=["#F97316"],
        text_auto=".2s"
    )

    st.plotly_chart(fig, width="stretch")

    # Detailed city report

    st.subheader("Detailed City Report")

    st.dataframe(
        filtered_data.round(2),
        hide_index=True,
        width="stretch"
    )

    # Business insight

    st.subheader("Business Insight")

    st.info(
        "Bengaluru is closest to break-even, "
        "while Hyderabad has the highest loss "
        "per night order."
    )