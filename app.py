"""
app.py
Streamlit Web Application for the Multi-Agent OLAP BI Platform (Tier 3)

Run with:   streamlit run app.py
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
import pandas as pd
from orchestrator import Orchestrator
from data_layer import load_data

# ─── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="OLAP BI Assistant",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Session state ───────────────────────────────────────────────────────────
if "orchestrator" not in st.session_state:
    st.session_state.orchestrator = Orchestrator()
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

orc = st.session_state.orchestrator

# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📊 OLAP BI Platform")
    st.markdown("**Multi-Agent Business Intelligence**")
    st.divider()

    df = load_data()
    st.metric("Total Records",    f"{len(df):,}")
    st.metric("Total Revenue",    f"${df['revenue'].sum():,.0f}")
    st.metric("Total Profit",     f"${df['profit'].sum():,.0f}")
    st.metric("Avg Profit Margin",f"{df['profit_margin'].mean():.1f}%")
    st.divider()

    st.markdown("### 💡 Example Queries")
    examples = [
        "Show revenue by region for 2024",
        "Compare 2023 vs 2024 by region",
        "Top 5 countries by revenue",
        "Drill down Q4 2024 by month",
        "Electronics in Europe by subcategory",
        "Year-over-year growth by category",
        "Profit margin by category",
        "Pivot revenue by region and year",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True, key=ex):
            st.session_state.pending_query = ex

    st.divider()
    if st.button("🗑️ Clear Chat", use_container_width=True):
        st.session_state.chat_history = []
        st.session_state.orchestrator = Orchestrator()
        st.rerun()

# ─── Main area ────────────────────────────────────────────────────────────────
st.title("🤖 OLAP Business Intelligence Assistant")
st.caption("Multi-Agent Platform · Tier 3 Capstone · Global Retail Sales 2022-2024")

# Dataset overview tab
tab1, tab2 = st.tabs(["💬 Chat", "📋 Dataset Overview"])

with tab2:
    st.subheader("Dataset Overview")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Revenue by Region**")
        reg = df.groupby("region")["revenue"].sum().reset_index().sort_values("revenue", ascending=False)
        st.bar_chart(reg.set_index("region"))
    with col2:
        st.markdown("**Revenue by Year**")
        yr = df.groupby("year")["revenue"].sum().reset_index()
        st.bar_chart(yr.set_index("year"))

    st.markdown("**Revenue by Category**")
    cat = df.groupby("category")["revenue"].sum().reset_index()
    st.bar_chart(cat.set_index("category"))

    st.markdown("**Sample Data (first 20 rows)**")
    st.dataframe(df.head(20), use_container_width=True)

with tab1:
    # Display chat history
    for entry in st.session_state.chat_history:
        with st.chat_message("user"):
            st.write(entry["query"])
        with st.chat_message("assistant"):
            st.markdown(entry["response"])

    # Handle sidebar button click
    if "pending_query" in st.session_state:
        query = st.session_state.pending_query
        del st.session_state.pending_query
    else:
        query = None

    # Chat input
    user_input = st.chat_input("Ask a business question... (e.g. 'Compare 2023 vs 2024 by region')")
    if user_input:
        query = user_input

    if query:
        with st.chat_message("user"):
            st.write(query)

        with st.chat_message("assistant"):
            with st.spinner("Analyzing with multi-agent pipeline..."):
                try:
                    response = orc.ask(query)
                    st.markdown(response)
                except Exception as e:
                    response = f"⚠️ Error: {str(e)}"
                    st.error(response)

        st.session_state.chat_history.append({"query": query, "response": response})
        st.rerun()
