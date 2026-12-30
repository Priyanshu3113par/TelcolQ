"""Repeatable MySQL loader for TelcoIQ cleaned customer records."""

from __future__ import annotations

import os
from pathlib import Path

import mysql.connector
import pandas as pd
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CLEANED_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_customers.csv"
DEFAULT_SCHEMA_PATH = PROJECT_ROOT / "sql" / "01_database_schema.sql"


def get_mysql_connection(database: str | None = None):
    """Create a MySQL connection from environment variables."""
    load_dotenv(PROJECT_ROOT / ".env")
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", ""),
        database=database,
    )


def execute_sql_script(cursor, sql_path: Path) -> None:
    """Execute a multi-statement SQL file."""
    sql_text = sql_path.read_text(encoding="utf-8")
    for statement in sql_text.split(";"):
        stmt = statement.strip()
        if stmt:
            cursor.execute(stmt)


def load_customers_to_mysql(
    cleaned_path: Path = DEFAULT_CLEANED_PATH,
    schema_path: Path = DEFAULT_SCHEMA_PATH,
    database: str | None = None,
) -> int:
    """Create schema/tables if needed and upsert cleaned customer records into MySQL."""
    load_dotenv(PROJECT_ROOT / ".env")
    db_name = database or os.getenv("MYSQL_DATABASE", "telcoiq")

    conn = get_mysql_connection(database=None)
    try:
        cursor = conn.cursor()
        execute_sql_script(cursor, schema_path)
        conn.commit()
        cursor.close()
    finally:
        conn.close()

    df = pd.read_csv(cleaned_path)
    columns = list(df.columns)
    placeholders = ", ".join(["%s"] * len(columns))
    col_list = ", ".join(f"`{c}`" for c in columns)
    update_clause = ", ".join(f"`{c}` = VALUES(`{c}`)" for c in columns if c != "customerID")

    insert_sql = (
        f"INSERT INTO customers ({col_list}) VALUES ({placeholders}) "
        f"ON DUPLICATE KEY UPDATE {update_clause}"
    )

    records = [tuple(row) for row in df.itertuples(index=False, name=None)]

    conn = get_mysql_connection(database=db_name)
    try:
        cursor = conn.cursor()
        cursor.executemany(insert_sql, records)
        conn.commit()
        inserted = len(records)
        cursor.close()
        return inserted
    finally:
        conn.close()


if __name__ == "__main__":
    count = load_customers_to_mysql()
    print(f"Loaded {count:,} customer records into MySQL.")
