"""Create the nl_to_sql database, seed it, and create the read-only role.

Run with `python -m db.setup`. The data is generated from a fixed seed, so every
machine gets identical rows and the evaluation answers stay valid.
Pass --reset to drop and rebuild an existing database.
"""
import os
import random
import sys
from datetime import date, timedelta
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

COUNTRIES = {
    "United States": "North America", "Canada": "North America",
    "Germany": "Europe", "France": "Europe", "United Kingdom": "Europe",
    "India": "Asia Pacific", "Japan": "Asia Pacific", "Australia": "Asia Pacific",
}
PRODUCTS = [  # name, category, list price, unit cost
    ("AeroBook 13", "Laptops", 999, 720), ("AeroBook 15", "Laptops", 1399, 990),
    ("WorkPro 14", "Laptops", 1199, 870), ("StudentLite 11", "Laptops", 449, 350),
    ("Nova X", "Phones", 899, 560), ("Nova Mini", "Phones", 599, 390),
    ("Pixelon 5", "Phones", 699, 450), ("BasicTalk", "Phones", 149, 95),
    ("QuietBuds", "Audio", 129, 48), ("StudioCans", "Audio", 249, 110),
    ("RoomSound", "Audio", 179, 82), ("PartyBox", "Audio", 299, 160),
    ("USB-C Hub", "Accessories", 49, 17), ("Laptop Sleeve", "Accessories", 29, 9),
    ("Wireless Mouse", "Accessories", 39, 14), ("Mechanical Keyboard", "Accessories", 109, 52),
    ("Fast Charger", "Accessories", 35, 11), ("Standing Desk", "Furniture", 549, 330),
    ("Ergo Chair", "Furniture", 399, 235), ("Monitor Arm", "Furniture", 119, 58),
]
FIRST = "Ava Liam Noah Mia Zoe Arjun Priya Kenji Yuki Emma Lucas Hugo Lena Omar Sofia Ethan Isla Ravi Chloe Felix".split()
LAST = "Smith Patel Tanaka Müller Dubois Brown Singh Wilson Garcia Kim Novak Rossi Clark Evans Meyer".split()
REASONS = ["Defective", "Wrong item", "Not as described", "Changed mind"]


def generate(rng: random.Random):
    countries = list(COUNTRIES)
    customers = []
    for i in range(1, 301):
        country = rng.choices(countries, weights=[30, 10, 12, 8, 12, 12, 8, 8])[0]
        segment = rng.choices(["Consumer", "Small Business", "Enterprise"], weights=[65, 25, 10])[0]
        signup = date(2023, 1, 1) + timedelta(days=rng.randrange(900))
        # The numeric suffix keeps names unique.
        customers.append((i, f"{rng.choice(FIRST)} {rng.choice(LAST)} {i}", segment, country, COUNTRIES[country], signup))
    products = [(i, *p) for i, p in enumerate(PRODUCTS, 1)]

    orders, items, returns = [], [], []
    for order_id in range(1, 4001):
        # Customers 281-300 never order, so "no orders" questions have an answer.
        cust = customers[rng.randrange(280)]
        earliest = max(cust[5], date(2024, 1, 1))
        day = earliest + timedelta(days=rng.randrange((date(2025, 12, 31) - earliest).days + 1))
        channel = rng.choices(["Web", "Mobile", "Store"], weights=[50, 30, 20])[0]
        status = rng.choices(["completed", "shipped", "cancelled"], weights=[82, 10, 8])[0]
        orders.append((order_id, cust[0], day, channel, status))
        max_qty = {"Consumer": 2, "Small Business": 6, "Enterprise": 15}[cust[2]]
        for p in rng.sample(products, rng.choices([1, 2, 3, 4], weights=[45, 30, 15, 10])[0]):
            discount = rng.choices(["0", "0.05", "0.10", "0.20"], weights=[60, 15, 15, 10])[0]
            item_id = len(items) + 1
            items.append((item_id, order_id, p[0], rng.randint(1, max_qty), p[3], discount))
            if status == "completed" and rng.random() < 0.07:
                returns.append((len(returns) + 1, item_id, day + timedelta(days=rng.randint(3, 30)), rng.choice(REASONS)))
    return {"customers": customers, "products": products, "orders": orders, "order_items": items, "returns": returns}


def main(reset: bool = False) -> None:
    load_dotenv()
    admin_url = os.environ["ADMIN_DATABASE_URL"]
    app = conninfo_to_dict(os.environ["DATABASE_URL"])
    db, role = sql.Identifier(app["dbname"]), sql.Identifier(app["user"])

    with psycopg.connect(admin_url, autocommit=True) as conn:
        exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", [app["dbname"]]).fetchone()
        if exists and not reset:
            sys.exit(f"Database {app['dbname']!r} already exists. Use --reset to drop and rebuild it.")
        if exists:
            conn.execute(sql.SQL("DROP DATABASE {}").format(db))
        conn.execute(sql.SQL("CREATE DATABASE {}").format(db))
        verb = "ALTER" if conn.execute("SELECT 1 FROM pg_roles WHERE rolname = %s", [app["user"]]).fetchone() else "CREATE"
        conn.execute(sql.SQL(verb + " ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD {}").format(
            role, sql.Literal(app["password"])))
        conn.execute(sql.SQL("ALTER ROLE {} SET default_transaction_read_only = on").format(role))
        conn.execute(sql.SQL("ALTER ROLE {} SET statement_timeout = '5s'").format(role))
        # PUBLIC may create temp tables by default; the reader should not.
        conn.execute(sql.SQL("REVOKE ALL ON DATABASE {} FROM PUBLIC").format(db))
        conn.execute(sql.SQL("GRANT CONNECT ON DATABASE {} TO {}").format(db, role))

    with psycopg.connect(make_conninfo(admin_url, dbname=app["dbname"])) as conn:
        conn.execute(Path(__file__).with_name("schema.sql").read_text(encoding="utf-8"))
        for table, rows in generate(random.Random(42)).items():
            with conn.cursor().copy(sql.SQL("COPY {} FROM STDIN").format(sql.Identifier(table))) as copy:
                for row in rows:
                    copy.write_row(row)
            print(f"{table}: {len(rows)} rows")
        conn.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        conn.execute(sql.SQL("GRANT USAGE ON SCHEMA public TO {}").format(role))
        conn.execute(sql.SQL("GRANT SELECT ON ALL TABLES IN SCHEMA public TO {}").format(role))
        conn.execute("ANALYZE")


if __name__ == "__main__":
    main(reset="--reset" in sys.argv[1:])
