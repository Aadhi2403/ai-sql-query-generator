# ui.py

import streamlit as st
import requests

# Set page title
st.title("🚀 AI-Powered SQL Query Generator")

# Input text box for user query
query_input = st.text_input("Enter your natural language query:")

# Generate SQL button
if st.button("Generate SQL"):
    if query_input:
        response = requests.post(
            "http://127.0.0.1:8000/generate_sql/",
            json={"query": query_input},
        )

        sql_query = response.json().get("sql_query", "Error generating query")

        # Display generated SQL
        st.code(sql_query, language="sql")

        # Store SQL query in session state for execution
        st.session_state["generated_sql"] = sql_query
    else:
        st.warning("Please enter a query first.")

# Execute SQL button (only shows if SQL was generated)
if "generated_sql" in st.session_state:
    if st.button("Execute SQL"):
        response = requests.post(
            "http://127.0.0.1:8000/execute_sql/",
            json={"query": st.session_state["generated_sql"]},
        )

        results = response.json().get("results", [])
        optimization_tips = response.json().get(
            "optimization_tips", "No optimization tips available."
        )

        # Display results
        st.subheader("Query Results:")
        st.write(results)

        # Display optimization tips
        st.subheader("Optimization Tips:")
        st.write(optimization_tips)