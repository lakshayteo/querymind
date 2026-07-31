"""
QueryMind — Autonomous Data Analyst Agent

Core loop:
  1. PLAN   - LLM reads the question + schema, writes a SQL query
  2. EXECUTE - run the SQL against SQLite
  3. VERIFY  - if it errors, feed the error back to the LLM and retry (max N times)
  4. SUMMARIZE - LLM turns the result rows into a plain-English answer

This is the "agentic" part: the loop doesn't just fire one query and hope —
it observes failures and corrects itself, which is what separates this from
a basic text-to-SQL wrapper.
"""
import os
import sqlite3
import json
from dataclasses import dataclass, field
from typing import Optional
from groq import Groq

DB_PATH = os.path.join(os.path.dirname(__file__), "db", "ecommerce.db")
MAX_RETRIES = 3
MODEL = "llama-3.3-70b-versatile"  # swap for whichever Groq model you have access to

SCHEMA = """
customers(customer_id, name, region, signup_date)
products(product_id, name, category, price)
orders(order_id, customer_id, order_date, status)   -- status: completed/cancelled/returned/pending
order_items(item_id, order_id, product_id, quantity)
"""


@dataclass
class AgentResult:
    question: str
    sql: Optional[str] = None
    success: bool = False
    rows: list = field(default_factory=list)
    columns: list = field(default_factory=list)
    answer: str = ""
    attempts: int = 0
    error: Optional[str] = None


def _client():
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError("Set GROQ_API_KEY in your environment or a .env file.")
    return Groq(api_key=api_key)


def _llm_write_sql(client, question: str, previous_error: Optional[str] = None,
                    previous_sql: Optional[str] = None) -> str:
    system = (
        "You are a SQLite expert. Given a database schema and a question, "
        "write ONE valid SQLite SELECT query that answers it. "
        "Only use tables/columns from the schema. "
        "\n"
        "RULES:\n"
        "1. Always SELECT the actual value(s) needed to answer the question "
        "(e.g. if asked 'which region has the most X', SELECT both the region "
        "AND the count/sum — never sort by a value in ORDER BY without also "
        "including it in SELECT, since whoever reads the result needs to see "
        "the real number, not guess it).\n"
        "2. Think carefully about the correct grain/level of aggregation. "
        "'Average X per order' means: aggregate X within each order first "
        "(e.g. SUM), then average those per-order totals across orders — "
        "it does NOT mean averaging a raw column directly across all rows, "
        "which answers a different question.\n"
        "3. Avoid join fan-out errors. If a question asks to COUNT or "
        "AVERAGE something from a table that will be joined to a one-to-many "
        "related table (e.g. counting customers per region while also joining "
        "orders), aggregate the many-side table in a subquery FIRST, or use "
        "COUNT(DISTINCT ...) on the correct column, so rows aren't duplicated "
        "by the join before counting.\n"
        "\n"
        "Respond with ONLY the SQL query, no markdown fences, no explanation."
    )
    user = f"Schema:\n{SCHEMA}\n\nQuestion: {question}"
    if previous_error:
        user += (
            f"\n\nYour previous attempt failed.\nPrevious SQL: {previous_sql}\n"
            f"Error: {previous_error}\nFix the query and try again."
        )

    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0,
    )
    sql = resp.choices[0].message.content.strip()
    # strip accidental markdown fences
    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql


def _run_sql(sql: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    try:
        cur.execute(sql)
        rows = cur.fetchall()
        columns = [d[0] for d in cur.description] if cur.description else []
        return rows, columns, None
    except sqlite3.Error as e:
        return None, None, str(e)
    finally:
        conn.close()


def _llm_summarize(client, question: str, columns: list, rows: list) -> str:
    preview = rows[:15]
    truncated_note = ""
    if len(rows) > len(preview):
        truncated_note = (
            f"\n(Note: the query returned {len(rows)} total rows — you are only "
            f"seeing the first {len(preview)} as a preview. If the question asks "
            f"'how many' and the answer is the ROW COUNT itself, use {len(rows)}, "
            f"not the preview length.)"
        )
    system = "You answer the user's question in one or two plain-English sentences based on the query result. Be specific with numbers. Never guess a number that isn't shown to you."
    user = f"Question: {question}\nColumns: {columns}\nTotal rows returned: {len(rows)}\nResult rows (preview): {preview}{truncated_note}"
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        temperature=0,
    )
    return resp.choices[0].message.content.strip()


def run_agent(question: str, max_retries: int = MAX_RETRIES) -> AgentResult:
    client = _client()
    result = AgentResult(question=question)
    previous_error, previous_sql = None, None

    for attempt in range(1, max_retries + 1):
        result.attempts = attempt
        sql = _llm_write_sql(client, question, previous_error, previous_sql)
        result.sql = sql

        rows, columns, error = _run_sql(sql)

        if error is None:
            result.success = True
            result.rows, result.columns = rows, columns
            result.answer = _llm_summarize(client, question, columns, rows)
            return result

        previous_error, previous_sql = error, sql
        result.error = error

    return result  # failed after max_retries


if __name__ == "__main__":
    q = "Which region generated the highest revenue from completed orders?"
    res = run_agent(q)
    print(f"Question: {res.question}")
    print(f"Attempts: {res.attempts}")
    print(f"SQL: {res.sql}")
    print(f"Success: {res.success}")
    print(f"Answer: {res.answer if res.success else res.error}")
