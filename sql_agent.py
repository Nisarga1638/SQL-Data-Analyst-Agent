"""SQL validation, execution, and response helpers for the prototype."""   

from __future__ import annotations

import re
import sqlite3
import uuid
from datetime import datetime
from typing import Any

import pandas as pd


UNSAFE_KEYWORDS = [
    "DELETE",
    "UPDATE",
    "INSERT",
    "DROP",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "REPLACE",
]


def validate_sql(
    sql: str,
    table_name: str,
    kb_entry: dict[str, Any],
    role: str,
) -> dict[str, Any]:
    """Validate and normalize generated SQL before execution."""
    if not sql or not sql.strip():
        return _validation_result(False, sql, "No SQL was generated.")

    stripped = sql.strip()
    lowered = stripped.lower()

    if "--" in stripped or "/*" in stripped or "*/" in stripped:
        return _validation_result(False, stripped, "SQL comments are not allowed in prototype queries.")

    if ";" in stripped.rstrip(";"):
        return _validation_result(False, stripped, "Multiple SQL statements are not allowed.")

    if not re.match(r"^\s*select\b", stripped, flags=re.IGNORECASE):
        return _validation_result(False, stripped, "Only SELECT statements are allowed.")

    for keyword in UNSAFE_KEYWORDS:
        if re.search(rf"\b{keyword.lower()}\b", lowered):
            return _validation_result(False, stripped, f"Unsafe keyword blocked: {keyword}.")

    if re.search(r"\bselect\s+\*", lowered) or re.search(r",\s*\*", lowered):
        return _validation_result(False, stripped, "SELECT * is not allowed. Queries must name specific columns.")

    table_refs = re.findall(r"\b(?:from|join)\s+([a-zA-Z_][a-zA-Z0-9_]*)", lowered)
    if not table_refs:
        return _validation_result(False, stripped, "Query must reference the selected dataset table.")
    unexpected_tables = sorted({ref for ref in table_refs if ref != table_name.lower()})
    if unexpected_tables:
        return _validation_result(
            False,
            stripped,
            f"Query can only use selected table '{table_name}'. Blocked table(s): {', '.join(unexpected_tables)}.",
        )

    if role != "Admin":
        sensitive_columns = kb_entry.get("sensitive_columns", [])
        select_clause = _select_clause(lowered)
        for column in sensitive_columns:
            if re.search(rf"\b{re.escape(column.lower())}\b", select_clause):
                return _validation_result(
                    False,
                    stripped,
                    f"Sensitive column '{column}' is blocked for Business User access.",
                )

    limited_sql = _ensure_limit(stripped)
    return _validation_result(True, limited_sql, "")


def execute_sql(db_path: str, sql: str) -> pd.DataFrame:
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn)


def build_log_entry(
    username: str,
    role: str,
    dataset_name: str,
    question: str,
    generated_sql: str,
    status: str,
    error_message: str = "",
    row_count: int = 0,
) -> dict[str, Any]:
    return {
        "log_id": str(uuid.uuid4()),
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": username,
        "role": role,
        "dataset": dataset_name,
        "question": question,
        "generated_sql": generated_sql,
        "status": status,
        "error_message": error_message,
        "feedback": "",
        "feedback_comment": "",
        "row_count": row_count,
    }


def executive_summary(question: str, result_df: pd.DataFrame, rule_result: dict[str, Any]) -> str:
    if not rule_result.get("matched"):
        return "I could not confidently generate SQL for this question. Try a suggested question or rephrase."

    if result_df.empty:
        return f"{rule_result.get('summary', 'The query ran successfully.')} No rows matched the current filters."

    numeric_columns = list(result_df.select_dtypes(include="number").columns)
    if len(result_df) == 1 and numeric_columns:
        row = result_df.iloc[0]
        numeric_value = row[numeric_columns[0]]
        category_values = [
            str(row[column])
            for column in result_df.columns
            if column not in numeric_columns and pd.notna(row[column])
        ]
        subject = " / ".join(category_values) if category_values else "the selected metric"
        return f"{rule_result.get('summary')} Top result: {subject} with {numeric_columns[0]} of {numeric_value:,.2f}."

    if numeric_columns:
        metric = numeric_columns[0]
        top_row = result_df.sort_values(metric, ascending=False).iloc[0]
        category_columns = [column for column in result_df.columns if column not in numeric_columns]
        if category_columns:
            category = category_columns[0]
            return (
                f"{rule_result.get('summary')} Highest row by {metric}: "
                f"{top_row[category]} at {top_row[metric]:,.2f}."
            )

    return f"{rule_result.get('summary')} Returned {len(result_df)} row(s) for review."


def confidence_label(score: float) -> str:
    if score >= 0.9:
        return "High"
    if score >= 0.75:
        return "Medium"
    return "Low"


def _validation_result(is_valid: bool, sql: str, error: str) -> dict[str, Any]:
    return {"is_valid": is_valid, "sql": sql, "error": error}


def _ensure_limit(sql: str) -> str:
    if re.search(r"\blimit\s+\d+\b", sql, flags=re.IGNORECASE):
        return sql.rstrip(";")
    return sql.rstrip(" ;") + " LIMIT 100"


def _select_clause(sql: str) -> str:
    match = re.search(r"\bselect\b(.*?)\bfrom\b", sql, flags=re.IGNORECASE | re.DOTALL)
    return match.group(1) if match else sql
