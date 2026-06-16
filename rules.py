"""Deterministic natural-language-to-SQL rules for the prototype."""   

from __future__ import annotations

import re
from typing import Any


REGIONS = ["North", "South", "East", "West"]
KNOWN_CITIES = [
    "Delhi",
    "Jaipur",
    "Lucknow",
    "Chandigarh",
    "Bangalore",
    "Chennai",
    "Hyderabad",
    "Kochi",
    "Mumbai",
    "Pune",
    "Ahmedabad",
    "Surat",
    "Kolkata",
    "Bhubaneswar",
    "Patna",
    "Guwahati",
]


def generate_sql(
    dataset_name: str,
    question: str,
    kb: dict[str, dict[str, Any]],
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a SQL generation result for the selected dataset."""
    kb_entry = kb[dataset_name]
    table_name = kb_entry["table_name"]
    normalized = _normalize(question)
    context = context or {}

    generic_result = _generic_column_list_rule(table_name, normalized, kb_entry)

    if dataset_name == "Sales Data":
        result = _sales_rules(table_name, question, normalized, context)
    elif dataset_name == "Inventory Data":
        result = _inventory_rules(table_name, normalized)
    elif dataset_name == "Customer Data":
        result = _customer_rules(table_name, normalized)
    elif dataset_name == "Finance Data":
        result = _finance_rules(table_name, normalized)
    else:
        result = _no_match()

    if result["matched"]:
        return result
    if generic_result["matched"]:
        return generic_result
    return _no_match()


def _sales_rules(table: str, original_question: str, q: str, context: dict[str, Any]) -> dict[str, Any]:
    drilldown = _sales_drilldown_rules(table, original_question, q, context)
    if drilldown["matched"]:
        return drilldown

    if "compare" in q and "last month" in q:
        return _match(
            sql=(
                "SELECT month, total_revenue "
                "FROM ("
                "SELECT strftime('%Y-%m', order_date) AS month, ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} GROUP BY month ORDER BY month DESC LIMIT 2"
                ") ORDER BY month"
            ),
            summary="Compared revenue for the latest two months available in the Sales Data sample.",
            chart="line",
            grouping="month",
            metric="revenue",
            confidence=0.86,
            followups=["Show by region", "Show by city", "Top 5 products by revenue"],
        )

    if "why" in q and ("drop" in q or "decline" in q) and ("sales" in q or "revenue" in q):
        region = _extract_region(q) or "South"
        return _match(
            sql=(
                "SELECT strftime('%Y-%m', order_date) AS month, city, category, "
                "ROUND(SUM(revenue), 2) AS total_revenue, "
                "ROUND(SUM(profit), 2) AS total_profit, "
                "ROUND(AVG(discount), 3) AS average_discount "
                f"FROM {table} "
                f"WHERE LOWER(region) = LOWER('{_sql_literal(region)}') "
                "GROUP BY month, city, category "
                "ORDER BY month DESC, total_revenue ASC"
            ),
            summary=(
                f"Pulled recent {region} revenue by month, city, and category so the demo can inspect "
                "which slices contributed to a sales decline."
            ),
            chart="bar",
            filters={"region": region},
            grouping="city",
            metric="revenue",
            confidence=0.78,
            followups=["Show by city", "Break it down by product", "Compare this month vs last month"],
        )

    if "monthly" in q and "revenue" in q and ("trend" in q or "month" in q):
        return _match(
            sql=(
                "SELECT strftime('%Y-%m', order_date) AS month, "
                "ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} GROUP BY month ORDER BY month"
            ),
            summary="Calculated monthly revenue trend using order_date.",
            chart="line",
            grouping="month",
            metric="revenue",
            confidence=0.94,
            followups=["Compare this month vs last month", "Show by region", "Show by city"],
        )

    if "top" in q and "product" in q and "revenue" in q:
        limit = _extract_limit(q, default=5)
        return _match(
            sql=(
                "SELECT product, ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} GROUP BY product ORDER BY total_revenue DESC LIMIT {limit}"
            ),
            summary=f"Ranked the top {limit} products by total revenue.",
            chart="bar",
            grouping="product",
            metric="revenue",
            confidence=0.95,
            followups=["Show profit by category", "Show sales by city", "Drill down into South"],
        )

    if "customer segment" in q and "highest" in q and "revenue" in q:
        return _match(
            sql=(
                "SELECT customer_segment, ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} GROUP BY customer_segment ORDER BY total_revenue DESC LIMIT 1"
            ),
            summary="Identified the customer segment with the highest total revenue.",
            chart="metric",
            grouping="customer_segment",
            metric="revenue",
            confidence=0.93,
            followups=["Revenue by customer segment", "Show by region", "Top 5 products by revenue"],
        )

    if "revenue" in q and ("customer segment" in q or "segment" in q):
        return _match(
            sql=(
                "SELECT customer_segment, ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} GROUP BY customer_segment ORDER BY total_revenue DESC"
            ),
            summary="Grouped total revenue by customer segment.",
            chart="bar",
            grouping="customer_segment",
            metric="revenue",
            confidence=0.94,
            followups=["Which customer segment has highest revenue?", "Show by region", "Show by product"],
        )

    if "profit" in q and "category" in q:
        return _match(
            sql=(
                "SELECT category, ROUND(SUM(profit), 2) AS total_profit "
                f"FROM {table} GROUP BY category ORDER BY total_profit DESC"
            ),
            summary="Grouped total profit by category.",
            chart="bar",
            grouping="category",
            metric="profit",
            confidence=0.93,
            followups=["Top 5 products by revenue", "Show revenue by region", "Show monthly revenue trend"],
        )

    city = _extract_city(q)
    if city and ("sales" in q or "revenue" in q):
        return _match(
            sql=(
                "SELECT product, category, ROUND(SUM(revenue), 2) AS total_revenue, "
                "ROUND(SUM(profit), 2) AS total_profit "
                f"FROM {table} WHERE LOWER(city) = LOWER('{_sql_literal(city)}') "
                "GROUP BY product, category ORDER BY total_revenue DESC"
            ),
            summary=f"Filtered Sales Data to {city} and grouped revenue by product and category.",
            chart="bar",
            filters={"city": city},
            grouping="product",
            metric="revenue",
            confidence=0.88,
            followups=["Show by product", "Show profit by category", "Compare this month vs last month"],
        )

    if ("sales" in q or "revenue" in q) and "city" in q:
        return _match(
            sql=(
                "SELECT city, ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} GROUP BY city ORDER BY total_revenue DESC"
            ),
            summary="Grouped total sales revenue by city.",
            chart="bar",
            grouping="city",
            metric="revenue",
            confidence=0.92,
            followups=["Drill down into South", "Show by product", "Show monthly revenue trend"],
        )

    if "revenue" in q and "region" in q:
        return _match(
            sql=(
                "SELECT region, ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} GROUP BY region ORDER BY total_revenue DESC"
            ),
            summary="Grouped total revenue by region.",
            chart="bar",
            grouping="region",
            metric="revenue",
            confidence=0.96,
            followups=["Drill down into South", "Show by city", "Top 5 products by revenue"],
        )

    if "revenue" in q and "channel" in q:
        return _match(
            sql=(
                "SELECT channel, ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} GROUP BY channel ORDER BY total_revenue DESC"
            ),
            summary="Grouped total revenue by sales channel.",
            chart="bar",
            grouping="channel",
            metric="revenue",
            confidence=0.86,
            followups=["Show revenue by region", "Top 5 products by revenue", "Revenue by customer segment"],
        )

    return _no_match()


def _sales_drilldown_rules(
    table: str,
    original_question: str,
    q: str,
    context: dict[str, Any],
) -> dict[str, Any]:
    if context.get("dataset") != "Sales Data":
        context = {}

    if "drill down into" in q:
        target = _extract_after_phrase(original_question, "drill down into") or _extract_region(q)
        region = _normalize_region(target or "")
        if region:
            return _match(
                sql=(
                    "SELECT city, ROUND(SUM(revenue), 2) AS total_revenue, "
                    "ROUND(SUM(profit), 2) AS total_profit "
                    f"FROM {table} WHERE LOWER(region) = LOWER('{_sql_literal(region)}') "
                    "GROUP BY city ORDER BY total_revenue DESC"
                ),
                summary=f"Drilled into {region} region and grouped revenue by city.",
                chart="bar",
                filters={"region": region},
                grouping="city",
                metric="revenue",
                confidence=0.87,
                followups=["Show by product", "Compare this month vs last month", "Show monthly revenue trend"],
            )

    if "show by product" in q or "break it down by product" in q or "breakdown by product" in q:
        where_sql, filters = _where_from_context(context)
        return _match(
            sql=(
                "SELECT product, ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} {where_sql}GROUP BY product ORDER BY total_revenue DESC"
            ),
            summary="Grouped the current sales context by product.",
            chart="bar",
            filters=filters,
            grouping="product",
            metric="revenue",
            confidence=0.82 if filters else 0.76,
            followups=["Show profit by category", "Show by city", "Top 5 products by revenue"],
        )

    if "show by city" in q or "break it down by city" in q or "breakdown by city" in q:
        where_sql, filters = _where_from_context(context)
        return _match(
            sql=(
                "SELECT city, ROUND(SUM(revenue), 2) AS total_revenue "
                f"FROM {table} {where_sql}GROUP BY city ORDER BY total_revenue DESC"
            ),
            summary="Grouped the current sales context by city.",
            chart="bar",
            filters=filters,
            grouping="city",
            metric="revenue",
            confidence=0.82 if filters else 0.76,
            followups=["Show by product", "Top 5 products by revenue", "Show monthly revenue trend"],
        )

    return _no_match()


def _inventory_rules(table: str, q: str) -> dict[str, Any]:
    if "low stock" in q:
        return _match(
            sql=(
                "SELECT item_id, item_name, category, warehouse, region, stock_quantity, "
                "reorder_level, stock_status "
                f"FROM {table} WHERE stock_quantity < reorder_level ORDER BY stock_quantity ASC"
            ),
            summary="Listed inventory items where stock quantity is below reorder level.",
            chart="table",
            grouping="item_name",
            metric="stock_quantity",
            confidence=0.95,
            followups=["Show stock by warehouse", "Show inventory value by category"],
        )

    if "stock" in q and "warehouse" in q:
        return _match(
            sql=(
                "SELECT warehouse, SUM(stock_quantity) AS total_stock "
                f"FROM {table} GROUP BY warehouse ORDER BY total_stock DESC"
            ),
            summary="Grouped available stock by warehouse.",
            chart="bar",
            grouping="warehouse",
            metric="stock_quantity",
            confidence=0.93,
            followups=["Show low stock items", "Show inventory value by category"],
        )

    if "inventory value" in q and "category" in q:
        return _match(
            sql=(
                "SELECT category, ROUND(SUM(stock_quantity * unit_cost), 2) AS inventory_value "
                f"FROM {table} GROUP BY category ORDER BY inventory_value DESC"
            ),
            summary="Calculated inventory value by category using stock_quantity multiplied by unit_cost.",
            chart="bar",
            grouping="category",
            metric="inventory_value",
            confidence=0.92,
            followups=["Show stock by warehouse", "Show low stock items"],
        )

    return _no_match()


def _customer_rules(table: str, q: str) -> dict[str, Any]:
    if "customers" in q and "region" in q:
        return _match(
            sql=(
                "SELECT region, COUNT(*) AS customer_count "
                f"FROM {table} GROUP BY region ORDER BY customer_count DESC"
            ),
            summary="Counted customers by region.",
            chart="bar",
            grouping="region",
            metric="customer_count",
            confidence=0.94,
            followups=["Show churn risk customers", "Show top customers by annual revenue"],
        )

    if "churn risk" in q or "at risk" in q:
        return _match(
            sql=(
                "SELECT customer_name, segment, region, city, industry, churn_risk, total_orders "
                f"FROM {table} ORDER BY churn_risk DESC LIMIT 10"
            ),
            summary="Listed customers with the highest churn risk scores.",
            chart="bar",
            grouping="customer_name",
            metric="churn_risk",
            confidence=0.91,
            followups=["Show customers by region", "Show top customers by annual revenue"],
        )

    if "top" in q and "annual revenue" in q:
        limit = _extract_limit(q, default=10)
        return _match(
            sql=(
                "SELECT customer_name, segment, region, city, annual_revenue, total_orders "
                f"FROM {table} ORDER BY annual_revenue DESC LIMIT {limit}"
            ),
            summary=f"Ranked the top {limit} customers by annual revenue.",
            chart="bar",
            grouping="customer_name",
            metric="annual_revenue",
            confidence=0.92,
            followups=["Show churn risk customers", "Show customers by region"],
        )

    return _no_match()


def _finance_rules(table: str, q: str) -> dict[str, Any]:
    if ("high-risk" in q or "high risk" in q or "over budget" in q) and (
        "cost" in q or "category" in q or "expense" in q
    ):
        return _match(
            sql=(
                "SELECT expense_category, ROUND(SUM(amount), 2) AS total_spend, "
                "ROUND(SUM(budget_amount), 2) AS total_budget, "
                "ROUND(SUM(variance), 2) AS budget_variance "
                f"FROM {table} GROUP BY expense_category "
                "HAVING SUM(variance) > 0 ORDER BY budget_variance DESC LIMIT 10"
            ),
            summary="Identified expense categories where total spend is over budget.",
            chart="bar",
            grouping="expense_category",
            metric="budget_variance",
            confidence=0.87,
            followups=["Show spend by department", "Show budget variance by department", "Show expense by category"],
        )

    if "spend" in q and "department" in q:
        return _match(
            sql=(
                "SELECT department, ROUND(SUM(amount), 2) AS total_spend "
                f"FROM {table} GROUP BY department ORDER BY total_spend DESC"
            ),
            summary="Grouped total spend by department.",
            chart="bar",
            grouping="department",
            metric="amount",
            confidence=0.94,
            followups=["Show budget variance by department", "Show expense by category"],
        )

    if "budget variance" in q and "department" in q:
        return _match(
            sql=(
                "SELECT department, ROUND(SUM(variance), 2) AS budget_variance "
                f"FROM {table} GROUP BY department ORDER BY budget_variance DESC"
            ),
            summary="Grouped budget variance by department.",
            chart="bar",
            grouping="department",
            metric="variance",
            confidence=0.93,
            followups=["Show spend by department", "Show high-risk cost categories"],
        )

    if ("expense" in q or "spend" in q) and "category" in q:
        return _match(
            sql=(
                "SELECT expense_category, ROUND(SUM(amount), 2) AS total_spend "
                f"FROM {table} GROUP BY expense_category ORDER BY total_spend DESC"
            ),
            summary="Grouped expense amount by category.",
            chart="bar",
            grouping="expense_category",
            metric="amount",
            confidence=0.92,
            followups=["Show high-risk cost categories", "Show spend by department"],
        )

    return _no_match()


def _generic_column_list_rule(table: str, q: str, kb_entry: dict[str, Any]) -> dict[str, Any]:
    if not re.search(r"\b(list|show|display|view|get|select)\b", q):
        return _no_match()

    columns = kb_entry.get("columns", [])
    matched_columns: list[str] = []
    for column in columns:
        candidates = {
            column.lower(),
            column.lower().replace("_", " "),
            kb_entry.get("column_business_names", {}).get(column, "").lower(),
        }
        for candidate in candidates:
            if candidate and re.search(rf"\b{re.escape(candidate)}\b", q):
                matched_columns.append(column)
                break

    if not matched_columns:
        return _no_match()

    # Keep generic list queries narrow and demo-safe. Aggregate/trend questions
    # should continue through the explicit business-rule paths above.
    if re.search(r"\b(by|top|trend|monthly|compare|why|sum|total|average|avg|highest|lowest|drill)\b", q):
        return _no_match()

    selected_columns = matched_columns[:6]
    select_sql = ", ".join(selected_columns)
    order_sql = selected_columns[0]
    return _match(
        sql=f"SELECT {select_sql} FROM {table} ORDER BY {order_sql} LIMIT 100",
        summary=f"Listed selected column(s): {', '.join(selected_columns)}.",
        chart="table",
        grouping=selected_columns[0],
        metric=None,
        confidence=0.82,
        followups=[
            "Show customers by region",
            "Show top customers by annual revenue",
            "Show churn risk customers",
        ],
    )


def _match(
    sql: str,
    summary: str,
    chart: str,
    grouping: str | None,
    metric: str | None,
    confidence: float,
    followups: list[str],
    filters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "matched": True,
        "sql": sql,
        "summary": summary,
        "chart": chart,
        "confidence": confidence,
        "followups": followups,
        "context": {
            "grouping": grouping,
            "metric": metric,
            "filters": filters or {},
        },
    }


def _no_match() -> dict[str, Any]:
    return {
        "matched": False,
        "sql": "",
        "summary": "I could not confidently generate SQL for this question.",
        "chart": "table",
        "confidence": 0.25,
        "followups": [],
        "context": {},
    }


def _where_from_context(context: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    filters = context.get("filters") or {}
    if not filters:
        return "", {}
    clauses = []
    for column, value in filters.items():
        if column in {"region", "city", "category", "product", "customer_segment", "channel"}:
            clauses.append(f"LOWER({column}) = LOWER('{_sql_literal(str(value))}')")
    if not clauses:
        return "", {}
    return "WHERE " + " AND ".join(clauses) + " ", filters


def _normalize(question: str) -> str:
    return re.sub(r"\s+", " ", question.lower().strip())


def _extract_limit(q: str, default: int) -> int:
    match = re.search(r"\btop\s+(\d+)\b", q)
    if not match:
        return default
    return max(1, min(int(match.group(1)), 25))


def _extract_region(q: str) -> str | None:
    for region in REGIONS:
        if region.lower() in q:
            return region
    return None


def _normalize_region(value: str) -> str | None:
    lowered = value.lower().strip()
    for region in REGIONS:
        if lowered == region.lower() or region.lower() in lowered:
            return region
    return None


def _extract_city(q: str) -> str | None:
    for city in KNOWN_CITIES:
        if city.lower() in q:
            return city
    return None


def _extract_after_phrase(question: str, phrase: str) -> str | None:
    pattern = re.compile(re.escape(phrase), re.IGNORECASE)
    match = pattern.search(question)
    if not match:
        return None
    remainder = question[match.end() :].strip(" .?!")
    if not remainder:
        return None
    return remainder.split(",")[0].strip()


def _sql_literal(value: str) -> str:
    return value.replace("'", "''")
