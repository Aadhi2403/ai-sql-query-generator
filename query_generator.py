# query_generator.py

import os
import re
import sqlparse
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from openai import OpenAI
from database import engine, get_schema

# Load environment variables
load_dotenv()

# Initialize OpenAI client
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def clean_sql_output(response_text):
    """Removes markdown formatting and extracts the raw SQL query."""

    # Remove Markdown code blocks (```sql ... ```)
    clean_query = re.sub(r"```sql\n(.*?)```", r"\1", response_text, flags=re.DOTALL)
    clean_query = re.sub(r"```(.*?)```", r"\1", clean_query, flags=re.DOTALL)

    # Extract SELECT statement
    sql_match = re.search(r"(SELECT .*?;)", clean_query, re.DOTALL | re.IGNORECASE)

    return sql_match.group(0).strip() if sql_match else clean_query.strip()


def validate_sql_query(sql_query):
    """Validates SQL query syntax before execution."""
    try:
        parsed = sqlparse.parse(sql_query)
        if not parsed:
            return False, "Invalid SQL syntax."
        return True, None
    except Exception as e:
        return False, str(e)


def generate_sql_query(nl_query):
    """Converts natural language query into optimized SQL."""

    schema = get_schema()

    schema_text = "\n".join(
        [f"{table}: {', '.join(columns)}" for table, columns in schema.items()]
    )

    prompt = f"""
You are a MySQL expert.

Convert the following natural language request into an optimized MySQL query.

Database Schema:
{schema_text}

User Request:
{nl_query}

Rules:
- Return ONLY the SQL query.
- Do not include explanations.
- Ensure query ends with semicolon.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",  # ✅ Updated model
            messages=[
                {"role": "system", "content": "You are a SQL optimization expert."},
                {"role": "user", "content": prompt},
            ],
            temperature=0,
        )

        raw_sql_query = response.choices[0].message.content.strip()

        clean_query = clean_sql_output(raw_sql_query)

        return clean_query

    except Exception as e:
        print(f"Error generating SQL query: {e}")
        return None


def suggest_index(sql_query):
    """Suggests indexes using EXPLAIN plan."""
    try:
        with engine.connect() as connection:
            explain_query = f"EXPLAIN {sql_query}"
            result = connection.execute(text(explain_query))
            execution_plan = result.fetchall()

        print("\nQuery Execution Plan:")
        for row in execution_plan:
            print(row)

        return "Consider adding indexes on columns used in WHERE or JOIN conditions."

    except Exception as e:
        return f"Could not generate execution plan: {e}"


def execute_query(sql_query):
    """Executes validated SQL query."""

    is_valid, error_msg = validate_sql_query(sql_query)

    if not is_valid:
        print(f"SQL Validation Error: {error_msg}")
        return None

    try:
        with engine.connect() as connection:
            result = connection.execute(text(sql_query))
            fetched_results = result.fetchall()

        index_suggestion = suggest_index(sql_query)

        return {
            "results": [dict(row._mapping) for row in fetched_results],
            "optimization_tips": index_suggestion,
        }

    except SQLAlchemyError as e:
        print(f"Database Execution Error: {e}")
        return None


if __name__ == "__main__":
    user_input = input("Enter your natural language query: ")

    sql_query = generate_sql_query(user_input)

    if sql_query:
        print(f"\nGenerated SQL Query:\n{sql_query}")

        execution_results = execute_query(sql_query)

        if execution_results:
            print("\nQuery Results:")
            for row in execution_results["results"]:
                print(row)

            print("\nOptimization Tips:", execution_results["optimization_tips"])
        else:
            print("No results found or error executing query.")
    else:
        print("Failed to generate a valid SQL query.")