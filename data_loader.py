"""Data setup and persistence helpers for the SQL Data Analyst Agent demo."""

from __future__ import annotations

import csv
import io
import json
import random
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "sample_data"
DB_PATH = DATA_DIR / "demo_datasets.sqlite"
KB_PATH = DATA_DIR / "dataset_knowledge_base.json"
LOG_PATH = DATA_DIR / "query_logs.csv"

LOG_COLUMNS = [
    "log_id",
    "timestamp",
    "user",
    "role",
    "dataset",
    "question",
    "generated_sql",
    "status",
    "error_message",
    "feedback",
    "feedback_comment",
    "row_count",
]


DEFAULT_DATASETS = {
    "Sales Data": {
        "csv_file": "sales_data.csv",
        "table_name": "sales_data",
    },
    "Inventory Data": {
        "csv_file": "inventory_data.csv",
        "table_name": "inventory_data",
    },
    "Customer Data": {
        "csv_file": "customer_data.csv",
        "table_name": "customer_data",
    },
    "Finance Data": {
        "csv_file": "finance_data.csv",
        "table_name": "finance_data",
    },
}


def ensure_sample_data(reset: bool = False) -> None:
    """Create sample CSVs, knowledge base, logs, and SQLite tables."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    missing_csv = any(not (DATA_DIR / meta["csv_file"]).exists() for meta in DEFAULT_DATASETS.values())
    if reset or missing_csv:
        _generate_sales_data(DATA_DIR / "sales_data.csv")
        _generate_inventory_data(DATA_DIR / "inventory_data.csv")
        _generate_customer_data(DATA_DIR / "customer_data.csv")
        _generate_finance_data(DATA_DIR / "finance_data.csv")

    if reset or not KB_PATH.exists():
        save_knowledge_base(build_default_knowledge_base())

    if reset or not LOG_PATH.exists():
        _write_empty_log()

    load_csvs_to_sqlite(load_knowledge_base())


def build_default_knowledge_base() -> dict[str, dict[str, Any]]:
    return {
        "Sales Data": {
            "dataset_name": "Sales Data",
            "business_description": (
                "Mock order-level sales data for revenue, profit, product, region, channel, "
                "city, and customer segment analysis."
            ),
            "table_name": "sales_data",
            "csv_file": "sales_data.csv",
            "columns": [
                "order_id",
                "order_date",
                "region",
                "city",
                "product",
                "category",
                "customer_segment",
                "customer_name",
                "sales_rep",
                "revenue",
                "quantity",
                "discount",
                "profit",
                "channel",
            ],
            "column_business_names": {
                "order_id": "Order ID",
                "order_date": "Order Date",
                "region": "Region",
                "city": "City",
                "product": "Product",
                "category": "Category",
                "customer_segment": "Customer Segment",
                "customer_name": "Customer Name",
                "sales_rep": "Sales Representative",
                "revenue": "Revenue",
                "quantity": "Quantity Sold",
                "discount": "Discount",
                "profit": "Profit",
                "channel": "Sales Channel",
            },
            "column_descriptions": {
                "order_id": "Unique mock order identifier.",
                "order_date": "Date on which the order was booked.",
                "region": "Sales geography grouped as North, South, East, or West.",
                "city": "Customer city associated with the order.",
                "product": "Product or service sold.",
                "category": "Product category used for portfolio analysis.",
                "customer_segment": "Business segment such as Enterprise, SMB, Retail, or Government.",
                "customer_name": "Mock customer account name.",
                "sales_rep": "Mock sales owner for the order.",
                "revenue": "Net sales revenue after discount.",
                "quantity": "Units sold.",
                "discount": "Discount percentage applied to the order.",
                "profit": "Estimated profit amount.",
                "channel": "Route to market such as Direct, Partner, or Online.",
            },
            "sensitive_columns": ["customer_name", "sales_rep"],
            "allowed_metrics": ["SUM(revenue)", "SUM(profit)", "SUM(quantity)", "AVG(discount)"],
            "allowed_dimensions": [
                "region",
                "city",
                "product",
                "category",
                "customer_segment",
                "channel",
                "order_date",
            ],
            "sample_questions": [
                "Show revenue by region",
                "Show monthly revenue trend",
                "Top 5 products by revenue",
                "Revenue by customer segment",
                "Which customer segment has highest revenue?",
                "Why did sales drop in South region?",
                "Drill down into South",
                "Show by city",
            ],
            "glossary": {
                "Revenue": "SUM(revenue)",
                "Profit": "SUM(profit)",
                "Quantity Sold": "SUM(quantity)",
                "Average Discount": "AVG(discount)",
                "Region": "region",
                "Customer Segment": "customer_segment",
                "Monthly Trend": "Group by month extracted from order_date",
            },
        },
        "Inventory Data": {
            "dataset_name": "Inventory Data",
            "business_description": (
                "Mock inventory availability data by warehouse, region, supplier, category, "
                "stock quantity, reorder threshold, and stock status."
            ),
            "table_name": "inventory_data",
            "csv_file": "inventory_data.csv",
            "columns": [
                "item_id",
                "item_name",
                "category",
                "warehouse",
                "region",
                "stock_quantity",
                "reorder_level",
                "unit_cost",
                "supplier_name",
                "last_restock_date",
                "stock_status",
            ],
            "column_business_names": {
                "item_id": "Item ID",
                "item_name": "Item Name",
                "category": "Category",
                "warehouse": "Warehouse",
                "region": "Region",
                "stock_quantity": "Stock Quantity",
                "reorder_level": "Reorder Level",
                "unit_cost": "Unit Cost",
                "supplier_name": "Supplier",
                "last_restock_date": "Last Restock Date",
                "stock_status": "Stock Status",
            },
            "column_descriptions": {
                "item_id": "Unique mock inventory item identifier.",
                "item_name": "Inventory item name.",
                "category": "Inventory category.",
                "warehouse": "Warehouse where the item is stored.",
                "region": "Region served by the warehouse.",
                "stock_quantity": "Current available stock.",
                "reorder_level": "Threshold below which replenishment is recommended.",
                "unit_cost": "Mock unit acquisition cost.",
                "supplier_name": "Mock supplier name.",
                "last_restock_date": "Most recent restock date.",
                "stock_status": "Derived stock health label.",
            },
            "sensitive_columns": ["supplier_name"],
            "allowed_metrics": ["SUM(stock_quantity)", "SUM(stock_quantity * unit_cost)"],
            "allowed_dimensions": ["category", "warehouse", "region", "stock_status"],
            "sample_questions": [
                "Show low stock items",
                "Show stock by warehouse",
                "Show inventory value by category",
            ],
            "glossary": {
                "Total Stock": "SUM(stock_quantity)",
                "Low Stock": "stock_quantity below reorder_level",
                "Inventory Value": "stock_quantity * unit_cost",
            },
        },
        "Customer Data": {
            "dataset_name": "Customer Data",
            "business_description": (
                "Mock customer account data for segment, industry, revenue band, total orders, "
                "churn risk, geography, and account ownership."
            ),
            "table_name": "customer_data",
            "csv_file": "customer_data.csv",
            "columns": [
                "customer_id",
                "customer_name",
                "segment",
                "region",
                "city",
                "industry",
                "annual_revenue",
                "total_orders",
                "churn_risk",
                "account_owner",
            ],
            "column_business_names": {
                "customer_id": "Customer ID",
                "customer_name": "Customer Name",
                "segment": "Segment",
                "region": "Region",
                "city": "City",
                "industry": "Industry",
                "annual_revenue": "Annual Revenue",
                "total_orders": "Total Orders",
                "churn_risk": "Churn Risk",
                "account_owner": "Account Owner",
            },
            "column_descriptions": {
                "customer_id": "Unique mock customer identifier.",
                "customer_name": "Mock customer account name.",
                "segment": "Customer segment.",
                "region": "Customer region.",
                "city": "Customer city.",
                "industry": "Customer industry.",
                "annual_revenue": "Mock annual revenue associated with the account.",
                "total_orders": "Total mock historical orders.",
                "churn_risk": "Risk score from 0 to 1 where higher means greater churn risk.",
                "account_owner": "Internal account owner.",
            },
            "sensitive_columns": ["customer_id", "account_owner"],
            "allowed_metrics": ["COUNT(*)", "SUM(annual_revenue)", "AVG(churn_risk)"],
            "allowed_dimensions": ["segment", "region", "city", "industry"],
            "sample_questions": [
                "Show customers by region",
                "Show churn risk customers",
                "Show top customers by annual revenue",
            ],
            "glossary": {
                "Customer Count": "COUNT(*)",
                "Churn Risk": "Higher churn_risk means higher likelihood of churn",
                "Annual Revenue": "annual_revenue",
            },
        },
        "Finance Data": {
            "dataset_name": "Finance Data",
            "business_description": (
                "Mock expense transactions for spend, budget, variance, department, cost center, "
                "expense category, region, and owner analysis."
            ),
            "table_name": "finance_data",
            "csv_file": "finance_data.csv",
            "columns": [
                "transaction_id",
                "transaction_date",
                "department",
                "cost_center",
                "expense_category",
                "amount",
                "budget_amount",
                "variance",
                "region",
                "owner",
            ],
            "column_business_names": {
                "transaction_id": "Transaction ID",
                "transaction_date": "Transaction Date",
                "department": "Department",
                "cost_center": "Cost Center",
                "expense_category": "Expense Category",
                "amount": "Spend Amount",
                "budget_amount": "Budget Amount",
                "variance": "Budget Variance",
                "region": "Region",
                "owner": "Owner",
            },
            "column_descriptions": {
                "transaction_id": "Unique mock finance transaction identifier.",
                "transaction_date": "Date of expense transaction.",
                "department": "Department accountable for spend.",
                "cost_center": "Cost center code.",
                "expense_category": "Expense category.",
                "amount": "Actual expense amount.",
                "budget_amount": "Allocated budget for the transaction category.",
                "variance": "amount minus budget_amount.",
                "region": "Region associated with the cost.",
                "owner": "Internal budget owner.",
            },
            "sensitive_columns": ["owner"],
            "allowed_metrics": ["SUM(amount)", "SUM(budget_amount)", "SUM(variance)"],
            "allowed_dimensions": ["department", "cost_center", "expense_category", "region", "transaction_date"],
            "sample_questions": [
                "Show spend by department",
                "Show budget variance by department",
                "Show expense by category",
                "Show high-risk cost categories",
            ],
            "glossary": {
                "Total Spend": "SUM(amount)",
                "Budget Variance": "SUM(amount - budget_amount)",
                "Over Budget": "amount greater than budget_amount",
            },
        },
    }


def load_knowledge_base() -> dict[str, dict[str, Any]]:
    if not KB_PATH.exists():
        return build_default_knowledge_base()
    with KB_PATH.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def save_knowledge_base(kb: dict[str, dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with KB_PATH.open("w", encoding="utf-8") as handle:
        json.dump(kb, handle, indent=2)


def load_csvs_to_sqlite(kb: dict[str, dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        for dataset in kb.values():
            csv_file = dataset.get("csv_file")
            table_name = dataset.get("table_name")
            if not csv_file or not table_name:
                continue
            csv_path = DATA_DIR / csv_file
            if csv_path.exists():
                _load_csv_to_table(conn, csv_path, table_name)


def get_table_row_count(table_name: str) -> int:
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(f"SELECT COUNT(*) FROM {_quote_identifier(table_name)}")
        return int(cursor.fetchone()[0])


def get_table_schema(table_name: str) -> list[dict[str, Any]]:
    with sqlite3.connect(DB_PATH) as conn:
        rows = conn.execute(f"PRAGMA table_info({_quote_identifier(table_name)})").fetchall()
    return [
        {
            "column_id": row[0],
            "name": row[1],
            "type": row[2],
            "not_null": bool(row[3]),
            "default_value": row[4],
            "primary_key": bool(row[5]),
        }
        for row in rows
    ]


def get_table_preview(table_name: str, limit: int = 20):
    import pandas as pd

    safe_limit = max(1, min(int(limit), 100))
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(
            f"SELECT * FROM {_quote_identifier(table_name)} LIMIT {safe_limit}",
            conn,
        )


def load_query_logs():
    import pandas as pd

    if not LOG_PATH.exists():
        _write_empty_log()
    return pd.read_csv(LOG_PATH)


def append_query_log(entry: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not LOG_PATH.exists():
        _write_empty_log()
    normalized = {column: entry.get(column, "") for column in LOG_COLUMNS}
    with LOG_PATH.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=LOG_COLUMNS)
        writer.writerow(normalized)


def update_query_feedback(log_id: str, feedback: str, comment: str) -> None:
    if not LOG_PATH.exists():
        return
    with LOG_PATH.open("r", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        if row.get("log_id") == log_id:
            row["feedback"] = feedback
            row["feedback_comment"] = comment
    with LOG_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=LOG_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def register_uploaded_dataset(
    file_obj: Any,
    dataset_name: str,
    description: str,
    kb: dict[str, dict[str, Any]],
) -> tuple[str, dict[str, dict[str, Any]]]:
    content = file_obj.getvalue().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))
    rows = list(reader)
    if not reader.fieldnames:
        raise ValueError("Uploaded CSV must include a header row.")
    if not rows:
        raise ValueError("Uploaded CSV must include at least one data row.")

    display_name = dataset_name.strip() or Path(file_obj.name).stem.replace("_", " ").title()
    if display_name in kb:
        suffix = 2
        base = display_name
        while f"{base} {suffix}" in kb:
            suffix += 1
        display_name = f"{base} {suffix}"

    table_name = sanitize_table_name(display_name)
    existing_tables = {entry.get("table_name") for entry in kb.values()}
    if table_name in existing_tables:
        suffix = 2
        base_table = table_name
        while f"{base_table}_{suffix}" in existing_tables:
            suffix += 1
        table_name = f"{base_table}_{suffix}"

    csv_file = f"{table_name}.csv"
    _write_csv(DATA_DIR / csv_file, rows, reader.fieldnames)

    columns = list(reader.fieldnames)
    numeric_columns = _infer_numeric_columns(rows, columns)
    kb[display_name] = {
        "dataset_name": display_name,
        "business_description": description.strip() or "Uploaded CSV dataset registered for prototype analysis.",
        "table_name": table_name,
        "csv_file": csv_file,
        "columns": columns,
        "column_business_names": {column: column.replace("_", " ").title() for column in columns},
        "column_descriptions": {column: "Uploaded CSV column." for column in columns},
        "sensitive_columns": [],
        "allowed_metrics": [f"SUM({column})" for column in numeric_columns],
        "allowed_dimensions": [column for column in columns if column not in numeric_columns],
        "sample_questions": ["Preview this dataset", "Show row count"],
        "glossary": {
            "Uploaded Dataset": "CSV file uploaded by Admin for demo use.",
            "Row Count": "COUNT(*)",
        },
    }
    save_knowledge_base(kb)
    load_csvs_to_sqlite(kb)
    return display_name, kb


def sanitize_table_name(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_]+", "_", value.strip().lower()).strip("_")
    if not cleaned:
        cleaned = "uploaded_dataset"
    if cleaned[0].isdigit():
        cleaned = f"dataset_{cleaned}"
    return cleaned


def _generate_sales_data(path: Path) -> None:
    random.seed(42)
    products = {
        "Laptop": ("Hardware", 78000, 0.22),
        "Monitor": ("Hardware", 22000, 0.24),
        "Keyboard": ("Hardware", 4500, 0.28),
        "Printer": ("Hardware", 31000, 0.18),
        "Network Router": ("Hardware", 18500, 0.21),
        "CRM Subscription": ("Software", 56000, 0.42),
        "Cloud Storage": ("Software", 42000, 0.39),
        "Support Package": ("Services", 36000, 0.34),
        "Implementation Service": ("Services", 92000, 0.31),
        "Office Chair": ("Furniture", 12500, 0.20),
        "Desk": ("Furniture", 21500, 0.19),
        "Tablet": ("Hardware", 28000, 0.23),
    }
    cities_by_region = {
        "North": ["Delhi", "Jaipur", "Lucknow", "Chandigarh"],
        "South": ["Bangalore", "Chennai", "Hyderabad", "Kochi"],
        "West": ["Mumbai", "Pune", "Ahmedabad", "Surat"],
        "East": ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
    }
    segments = ["Enterprise", "SMB", "Retail", "Government", "Healthcare"]
    customer_prefixes = ["Apex", "Nimbus", "Vertex", "Summit", "Nova", "Urban", "Prime", "Pioneer"]
    customer_suffixes = ["Retail", "Systems", "Foods", "Logistics", "Health", "Bank", "Infra", "Digital"]
    reps = ["Ananya Rao", "Rahul Mehta", "Kavya Iyer", "Amit Verma", "Neha Shah", "Farhan Khan"]
    channels = ["Direct", "Partner", "Online"]

    rows: list[dict[str, Any]] = []
    start_month = date(2025, 7, 1)
    for index in range(1, 181):
        region = random.choice(list(cities_by_region.keys()))
        city = random.choice(cities_by_region[region])
        product = random.choice(list(products.keys()))
        category, base_price, margin = products[product]
        order_date = _add_months(start_month, (index - 1) % 12) + timedelta(days=random.randint(0, 26))
        quantity = random.randint(1, 8)
        discount = round(random.uniform(0.02, 0.18), 2)
        if region == "South" and order_date >= date(2026, 5, 1):
            quantity = max(1, int(quantity * 0.55))
            discount = round(min(discount + 0.08, 0.28), 2)
        revenue = round(base_price * quantity * (1 - discount), 2)
        profit = round(revenue * (margin - discount * 0.25), 2)
        rows.append(
            {
                "order_id": f"SO-{index:05d}",
                "order_date": order_date.isoformat(),
                "region": region,
                "city": city,
                "product": product,
                "category": category,
                "customer_segment": random.choice(segments),
                "customer_name": f"{random.choice(customer_prefixes)} {random.choice(customer_suffixes)}",
                "sales_rep": random.choice(reps),
                "revenue": revenue,
                "quantity": quantity,
                "discount": discount,
                "profit": profit,
                "channel": random.choice(channels),
            }
        )

    _write_csv(
        path,
        rows,
        [
            "order_id",
            "order_date",
            "region",
            "city",
            "product",
            "category",
            "customer_segment",
            "customer_name",
            "sales_rep",
            "revenue",
            "quantity",
            "discount",
            "profit",
            "channel",
        ],
    )


def _generate_inventory_data(path: Path) -> None:
    random.seed(43)
    categories = ["Hardware", "Software Kits", "Spare Parts", "Packaging", "Furniture", "Consumables"]
    warehouses = ["Bangalore WH", "Delhi WH", "Mumbai WH", "Kolkata WH", "Hyderabad WH"]
    region_by_warehouse = {
        "Bangalore WH": "South",
        "Hyderabad WH": "South",
        "Delhi WH": "North",
        "Mumbai WH": "West",
        "Kolkata WH": "East",
    }
    item_names = [
        "Laptop Dock",
        "Barcode Scanner",
        "Thermal Printer",
        "Router Kit",
        "Monitor Arm",
        "Access Point",
        "Packaging Box",
        "USB Hub",
        "POS Stand",
        "Office Chair",
        "Service Toolkit",
        "Toner Cartridge",
        "Cable Bundle",
        "Tablet Case",
        "Server Rail",
    ]
    suppliers = ["Delta Supplies", "Orbit Traders", "Vector Components", "PrimeSource", "Metro Industrial"]
    rows: list[dict[str, Any]] = []
    for index in range(1, 76):
        warehouse = random.choice(warehouses)
        reorder_level = random.randint(20, 85)
        stock_quantity = random.randint(0, 180)
        if index % 9 == 0:
            stock_quantity = random.randint(0, max(1, reorder_level - 2))
        if stock_quantity == 0:
            stock_status = "Out of Stock"
        elif stock_quantity < reorder_level:
            stock_status = "Low Stock"
        else:
            stock_status = "Healthy"
        rows.append(
            {
                "item_id": f"ITM-{index:04d}",
                "item_name": f"{random.choice(item_names)} {index}",
                "category": random.choice(categories),
                "warehouse": warehouse,
                "region": region_by_warehouse[warehouse],
                "stock_quantity": stock_quantity,
                "reorder_level": reorder_level,
                "unit_cost": round(random.uniform(450, 28500), 2),
                "supplier_name": random.choice(suppliers),
                "last_restock_date": (date(2026, 1, 1) + timedelta(days=random.randint(0, 150))).isoformat(),
                "stock_status": stock_status,
            }
        )
    _write_csv(
        path,
        rows,
        [
            "item_id",
            "item_name",
            "category",
            "warehouse",
            "region",
            "stock_quantity",
            "reorder_level",
            "unit_cost",
            "supplier_name",
            "last_restock_date",
            "stock_status",
        ],
    )


def _generate_customer_data(path: Path) -> None:
    random.seed(44)
    regions = {
        "North": ["Delhi", "Jaipur", "Lucknow", "Chandigarh"],
        "South": ["Bangalore", "Chennai", "Hyderabad", "Kochi"],
        "West": ["Mumbai", "Pune", "Ahmedabad", "Surat"],
        "East": ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
    }
    industries = ["Manufacturing", "Retail", "Healthcare", "Financial Services", "Technology", "Logistics"]
    segments = ["Enterprise", "SMB", "Retail", "Government", "Healthcare"]
    owners = ["Ananya Rao", "Rahul Mehta", "Kavya Iyer", "Amit Verma", "Neha Shah", "Farhan Khan"]
    names = ["Apex", "Nimbus", "Vertex", "Summit", "Nova", "Urban", "Prime", "Pioneer", "Zenith", "Meridian"]
    suffixes = ["Retail", "Systems", "Foods", "Logistics", "Health", "Bank", "Infra", "Digital", "Motors"]
    rows: list[dict[str, Any]] = []
    for index in range(1, 71):
        region = random.choice(list(regions.keys()))
        annual_revenue = round(random.uniform(250000, 8500000), 2)
        total_orders = random.randint(3, 95)
        churn_risk = round(min(0.95, max(0.03, random.betavariate(2, 5) + (0.12 if total_orders < 12 else 0))), 2)
        rows.append(
            {
                "customer_id": f"CUST-{index:04d}",
                "customer_name": f"{random.choice(names)} {random.choice(suffixes)} {index}",
                "segment": random.choice(segments),
                "region": region,
                "city": random.choice(regions[region]),
                "industry": random.choice(industries),
                "annual_revenue": annual_revenue,
                "total_orders": total_orders,
                "churn_risk": churn_risk,
                "account_owner": random.choice(owners),
            }
        )
    _write_csv(
        path,
        rows,
        [
            "customer_id",
            "customer_name",
            "segment",
            "region",
            "city",
            "industry",
            "annual_revenue",
            "total_orders",
            "churn_risk",
            "account_owner",
        ],
    )


def _generate_finance_data(path: Path) -> None:
    random.seed(45)
    departments = ["Sales", "Marketing", "Operations", "Finance", "HR", "IT", "Customer Support"]
    cost_centers = {
        "Sales": ["SAL-101", "SAL-102"],
        "Marketing": ["MKT-201", "MKT-202"],
        "Operations": ["OPS-301", "OPS-302"],
        "Finance": ["FIN-401"],
        "HR": ["HR-501"],
        "IT": ["IT-601", "IT-602"],
        "Customer Support": ["CS-701"],
    }
    categories = ["Travel", "Software", "Facilities", "Consulting", "Marketing", "Logistics", "Training", "Cloud"]
    owners = ["Priya Nair", "Sanjay Das", "Mira Kapoor", "Vikram Bose", "Leena Menon", "Arjun Sen"]
    regions = ["North", "South", "West", "East"]
    rows: list[dict[str, Any]] = []
    start_month = date(2025, 7, 1)
    for index in range(1, 91):
        department = random.choice(departments)
        transaction_date = _add_months(start_month, (index - 1) % 12) + timedelta(days=random.randint(0, 26))
        base_budget = random.uniform(18000, 185000)
        category = random.choice(categories)
        overrun_factor = 1.18 if category in {"Travel", "Cloud", "Consulting"} and index % 4 == 0 else 1.0
        amount = round(base_budget * random.uniform(0.72, 1.34) * overrun_factor, 2)
        budget_amount = round(base_budget, 2)
        rows.append(
            {
                "transaction_id": f"FIN-{index:05d}",
                "transaction_date": transaction_date.isoformat(),
                "department": department,
                "cost_center": random.choice(cost_centers[department]),
                "expense_category": category,
                "amount": amount,
                "budget_amount": budget_amount,
                "variance": round(amount - budget_amount, 2),
                "region": random.choice(regions),
                "owner": random.choice(owners),
            }
        )
    _write_csv(
        path,
        rows,
        [
            "transaction_id",
            "transaction_date",
            "department",
            "cost_center",
            "expense_category",
            "amount",
            "budget_amount",
            "variance",
            "region",
            "owner",
        ],
    )


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_empty_log() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=LOG_COLUMNS)
        writer.writeheader()


def _load_csv_to_table(conn: sqlite3.Connection, csv_path: Path, table_name: str) -> None:
    with csv_path.open("r", newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        columns = list(reader.fieldnames or [])
    if not columns:
        return

    types = {column: _infer_sql_type([row.get(column, "") for row in rows]) for column in columns}
    conn.execute(f"DROP TABLE IF EXISTS {_quote_identifier(table_name)}")
    column_sql = ", ".join(f"{_quote_identifier(column)} {types[column]}" for column in columns)
    conn.execute(f"CREATE TABLE {_quote_identifier(table_name)} ({column_sql})")
    placeholders = ", ".join(["?"] * len(columns))
    quoted_columns = ", ".join(_quote_identifier(column) for column in columns)
    insert_sql = f"INSERT INTO {_quote_identifier(table_name)} ({quoted_columns}) VALUES ({placeholders})"
    converted_rows = [[_convert_value(row.get(column, ""), types[column]) for column in columns] for row in rows]
    conn.executemany(insert_sql, converted_rows)
    conn.commit()


def _infer_sql_type(values: list[str]) -> str:
    non_empty = [value for value in values if str(value).strip() != ""]
    if not non_empty:
        return "TEXT"
    if all(_is_int(value) for value in non_empty):
        return "INTEGER"
    if all(_is_float(value) for value in non_empty):
        return "REAL"
    return "TEXT"


def _convert_value(value: str, sql_type: str) -> Any:
    if value == "":
        return None
    if sql_type == "INTEGER":
        return int(value)
    if sql_type == "REAL":
        return float(value)
    return value


def _infer_numeric_columns(rows: list[dict[str, str]], columns: list[str]) -> list[str]:
    numeric_columns = []
    for column in columns:
        values = [row.get(column, "") for row in rows[:50] if row.get(column, "") != ""]
        if values and all(_is_float(value) for value in values):
            numeric_columns.append(column)
    return numeric_columns


def _is_int(value: Any) -> bool:
    try:
        int(str(value))
        return True
    except ValueError:
        return False


def _is_float(value: Any) -> bool:
    try:
        float(str(value))
        return True
    except ValueError:
        return False


def _quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _add_months(start: date, months: int) -> date:
    month = start.month - 1 + months
    year = start.year + month // 12
    month = month % 12 + 1
    return date(year, month, start.day)
