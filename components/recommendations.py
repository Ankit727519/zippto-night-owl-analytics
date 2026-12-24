import streamlit as st
import pandas as pd


def render():

    st.title("💡 Business Recommendations")

    st.caption("Data-driven decisions for Zippto Night Owl")

    st.subheader("Executive Verdict")

    st.warning(
        "Continue night delivery selectively, "
        "but restructure its operating model."
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Night Loss", "₹6.32 L")

    col2.metric("Repeat Rate", "85.72%")

    col3.metric("Order Lift", "+14.85%")

    st.divider()

    st.subheader("City-wise Strategy")

    data = pd.DataFrame({
        "City": [
            "Bengaluru",
            "Mumbai",
            "Gurugram",
            "Hyderabad"
        ],

        "Margin per Order": [
            -1.77,
            -9.41,
            -50.65,
            -52.14
        ],

        "Recommendation": [
            "Continue and optimize",
            "Improve unit economics",
            "Review store operating costs",
            "Review night store coverage"
        ]
    })

    st.dataframe(
        data,
        hide_index=True,
        width="stretch"
    )

    st.divider()

    st.subheader("Recommended Actions")

    st.markdown("""
    ### 1. Replace Blanket Free Delivery

    Free delivery increased night orders by 14.85%,
    but reduced variable contribution per assigned
    customer by approximately 31%.

    Test targeted offers and minimum order thresholds.

    ### 2. Optimize Night Store Operations

    Night stores cost ₹20.61 lakh over eight weeks.

    Review low-demand stores, staffing and
    operating hours.

    ### 3. Prioritize Bengaluru

    Bengaluru is closest to break-even,
    with a loss of only ₹1.77 per night order.

    Test operational improvements here first.

    ### 4. Increase Average Order Value

    Night AOV is ₹475.08 compared to
    day AOV of ₹575.30.

    Test product bundles and minimum basket offers.

    ### 5. Reduce Refunds

    Night refund rate is 2.72% compared to
    day refund rate of 1.81%.

    Investigate product availability and order accuracy.
    """)

    st.divider()

    st.subheader("Break-even Target")

    st.metric(
        "Required Night Orders",
        "42,308"
    )

    st.write(
        "Current night orders: 29,343"
    )

    st.write(
        "Additional orders required: 12,965"
    )

    st.write(
        "Required order growth: 44.18%"
    )

    st.subheader("Analysis Limitations")

    st.markdown("""
    - Results cover only eight weeks after launch.
    - Repeat usage does not prove long-term habit formation.
    - Break-even assumes unchanged unit economics.
    - Contribution margin is not total company profit.
    - Refunds are analyzed separately from the
      specified contribution margin formula.
    - City-level results alone cannot identify
      which individual stores should close.
    """)

    st.success(
        "Final recommendation: Optimize before expanding."
    )