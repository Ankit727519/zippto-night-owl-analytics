import streamlit as st
import plotly.express as px

from components.database import run_query, load_report


def render():

    st.title("🌙 Executive Overview")

    st.caption(
        "Zippto Night Owl | 28 Sep – 22 Nov 2026"
    )

    data = run_query("""
        SELECT
            COUNT(*) AS total_orders,

            COUNT(*) FILTER (
                WHERE order_period = 'night'
            ) AS night_orders,

            COUNT(DISTINCT customer_id)
                AS active_customers,

            SUM(gmv) AS total_gmv

        FROM launch_orders
    """).iloc[0]

    advanced = load_report("advanced_analysis.json")

    total_orders = int(data["total_orders"])

    night_orders = int(data["night_orders"])

    night_share = night_orders / total_orders * 100

    night_margin = (
        night_orders *
        advanced["night_variable_margin_per_order"]
        - advanced["night_fixed_cost"]
    )

    # KPI Cards

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Orders",
        f"{total_orders:,}"
    )

    col2.metric(
        "Night Orders",
        f"{night_orders:,}",
        f"{night_share:.2f}% share",
        delta_color="off"
    )

    col3.metric(
    "Night Contribution",
    f"₹{night_margin / 100000:,.2f} L",
    delta="Loss" if night_margin < 0 else "Profit",
    delta_color="inverse" if night_margin < 0 else "normal"
)

    col4.metric(
        "Free Delivery Lift",
        f"+{advanced['experiment_lift_pct']:.2f}%"
    )

    st.divider()

    # Charts

    left, right = st.columns(2)

    with left:

        st.subheader("Day vs Night Orders")

        period_data = run_query("""
            SELECT
                order_period,
                COUNT(*) AS orders
            FROM launch_orders
            GROUP BY order_period
        """)

        fig = px.pie(
            period_data,
            names="order_period",
            values="orders",
            hole=0.65,
            color="order_period",
            color_discrete_map={
                "day": "#64748B",
                "night": "#A3E635"
            }
        )

        fig.update_layout(
            template="plotly_dark",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(fig, width="stretch")

    with right:

        st.subheader("Night Orders by City")

        city_data = run_query("""
            SELECT
                city,
                COUNT(*) AS orders
            FROM night_orders
            GROUP BY city
            ORDER BY orders DESC
        """)

        fig = px.bar(
            city_data,
            x="city",
            y="orders",
            color="city",
            text_auto=True
        )

        fig.update_layout(
            template="plotly_dark",
            showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)"
        )

        st.plotly_chart(fig, width="stretch")

    st.divider()

    # Daily order trends

    st.subheader("Daily Order Trends")

    trends = run_query("""
        SELECT
            order_date,
            order_period,
            COUNT(*) AS orders
        FROM launch_orders
        GROUP BY order_date, order_period
        ORDER BY order_date
    """)

    fig = px.line(
        trends,
        x="order_date",
        y="orders",
        color="order_period",
        color_discrete_map={
            "day": "#38BDF8",
            "night": "#A3E635"
        }
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)"
    )

    st.plotly_chart(fig, width="stretch")

    st.divider()

    # Executive summary

    st.subheader("Executive Verdict")

    st.warning(
        "Night delivery generates customer demand "
        "but currently has a negative contribution margin."
    )

    st.info(
        "Recommendation: Optimize night store operations "
        "and replace blanket free delivery with targeted offers."
    )