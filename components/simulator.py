import streamlit as st
import pandas as pd
import plotly.express as px
import math

from components.database import load_report


def render():

    st.title("🧮 What-if Simulator")

    st.caption("Simulate different night delivery strategies")

    report = load_report("advanced_analysis.json")

    actual_orders = report["actual_night_orders"]

    actual_margin = report["night_variable_margin_per_order"]

    actual_fixed_cost = report["night_fixed_cost"]

    st.subheader("Change Business Parameters")

    # User inputs

    growth = st.slider(
        "Night Order Growth (%)",
        0, 100, 0
    )

    extra_fee = st.slider(
        "Additional Average Delivery Fee (₹)",
        0, 50, 0
    )

    cost_reduction = st.slider(
        "Store Cost Reduction (%)",
        0, 50, 0
    )

    # Calculate new values

    new_orders = round(
        actual_orders * (1 + growth / 100)
    )

    new_margin = actual_margin + extra_fee

    new_fixed_cost = (
        actual_fixed_cost * (1 - cost_reduction / 100)
    )

    contribution = (
        new_orders * new_margin - new_fixed_cost
    )

    break_even = math.ceil(
        new_fixed_cost / new_margin
    )

    margin_per_order = contribution / new_orders

    # KPI cards

    st.divider()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Projected Orders",
        f"{new_orders:,}"
    )

    col2.metric(
        "Projected Contribution",
        f"₹{contribution / 100000:.2f} L"
    )

    col3.metric(
        "Margin per Order",
        f"₹{margin_per_order:.2f}"
    )

    col4.metric(
        "Break-even Orders",
        f"{break_even:,}"
    )

    if contribution >= 0:

        st.success(
            "This scenario achieves positive contribution."
        )

    else:

        st.error(
            "This scenario is still loss-making."
        )

    # Comparison chart

    actual_contribution = (
        actual_orders * actual_margin - actual_fixed_cost
    )

    data = pd.DataFrame({
        "Scenario": ["Current", "Projected"],
        "Contribution": [
            actual_contribution,
            contribution
        ]
    })

    fig = px.bar(
        data,
        x="Scenario",
        y="Contribution",
        color="Scenario",
        text_auto=".2s"
    )

    st.plotly_chart(fig, width="stretch")

    st.caption(
        "Scenario assumes constant variable costs per order. "
        "Additional delivery fees may affect demand. "
        "This is a simulation, not a demand forecast."
    )