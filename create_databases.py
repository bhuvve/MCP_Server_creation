from __future__ import annotations

import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


def execute_script(db_path: Path, script: str) -> None:
    if db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        conn.execute("PRAGMA foreign_keys = ON")
        conn.executescript(script)


def create_bookstore_db() -> None:
    script = """
    CREATE TABLE authors (
        author_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        country TEXT NOT NULL,
        birth_year INTEGER
    );

    CREATE TABLE books (
        book_id INTEGER PRIMARY KEY,
        author_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        genre TEXT NOT NULL,
        price REAL NOT NULL,
        published_year INTEGER NOT NULL,
        FOREIGN KEY (author_id) REFERENCES authors(author_id)
    );

    CREATE TABLE customers (
        customer_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        city TEXT NOT NULL
    );

    CREATE TABLE orders (
        order_id INTEGER PRIMARY KEY,
        customer_id INTEGER NOT NULL,
        order_date TEXT NOT NULL,
        status TEXT NOT NULL,
        FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
    );

    CREATE TABLE order_items (
        item_id INTEGER PRIMARY KEY,
        order_id INTEGER NOT NULL,
        book_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        unit_price REAL NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(order_id),
        FOREIGN KEY (book_id) REFERENCES books(book_id)
    );

    INSERT INTO authors (author_id, name, country, birth_year) VALUES
        (1, 'Ananya Rao', 'India', 1978),
        (2, 'Marcus Chen', 'Singapore', 1985),
        (3, 'Elena Petrova', 'Bulgaria', 1969),
        (4, 'Sam Carter', 'USA', 1990),
        (5, 'Nadia Hassan', 'Egypt', 1982);

    INSERT INTO books (book_id, author_id, title, genre, price, published_year) VALUES
        (1, 1, 'Monsoon Algorithms', 'Technology', 28.50, 2021),
        (2, 1, 'Data by the River', 'Business', 24.00, 2023),
        (3, 2, 'Cloud Kitchen Stories', 'Fiction', 18.75, 2020),
        (4, 3, 'The Quiet Compiler', 'Mystery', 21.20, 2019),
        (5, 4, 'Startup Signals', 'Business', 31.99, 2024),
        (6, 5, 'Gardens of Cairo', 'Travel', 16.40, 2022);

    INSERT INTO customers (customer_id, name, email, city) VALUES
        (1, 'Priya Shah', 'priya@example.com', 'Mumbai'),
        (2, 'Rahul Mehta', 'rahul@example.com', 'Delhi'),
        (3, 'Aisha Khan', 'aisha@example.com', 'Bengaluru'),
        (4, 'Vikram Nair', 'vikram@example.com', 'Kochi'),
        (5, 'Neha Joshi', 'neha@example.com', 'Pune');

    INSERT INTO orders (order_id, customer_id, order_date, status) VALUES
        (1, 1, '2026-06-01', 'paid'),
        (2, 2, '2026-06-03', 'shipped'),
        (3, 3, '2026-06-05', 'paid'),
        (4, 1, '2026-06-10', 'delivered'),
        (5, 5, '2026-06-14', 'cancelled');

    INSERT INTO order_items (item_id, order_id, book_id, quantity, unit_price) VALUES
        (1, 1, 1, 1, 28.50),
        (2, 1, 3, 2, 18.75),
        (3, 2, 5, 1, 31.99),
        (4, 3, 2, 1, 24.00),
        (5, 3, 4, 1, 21.20),
        (6, 4, 6, 3, 16.40),
        (7, 5, 1, 1, 28.50);
    """
    execute_script(DATA_DIR / "bookstore.db", script)


def create_logistics_db() -> None:
    script = """
    CREATE TABLE warehouses (
        warehouse_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        city TEXT NOT NULL,
        capacity_units INTEGER NOT NULL
    );

    CREATE TABLE products (
        product_id INTEGER PRIMARY KEY,
        sku TEXT NOT NULL UNIQUE,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        unit_weight_kg REAL NOT NULL
    );

    CREATE TABLE inventory (
        inventory_id INTEGER PRIMARY KEY,
        warehouse_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        reorder_level INTEGER NOT NULL,
        FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    );

    CREATE TABLE carriers (
        carrier_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        service_level TEXT NOT NULL,
        contact_phone TEXT NOT NULL
    );

    CREATE TABLE shipments (
        shipment_id INTEGER PRIMARY KEY,
        warehouse_id INTEGER NOT NULL,
        carrier_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        destination_city TEXT NOT NULL,
        quantity INTEGER NOT NULL,
        shipped_date TEXT NOT NULL,
        status TEXT NOT NULL,
        FOREIGN KEY (warehouse_id) REFERENCES warehouses(warehouse_id),
        FOREIGN KEY (carrier_id) REFERENCES carriers(carrier_id),
        FOREIGN KEY (product_id) REFERENCES products(product_id)
    );

    INSERT INTO warehouses (warehouse_id, name, city, capacity_units) VALUES
        (1, 'North Hub', 'Delhi', 50000),
        (2, 'West Hub', 'Mumbai', 65000),
        (3, 'South Hub', 'Chennai', 45000),
        (4, 'Central Hub', 'Nagpur', 55000),
        (5, 'East Hub', 'Kolkata', 38000);

    INSERT INTO products (product_id, sku, name, category, unit_weight_kg) VALUES
        (1, 'EL-1001', 'Bluetooth Speaker', 'Electronics', 0.80),
        (2, 'HM-2040', 'Ceramic Dinner Set', 'Home', 6.50),
        (3, 'FD-3105', 'Arabica Coffee Beans', 'Food', 1.00),
        (4, 'SP-4402', 'Yoga Mat', 'Sports', 1.25),
        (5, 'OF-5520', 'Ergonomic Chair', 'Office', 14.00),
        (6, 'TY-6012', 'STEM Building Kit', 'Toys', 1.70);

    INSERT INTO inventory (inventory_id, warehouse_id, product_id, quantity, reorder_level) VALUES
        (1, 1, 1, 420, 100),
        (2, 1, 4, 150, 80),
        (3, 2, 2, 90, 60),
        (4, 2, 5, 35, 25),
        (5, 3, 3, 500, 120),
        (6, 4, 6, 70, 50),
        (7, 5, 1, 60, 90);

    INSERT INTO carriers (carrier_id, name, service_level, contact_phone) VALUES
        (1, 'SwiftShip', 'express', '+91-90000-10001'),
        (2, 'Bharat Freight', 'standard', '+91-90000-10002'),
        (3, 'MetroMove', 'same_day', '+91-90000-10003'),
        (4, 'ColdLine Logistics', 'cold_chain', '+91-90000-10004');

    INSERT INTO shipments (shipment_id, warehouse_id, carrier_id, product_id, destination_city, quantity, shipped_date, status) VALUES
        (1, 1, 1, 1, 'Jaipur', 40, '2026-06-02', 'in_transit'),
        (2, 2, 2, 2, 'Ahmedabad', 12, '2026-06-04', 'delivered'),
        (3, 3, 4, 3, 'Hyderabad', 80, '2026-06-06', 'in_transit'),
        (4, 4, 3, 6, 'Bhopal', 25, '2026-06-09', 'delivered'),
        (5, 2, 1, 5, 'Pune', 6, '2026-06-11', 'processing'),
        (6, 5, 2, 1, 'Ranchi', 20, '2026-06-15', 'delayed');
    """
    execute_script(DATA_DIR / "logistics.db", script)


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    create_bookstore_db()
    create_logistics_db()
    print(f"Created {DATA_DIR / 'bookstore.db'}")
    print(f"Created {DATA_DIR / 'logistics.db'}")


if __name__ == "__main__":
    main()
