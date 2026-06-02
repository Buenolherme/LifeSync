import os
import sqlite3

from project.services.db import DB_PATH


BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
SCHEMA_PATH = os.path.join(BASE_DIR, "database", "schema.sql")


def _column_exists(conn, table, column):
    columns = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return any(row[1] == column for row in columns)


def _table_exists(conn, table):
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table,),
    ).fetchone()
    return row is not None


def _add_column(conn, table, column, definition):
    if not _column_exists(conn, table, column):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db():
    db_dir = os.path.dirname(DB_PATH)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    should_create = not os.path.exists(DB_PATH)

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON")

        if should_create or not _table_exists(conn, "users"):
            with open(SCHEMA_PATH, encoding="utf-8") as schema_file:
                conn.executescript(schema_file.read())
            return

        # Assisted by AI: small migrations keep old local databases usable after schema upgrades.
        _add_column(conn, "users", "email", "TEXT")
        _add_column(conn, "users", "updated_at", "TIMESTAMP")

        _add_column(conn, "tasks", "priority", "TEXT NOT NULL DEFAULT 'media'")
        _add_column(conn, "tasks", "due_date", "DATE")
        _add_column(conn, "tasks", "status", "TEXT NOT NULL DEFAULT 'pending'")
        _add_column(conn, "tasks", "updated_at", "TIMESTAMP")
        _add_column(conn, "tasks", "completed_at", "TIMESTAMP")
        conn.execute(
            """
            UPDATE tasks
            SET status = CASE WHEN done = 1 THEN 'completed' ELSE 'pending' END
            WHERE status IS NULL OR status = ''
            """
        )

        _add_column(conn, "habits", "is_active", "INTEGER NOT NULL DEFAULT 1")
        _add_column(conn, "habits", "updated_at", "TIMESTAMP")

        _add_column(conn, "habit_logs", "user_id", "INTEGER")
        _add_column(conn, "habit_logs", "created_at", "TIMESTAMP")
        conn.execute(
            """
            UPDATE habit_logs
            SET user_id = (
                SELECT habits.user_id
                FROM habits
                WHERE habits.id = habit_logs.habit_id
            )
            WHERE user_id IS NULL
            """
        )

        _add_column(conn, "streaks", "updated_at", "TIMESTAMP")

        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_user ON tasks(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(user_id, status)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_habits_user ON habits(user_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_habit ON habit_logs(habit_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_logs_user_date ON habit_logs(user_id, date)")
