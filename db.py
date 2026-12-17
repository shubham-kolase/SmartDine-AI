
import sqlite3
import os
import uuid

from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from contextlib import contextmanager


DB = os.getenv("SMARTDINE_DB", "smartdine.db")


# ==================================================
# DATABASE CONNECTION
# ==================================================

@contextmanager
def connect():

    c = sqlite3.connect(DB, timeout=15)

    try:

        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")

        yield c

        # Commit successful transactions
        c.commit()

    except Exception:

        # Roll back failed transactions
        c.rollback()
        raise

    finally:

        # Always release the database connection
        c.close()


# ==================================================
# DATABASE INITIALIZATION
# ==================================================

def init():

    with connect() as c:

        c.executescript("""
            CREATE TABLE IF NOT EXISTS menu(
                id INTEGER PRIMARY KEY,
                name TEXT UNIQUE,
                category TEXT,
                price INTEGER CHECK(price > 0),
                stock INTEGER CHECK(stock >= 0),
                active INTEGER DEFAULT 1
            );

            CREATE TABLE IF NOT EXISTS bills(
                id TEXT PRIMARY KEY,
                created TEXT,
                customer TEXT,
                table_no TEXT,
                mode TEXT,
                payment TEXT,
                subtotal INTEGER,
                discount INTEGER,
                tax INTEGER,
                total INTEGER
            );

            CREATE TABLE IF NOT EXISTS lines(
                bill_id TEXT REFERENCES bills(id),
                item_id INTEGER REFERENCES menu(id),
                name TEXT,
                qty INTEGER,
                price INTEGER
            );

            CREATE TABLE IF NOT EXISTS settings(
                key TEXT PRIMARY KEY,
                value TEXT
            );
        """)

        # Seed default menu only once
        if not c.execute(
            "SELECT 1 FROM settings WHERE key='seeded'"
        ).fetchone():

            default_menu = [
                ("Paneer Tikka", "Starters", 220, 30),
                ("Veg Biryani", "Main", 180, 40),
                ("Butter Chicken", "Main", 320, 30),
                ("Dal Tadka", "Main", 160, 35),
                ("Butter Naan", "Bread", 45, 80),
                ("Masala Dosa", "Main", 120, 40),
                ("Cold Coffee", "Drinks", 110, 50),
                ("Gulab Jamun", "Dessert", 80, 40),
                ("Lime Soda", "Drinks", 70, 50),
                ("French Fries", "Starters", 130, 30)
            ]

            c.executemany(
                """
                INSERT INTO menu(
                    name, category, price, stock
                )
                VALUES (?, ?, ?, ?)
                """,
                [
                    (n, k, p * 100, s)
                    for n, k, p, s in default_menu
                ]
            )

            c.execute(
                "INSERT INTO settings VALUES('seeded', '1')"
            )


# ==================================================
# DATABASE READ OPERATIONS
# ==================================================

def query(sql, args=()):

    with connect() as c:

        return [
            dict(r)
            for r in c.execute(sql, args)
        ]


# ==================================================
# DATABASE WRITE OPERATIONS
# ==================================================

def execute(sql, args=()):

    with connect() as c:

        c.execute(sql, args)


# ==================================================
# ACCURATE MONETARY ROUNDING
# ==================================================

def roundint(n):

    return int(
        Decimal(str(n)).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP
        )
    )


# ==================================================
# BILL CALCULATIONS
# ==================================================

def totals(sub, discount, tax):

    if not 0 <= discount <= 100 or not 0 <= tax <= 100:

        raise ValueError("Invalid rate")

    d = roundint(
        Decimal(sub) * Decimal(str(discount)) / 100
    )

    t = roundint(
        Decimal(sub - d) * Decimal(str(tax)) / 100
    )

    return sub, d, t, sub - d + t


# ==================================================
# BILL CHECKOUT AND INVENTORY UPDATE
# ==================================================

def checkout(
    cart,
    customer,
    table,
    mode,
    payment,
    discount,
    tax
):

    if not cart:

        raise ValueError("Cart is empty")

    with connect() as c:

        # Prevent concurrent inventory write conflicts
        c.execute("BEGIN IMMEDIATE")

        lines = []

        # Validate all cart items
        for i, q in cart.items():

            r = c.execute(
                """
                SELECT *
                FROM menu
                WHERE id=? AND active=1
                """,
                (i,)
            ).fetchone()

            if (
                not r
                or not isinstance(q, int)
                or q <= 0
                or q > r["stock"]
            ):

                raise ValueError(
                    "Item unavailable or insufficient stock"
                )

            lines.append(
                (
                    i,
                    r["name"],
                    q,
                    r["price"]
                )
            )

        # Calculate bill amounts
        amounts = totals(
            sum(q * p for _, _, q, p in lines),
            discount,
            tax
        )

        # Generate unique invoice ID
        bid = uuid.uuid4().hex[:12].upper()

        # Save bill
        c.execute(
            """
            INSERT INTO bills
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                bid,
                datetime.now().isoformat(
                    timespec="seconds"
                ),
                customer,
                table,
                mode,
                payment,
                *amounts
            )
        )

        # Save invoice items and update inventory
        for i, n, q, p in lines:

            c.execute(
                """
                INSERT INTO lines
                VALUES (?, ?, ?, ?, ?)
                """,
                (bid, i, n, q, p)
            )

            c.execute(
                """
                UPDATE menu
                SET stock = stock - ?
                WHERE id = ?
                """,
                (q, i)
            )

    return bid
