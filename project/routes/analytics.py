from datetime import date, timedelta

from flask import Blueprint, jsonify, render_template, session

from project.routes.helpers import login_required
from project.services.db import query
from project.services.streak import update_streak


analytics_bp = Blueprint("analytics", __name__)


def _week_range():
    today = date.today()
    start = today - timedelta(days=today.weekday())
    end = start + timedelta(days=6)
    labels = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"]
    days = [(start + timedelta(days=index), labels[index]) for index in range(7)]
    return start, end, days


def build_stats(user_id):
    start, end, days = _week_range()

    tasks = query("SELECT * FROM tasks WHERE user_id = ?", (user_id,))
    total_tasks = len(tasks)
    completed_tasks = len([task for task in tasks if task["status"] == "completed" or task["done"] == 1])
    pending_tasks = total_tasks - completed_tasks
    completion_percent = round((completed_tasks / total_tasks) * 100) if total_tasks else 0

    active_habits = query(
        "SELECT COUNT(*) AS total FROM habits WHERE user_id = ? AND is_active = 1",
        (user_id,),
        one=True,
    )["total"]

    habits_week_rows = query(
        """
        SELECT date, COUNT(*) AS total
        FROM habit_logs
        WHERE user_id = ? AND date BETWEEN ? AND ?
        GROUP BY date
        """,
        (user_id, start.isoformat(), end.isoformat()),
    )
    habits_by_day = {row["date"]: row["total"] for row in habits_week_rows}

    tasks_week_rows = query(
        """
        SELECT DATE(COALESCE(completed_at, updated_at, created_at)) AS date, COUNT(*) AS total
        FROM tasks
        WHERE user_id = ?
          AND status = 'completed'
          AND DATE(COALESCE(completed_at, updated_at, created_at)) BETWEEN ? AND ?
        GROUP BY DATE(COALESCE(completed_at, updated_at, created_at))
        """,
        (user_id, start.isoformat(), end.isoformat()),
    )
    tasks_by_day = {row["date"]: row["total"] for row in tasks_week_rows}

    streak = update_streak(user_id)

    return {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "active_habits": active_habits,
        "completion_percent": completion_percent,
        "habits_completed_week": sum(habits_by_day.values()),
        "tasks_completed_week": sum(tasks_by_day.values()),
        "current_streak": streak["current_streak"],
        "best_streak": streak["best_streak"],
        "weekly": {
            "labels": [label for _, label in days],
            "dates": [day.isoformat() for day, _ in days],
            "tasks": [tasks_by_day.get(day.isoformat(), 0) for day, _ in days],
            "habits": [habits_by_day.get(day.isoformat(), 0) for day, _ in days],
        },
    }


@analytics_bp.route("/analytics")
@login_required
def analytics_page():
    return render_template("analytics.html")


@analytics_bp.route("/api/stats")
@login_required
def stats():
    # Assisted by AI: this endpoint centralizes dashboard and analytics metrics.
    data = build_stats(session["user_id"])
    return jsonify(data)
