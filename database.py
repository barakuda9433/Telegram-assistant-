
import sqlite3

DB_NAME = "burmalboss.db"


def connect():
    return sqlite3.connect(DB_NAME)


def init_db():
    with connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL,
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        db.commit()


def add_transaction(user_id, category, amount, description=""):
    with connect() as db:
        db.execute(
            """
            INSERT INTO transactions
            (user_id, category, amount, description)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, category, amount, description)
        )
        db.commit()


def get_transactions(user_id):
    with connect() as db:
        cursor = db.execute(
            """
            SELECT category, amount, description, created_at
            FROM transactions
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (user_id,)
        )
        return cursor.fetchall()

