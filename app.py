import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from agent import run_agent

load_dotenv()

st.set_page_config(page_title="QueryMind", page_icon="🧠", layout="centered")
st.title("🧠 QueryMind — Autonomous Data Analyst")
st.caption("Ask a question about the e-commerce database in plain English.")

with st.expander("Example questions"):
    st.markdown(
        "- Which region generated the highest revenue from completed orders?\n"
        "- What are the top 5 best-selling products by quantity?\n"
        "- How many orders were returned last year?"
    )

question = st.text_input("Your question:")

if st.button("Ask QueryMind") and question:
    with st.spinner("Planning query, executing, self-correcting if needed..."):
        result = run_agent(question)

    if result.success:
        st.success(f"Answered in {result.attempts} attempt(s)")
        st.markdown(f"**Answer:** {result.answer}")
        with st.expander("Generated SQL"):
            st.code(result.sql, language="sql")
        if result.rows:
            df = pd.DataFrame(result.rows, columns=result.columns)
            st.dataframe(df)
    else:
        st.error(f"Failed after {result.attempts} attempts.")
        st.code(result.sql, language="sql")
        st.text(result.error)
