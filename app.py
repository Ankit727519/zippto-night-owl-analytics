import streamlit as st

from components import overview
from components import profitability
from components import city_analysis
from components import customers
from components import experiment
from components import simulator
from components import data_quality
from components import business_answers
from components import recommendations

st.set_page_config(
    page_title="Zippto Night Owl Analytics",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)
st.markdown("""
    <style>
        .stDeployButton {
            display: none !important;
        }

        [data-testid="stToolbar"] {
            display: none !important;
        }

        #MainMenu {
            visibility: hidden;
        }

        footer {
            visibility: hidden;
        }
    </style>
""", unsafe_allow_html=True)
st.sidebar.title("🌙 ZIPPTO")

st.sidebar.caption("NIGHT OWL ANALYTICS")

st.sidebar.divider()

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Profitability Analysis",
        "City Performance",
        "Customer Behaviour",
        "A/B Experiment",
        "What-if Simulator",
        "Data Quality",
        "Business Answers",
        "Recommendations"
    ]
)

st.sidebar.divider()

st.sidebar.caption("India AI Open | Round 2")

st.sidebar.caption("Data Analyst (Gen AI) Build")
if page == "Executive Overview":

    overview.render()

elif page == "Profitability Analysis":

    profitability.render()

elif page == "City Performance":

    city_analysis.render()

elif page == "Customer Behaviour":

    customers.render()

elif page == "A/B Experiment":

    experiment.render()

elif page == "What-if Simulator":

    simulator.render()

elif page == "Data Quality":

    data_quality.render()

elif page == "Business Answers":

    business_answers.render()

elif page == "Recommendations":

    recommendations.render()