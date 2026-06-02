import os
import sqlite3


BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
DB_PATH = os.getenv("LIFESYNC_DB_PATH", os.path.join(BASE_DIR, "database.db"))


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def query(sql, params=(), one=False):
    with get_connection() as conn:
        cur = conn.execute(sql, params)

        if cur.description:
            rows = cur.fetchall()
            if one:
                return rows[0] if rows else None
            return rows

        conn.commit()
        return cur.lastrowid
