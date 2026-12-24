import streamlit as st
import plotly.express as px

from components.database import run_query


def render():

    st.title("👥 Customer Behaviour")

    st.caption("Understanding customer shopping patterns")

    # Night customer repeat rate

    repeat = run_query("""
        WITH customer_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS orders
            FROM night_orders
            GROUP BY customer_id
        )

        SELECT
            COUNT(*) AS total_customers,

            COUNT(*) FILTER (
                WHERE orders >= 2
            ) AS repeat_customers

        FROM customer_orders
    """).iloc[0]

    total = int(repeat["total_customers"])

    repeated = int(repeat["repeat_customers"])

    repeat_rate = repeated / total * 100

    # KPI cards

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Night Customers", f"{total:,}")

    col2.metric("Repeat Customers", f"{repeated:,}")

    col3.metric("One-time Customers", f"{total - repeated:,}")

    col4.metric("Repeat Rate", f"{repeat_rate:.2f}%")

    st.divider()

    # Day vs night customer metrics

    data = run_query("""
        SELECT
            order_period,

            ROUND(AVG(gmv), 2) AS average_order_value,

            ROUND(
                100.0 * AVG(
                    CASE
                        WHEN delivered_minutes <= promised_minutes
                        THEN 1.0
                        ELSE 0.0
                    END
                ), 2
            ) AS on_time_pct

        FROM launch_orders

        GROUP BY order_period
    """)

    left, right = st.columns(2)

    with left:

        st.subheader("Average Order Value")

        fig = px.bar(
            data,
            x="order_period",
            y="average_order_value",
            color="order_period",
            text_auto=True
        )

        st.plotly_chart(fig, width="stretch")

    with right:

        st.subheader("On-time Delivery (%)")

        fig = px.bar(
            data,
            x="order_period",
            y="on_time_pct",
            color="order_period",
            text_auto=True
        )

        st.plotly_chart(fig, width="stretch")

    # Hourly order pattern

    st.subheader("Hourly Shopping Pattern")

    hourly = run_query("""
        SELECT
            hour,
            COUNT(*) AS orders

        FROM launch_orders

        GROUP BY hour

        ORDER BY hour
    """)

    fig = px.line(
        hourly,
        x="hour",
        y="orders",
        markers=True
    )

    fig.update_xaxes(dtick=1)

    st.plotly_chart(fig, width="stretch")

    # Refund analysis

    st.subheader("Refund Rate Comparison")

    refunds = run_query("""
        SELECT
            o.order_period,

            ROUND(
                100.0 * COALESCE(
                    SUM(r.refund_amount), 0
                ) / SUM(o.gmv), 2
            ) AS refund_rate

        FROM launch_orders o

        LEFT JOIN linked_refunds r
        ON o.order_id = r.original_order_id

        GROUP BY o.order_period
    """)

    fig = px.bar(
        refunds,
        x="order_period",
        y="refund_rate",
        color="order_period",
        text_auto=True
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Business Insight")

    st.info(
        "Night customers show strong repeat usage "
        "and better on-time delivery, but have "
        "lower order values and higher refund rates."
    )