from __future__ import annotations

import os
import sqlite3
from pathlib import Path
from typing import Any

from fastmcp import FastMCP
from starlette.responses import JSONResponse


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("SQLITE_DATA_DIR", BASE_DIR / "data")).resolve()

DATABASES = {
    "bookstore": DATA_DIR / "bookstore.db",
    "logistics": DATA_DIR / "logistics.db",
}

mcp = FastMCP("SQLite Multi-DB Demo MCP")


def _get_database_path(database: str) -> Path:
    db_key = database.strip().lower()
    if db_key not in DATABASES:
        allowed = ", ".join(sorted(DATABASES))
        raise ValueError(f"Unknown database '{database}'. Allowed databases: {allowed}")

    db_path = DATABASES[db_key]
    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file not found: {db_path}. Run `python create_databases.py` first."
        )
    return db_path


def _connect(database: str) -> sqlite3.Connection:
    conn = sqlite3.connect(_get_database_path(database))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(row) for row in rows]


def _quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _table_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    ).fetchall()
    return {row["name"] for row in rows}


def _ensure_table(conn: sqlite3.Connection, table: str) -> str:
    table_name = table.strip()
    if table_name not in _table_names(conn):
        raise ValueError(f"Unknown table '{table}'. Use list_tables first.")
    return table_name


@mcp.custom_route("/health", methods=["GET"])
async def health_check(request) -> JSONResponse:
    return JSONResponse(
        {
            "status": "healthy",
            "service": "sqlite-multi-db-mcp",
            "databases": sorted(DATABASES),
        }
    )


@mcp.tool
def list_databases() -> list[dict[str, Any]]:
    """Show the available SQLite databases exposed by this MCP server."""
    databases = []
    for name, path in sorted(DATABASES.items()):
        databases.append(
            {
                "name": name,
                "path": str(path),
                "exists": path.exists(),
                "size_bytes": path.stat().st_size if path.exists() else 0,
            }
        )
    return databases


@mcp.tool
def list_tables(database: str) -> list[dict[str, Any]]:
    """Show all user tables in one database with row counts."""
    with _connect(database) as conn:
        result = []
        for table in sorted(_table_names(conn)):
            count = conn.execute(
                f"SELECT COUNT(*) AS count FROM {_quote_identifier(table)}"
            ).fetchone()["count"]
            result.append({"table": table, "row_count": count})
        return result


@mcp.tool
def describe_table(database: str, table: str) -> dict[str, Any]:
    """Show columns and foreign keys for a table."""
    with _connect(database) as conn:
        table_name = _ensure_table(conn, table)
        columns = _rows_to_dicts(
            conn.execute(f"PRAGMA table_info({_quote_identifier(table_name)})").fetchall()
        )
        foreign_keys = _rows_to_dicts(
            conn.execute(
                f"PRAGMA foreign_key_list({_quote_identifier(table_name)})"
            ).fetchall()
        )
        return {
            "database": database.strip().lower(),
            "table": table_name,
            "columns": columns,
            "foreign_keys": foreign_keys,
        }


@mcp.tool
def show_table_data(
    database: str,
    table: str,
    limit: int = 20,
    offset: int = 0,
) -> dict[str, Any]:
    """Show rows from any table in any exposed database."""
    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100")
    if offset < 0:
        raise ValueError("offset must be 0 or greater")

    with _connect(database) as conn:
        table_name = _ensure_table(conn, table)
        quoted_table = _quote_identifier(table_name)
        total_rows = conn.execute(f"SELECT COUNT(*) AS count FROM {quoted_table}").fetchone()[
            "count"
        ]
        rows = conn.execute(
            f"SELECT * FROM {quoted_table} LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()
        return {
            "database": database.strip().lower(),
            "table": table_name,
            "limit": limit,
            "offset": offset,
            "total_rows": total_rows,
            "rows": _rows_to_dicts(rows),
        }


@mcp.tool
def search_books(query: str = "", genre: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
    """Search bookstore books with author details."""
    if limit < 1 or limit > 50:
        raise ValueError("limit must be between 1 and 50")

    filters = []
    params: list[Any] = []
    if query.strip():
        filters.append("(LOWER(b.title) LIKE ? OR LOWER(a.name) LIKE ?)")
        like_value = f"%{query.strip().lower()}%"
        params.extend([like_value, like_value])
    if genre:
        filters.append("LOWER(b.genre) = ?")
        params.append(genre.strip().lower())

    where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""
    params.append(limit)

    with _connect("bookstore") as conn:
        rows = conn.execute(
            f"""
            SELECT
                b.book_id,
                b.title,
                b.genre,
                b.price,
                b.published_year,
                a.name AS author_name,
                a.country AS author_country
            FROM books b
            JOIN authors a ON a.author_id = b.author_id
            {where_clause}
            ORDER BY b.published_year DESC, b.title
            LIMIT ?
            """,
            params,
        ).fetchall()
        return _rows_to_dicts(rows)


@mcp.tool
def bookstore_order_summary(limit: int = 20) -> list[dict[str, Any]]:
    """Show bookstore orders with customer names and order totals."""
    if limit < 1 or limit > 50:
        raise ValueError("limit must be between 1 and 50")

    with _connect("bookstore") as conn:
        rows = conn.execute(
            """
            SELECT
                o.order_id,
                o.order_date,
                o.status,
                c.name AS customer_name,
                c.city AS customer_city,
                ROUND(SUM(oi.quantity * oi.unit_price), 2) AS order_total,
                SUM(oi.quantity) AS total_items
            FROM orders o
            JOIN customers c ON c.customer_id = o.customer_id
            JOIN order_items oi ON oi.order_id = o.order_id
            GROUP BY o.order_id, o.order_date, o.status, c.name, c.city
            ORDER BY o.order_date DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return _rows_to_dicts(rows)


@mcp.tool
def logistics_low_stock() -> list[dict[str, Any]]:
    """Show logistics inventory rows where quantity is at or below reorder level."""
    with _connect("logistics") as conn:
        rows = conn.execute(
            """
            SELECT
                w.name AS warehouse_name,
                w.city AS warehouse_city,
                p.sku,
                p.name AS product_name,
                p.category,
                i.quantity,
                i.reorder_level
            FROM inventory i
            JOIN warehouses w ON w.warehouse_id = i.warehouse_id
            JOIN products p ON p.product_id = i.product_id
            WHERE i.quantity <= i.reorder_level
            ORDER BY (i.quantity - i.reorder_level), p.name
            """
        ).fetchall()
        return _rows_to_dicts(rows)


@mcp.tool
def shipment_status(status: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
    """Show logistics shipments, optionally filtered by status."""
    if limit < 1 or limit > 50:
        raise ValueError("limit must be between 1 and 50")

    params: list[Any] = []
    where_clause = ""
    if status:
        where_clause = "WHERE LOWER(s.status) = ?"
        params.append(status.strip().lower())
    params.append(limit)

    with _connect("logistics") as conn:
        rows = conn.execute(
            f"""
            SELECT
                s.shipment_id,
                s.destination_city,
                s.quantity,
                s.shipped_date,
                s.status,
                w.name AS warehouse_name,
                c.name AS carrier_name,
                c.service_level,
                p.sku,
                p.name AS product_name
            FROM shipments s
            JOIN warehouses w ON w.warehouse_id = s.warehouse_id
            JOIN carriers c ON c.carrier_id = s.carrier_id
            JOIN products p ON p.product_id = s.product_id
            {where_clause}
            ORDER BY s.shipped_date DESC
            LIMIT ?
            """,
            params,
        ).fetchall()
        return _rows_to_dicts(rows)


if __name__ == "__main__":
    host = os.getenv("MCP_HOST", "0.0.0.0")
    port = int(os.getenv("MCP_PORT", "8000"))
    mcp.run(transport="http", host=host, port=port)
