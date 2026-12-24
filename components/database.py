import duckdb
import streamlit as st
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]

DB_PATH = BASE_DIR / "data/processed/zippto.duckdb"

REPORTS_DIR = BASE_DIR / "reports"


@st.cache_data
def run_query(query):

    with duckdb.connect(
        str(DB_PATH),
        read_only=True
    ) as con:

        return con.execute(query).df()


@st.cache_data
def load_report(filename):

    with open(REPORTS_DIR / filename) as file:

        return json.load(file)