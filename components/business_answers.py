import streamlit as st
import pandas as pd

from components.database import REPORTS_DIR


def render():

    st.title("📋 Business Answers")

    st.caption("All 12 mandatory questions with SQL queries")

    data = pd.read_csv(
        REPORTS_DIR / "business_answers.csv"
    )

    st.metric(
        "Questions Completed",
        f"{len(data)}/12"
    )

    st.download_button(
        label="Download All Answers (CSV)",
        data=data.to_csv(index=False),
        file_name="zippto_business_answers.csv",
        mime="text/csv"
    )

    st.divider()

    for index, row in data.iterrows():

        number = row["question_number"]

        question = row["question"]

        with st.expander(
            f"Q{number}. {question}"
        ):

            st.subheader("Answer")

            st.code(
                row["answer"],
                language="text"
            )

            st.subheader("SQL Query")

            st.code(
                row["sql_query"],
                language="sql"
            )