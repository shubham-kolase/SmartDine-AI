
import unittest
import tempfile
import os

import db


class TestBilling(unittest.TestCase):

    def setUp(self):

        # Preserve original database path
        self.original_db = db.DB

        # Create isolated test database
        self.tmp = tempfile.TemporaryDirectory()

        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(
            setattr, db, "DB", self.original_db
        )

        db.DB = os.path.join(
            self.tmp.name,
            "test.db"
        )

        db.init()


    # Test discount and tax calculations
    def test_totals(self):

        self.assertEqual(
            db.totals(10000, 10, 5),
            (10000, 1000, 450, 9450)
        )


    # Test successful checkout
    def test_checkout(self):

        r = db.query(
            "SELECT * FROM menu"
        )[0]

        bid = db.checkout(
            {r["id"]: 2},
            "Demo",
            "1",
            "Dine-in",
            "Cash",
            0,
            5
        )

        updated_stock = db.query(
            "SELECT stock FROM menu WHERE id=?",
            (r["id"],)
        )[0]["stock"]

        self.assertEqual(
            updated_stock,
            r["stock"] - 2
        )

        self.assertEqual(
            len(
                db.query(
                    "SELECT * FROM bills WHERE id=?",
                    (bid,)
                )
            ),
            1
        )


    # Test insufficient stock rejection
    def test_rollback(self):

        r = db.query(
            "SELECT * FROM menu"
        )[0]

        with self.assertRaises(ValueError):

            db.checkout(
                {r["id"]: r["stock"] + 1},
                "Demo",
                "1",
                "Dine-in",
                "Cash",
                0,
                5
            )

        self.assertEqual(
            db.query("SELECT * FROM bills"),
            []
        )

        self.assertEqual(
            db.query(
                "SELECT stock FROM menu WHERE id=?",
                (r["id"],)
            )[0]["stock"],
            r["stock"]
        )


    # Test empty cart rejection
    def test_empty(self):

        with self.assertRaises(ValueError):

            db.checkout(
                {},
                "Demo",
                "1",
                "Dine-in",
                "Cash",
                0,
                5
            )


    # Test rollback after a database write
    def test_transaction_rollback(self):

        with self.assertRaises(RuntimeError):

            with db.connect() as c:

                c.execute(
                    """
                    INSERT INTO settings(key, value)
                    VALUES (?, ?)
                    """,
                    ("rollback_test", "1")
                )

                raise RuntimeError("Simulated failure")

        self.assertEqual(
            db.query(
                "SELECT * FROM settings WHERE key=?",
                ("rollback_test",)
            ),
            []
        )


    # Test explicit database connection closure
    def test_connection_closed(self):

        import sqlite3

        with db.connect() as c:

            c.execute("SELECT 1")

        with self.assertRaises(sqlite3.ProgrammingError):

            c.execute("SELECT 1")


if __name__ == "__main__":

    unittest.main()
