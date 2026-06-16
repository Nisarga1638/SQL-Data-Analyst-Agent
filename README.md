# SQL Data Analyst Agent

<!-- python -m streamlit run app.py -->

Local Streamlit prototype for a conversational SQL data analyst agent. Business users ask questions in plain English, the app uses deterministic rules to generate safe SQL, validates the SQL, runs it against local SQLite sample data, and returns an answer with a table, chart, generated SQL, follow-up questions, and governance notes.

## Prototype Scope

This is a proof of concept for manager and team demos. It does not connect to Oracle Fusion, ERP, customer databases, external APIs, or LLM services. All data is mock data stored locally as CSV files and loaded into SQLite.

## Personas

- `admin`: Admin persona with access to all datasets and admin screens.
- `sales_user`: Sales Manager with access to Sales Data and Customer Data.
- `finance_user`: Finance User with access to Finance Data and Sales Data.
- `ops_user`: Operations User with access to Inventory Data and Sales Data.

No password is required for this prototype.

## Agent Architecture

Business User -> Streamlit Chat UI -> Access Control -> SQL Data Analyst Agent -> Knowledge Base -> SQL Generator -> SQL Validator -> SQLite Dataset -> Response Builder -> Answer + SQL + Table + Chart -> Query Logs

Admin -> Dataset Management -> Knowledge Base -> User Access -> Query Logs

The Admin `Agent Architecture` page includes the same flow as a rendered diagram.

## How To Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app creates `sample_data/` on startup if it is missing. Use the sidebar `Reset demo data` button to regenerate mock CSVs, rebuild SQLite, reset the knowledge base, and clear query logs.

## Sample Demo Prompts

Sales User:

- Show revenue by region
- Show monthly revenue trend
- Top 5 products by revenue
- Revenue by customer segment
- Drill down into South
- Show by city

Finance User:

- Show spend by department
- Show budget variance by department
- Show expense by category
- Show high-risk cost categories

Operations User:

- Show low stock items
- Show stock by warehouse
- Show inventory value by category

## What Is Mocked

- User identity and roles
- Dataset permissions
- Business glossary and KPI definitions
- SQL generation rules
- Query logs and feedback
- Sales, inventory, customer, and finance datasets

## Security Guardrails

- Only `SELECT` statements are allowed.
- Unsafe keywords are blocked: `DELETE`, `UPDATE`, `INSERT`, `DROP`, `ALTER`, `TRUNCATE`, `CREATE`, `REPLACE`.
- `SELECT *` is blocked.
- Queries must use only the selected authorized dataset table.
- A `LIMIT 100` is added when a generated SQL query has no limit.
- Sensitive selected columns are blocked for Business Users.
- Unauthorized datasets are not shown in the Business User selector.
- Every question, SQL statement, status, row count, error, and feedback entry is logged.

## Future Enhancements

- Replace deterministic rules with an approved LLM or semantic parser.
- Add row-level and column-level security policies.
- Support joins through governed semantic models.
- Add richer chart recommendation and anomaly explanations.
- Add approval workflow for new datasets.
- Persist user access and knowledge-base edits in a durable database.
- Add automated test coverage for rule generation and SQL validation.
