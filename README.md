# QueryMind — Autonomous Data Analyst Agent

An agentic natural-language-to-SQL system that plans, executes, and **self-corrects**
against a real multi-table database — not a single-shot text-to-SQL wrapper.

## Why this is different from a basic NL-to-SQL project
Most "chat with your database" tutorials do one LLM call → run the query → hope
it works. QueryMind treats query generation as an agent loop:

1. **Plan** — LLM reads the schema + question, drafts a SQL query
2. **Execute** — query runs against SQLite
3. **Self-correct** — if it errors (bad column, syntax issue, etc.), the error
   is fed back to the LLM, which revises and retries (up to 3 attempts)
4. **Summarize** — LLM turns raw rows into a plain-English answer

This loop is evaluated on a 25-question benchmark (`eval/benchmark.json`) covering
aggregations, joins across 4 tables, top-N queries, and time-based questions — so
you get a real, defensible accuracy number instead of a demo-only claim.

## Setup
```bash
pip install -r requirements.txt
python db/create_db.py          # generates a 200-customer / 1500-order sample DB
export GROQ_API_KEY="your_key_here"   # get a free key at console.groq.com
```

## Run
```bash
# Interactive demo UI
streamlit run app.py

# Command-line single question
python agent.py

# Full benchmark evaluation (produces eval/results.json)
python eval/run_eval.py
```

## Architecture
```
question --> [LLM: plan SQL] --> [SQLite: execute]
                                        |
                              error? ---+--- success?
                                |               |
                        [LLM: fix SQL]   [LLM: summarize]
                        (retry, max 3)         |
                                              answer
```

## Tech stack
Python, Groq API (Llama 3.3 70B), SQLite, Streamlit, pandas

## Resume bullet suggestions (fill in your actual eval number after running it)
- Built QueryMind, an autonomous NL-to-SQL agent with a self-correcting execution
  loop — achieved a **[X]% success rate** across a 25-question multi-table SQL
  benchmark, requiring self-correction (retry-after-error) on [Y] of the questions.
- Designed a plan-execute-verify agent loop (vs. single-shot text-to-SQL), where
  failed queries are fed back to the LLM with the SQLite error message for
  automatic correction, reducing manual debugging to zero.
- Generated a synthetic multi-table e-commerce dataset (200 customers, 1,500 orders,
  3,700+ line items) to stress-test the agent against realistic joins and aggregations.
