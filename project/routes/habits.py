from datetime import date, timedelta

from flask import Blueprint, jsonify, request, session

from project.routes.helpers import login_required
from project.services.db import query
from project.services.streak import calculate_streak_from_dates


habits_bp = Blueprint("habits", __name__)


def _week_days():
    today = date.today()
    start = today - timedelta(days=today.weekday())
    labels = ["Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom"]
    return [
        {
            "label": labels[index],
            "date": (start + timedelta(days=index)).isoformat(),
            "is_today": start + timedelta(days=index) == today,
        }
        for index in range(7)
    ]


def _habit_payload(habit, logs):
    log_dates = [row["date"] for row in logs]
    completed_set = set(log_dates)
    streak = calculate_streak_from_dates(log_dates)
    today = date.today().isoformat()

    return {
        "id": habit["id"],
        "name": habit["name"],
        "created_at": habit["created_at"],
        "completed_today": today in completed_set,
        "current_streak": streak["current_streak"],
        "best_streak": streak["best_streak"],
        "week": [
            {
                **day,
                "completed": day["date"] in completed_set,
            }
            for day in _week_days()
        ],
    }


@habits_bp.route("/api/habits", methods=["GET"])
@login_required
def get_habits():
    user_id = session["user_id"]

    habits = query(
        """
        SELECT *
        FROM habits
        WHERE user_id = ? AND is_active = 1
        ORDER BY created_at DESC
        """,
        (user_id,),
    )

    results = []
    for habit in habits:
        logs = query(
            """
            SELECT date
            FROM habit_logs
            WHERE habit_id = ? AND user_id = ?
            ORDER BY date
            """,
            (habit["id"], user_id),
        )
        results.append(_habit_payload(habit, logs))

    return jsonify(results)


@habits_bp.route("/api/habits", methods=["POST"])
@login_required
def create_habit():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()

    if not name:
        return jsonify({"success": False, "message": "Informe o nome do habito"}), 400

    if len(name) > 80:
        return jsonify({"success": False, "message": "O habito deve ter no maximo 80 caracteres"}), 400

    duplicate = query(
        """
        SELECT id
        FROM habits
        WHERE user_id = ? AND LOWER(name) = LOWER(?) AND is_active = 1
        """,
        (session["user_id"], name),
        one=True,
    )

    if duplicate:
        return jsonify({"success": False, "message": "Esse habito ja existe"}), 409

    habit_id = query(
        "INSERT INTO habits (user_id, name) VALUES (?, ?)",
        (session["user_id"], name),
    )

    habit = query(
        "SELECT * FROM habits WHERE id = ? AND user_id = ?",
        (habit_id, session["user_id"]),
        one=True,
    )

    return jsonify({"success": True, "habit": _habit_payload(habit, [])}), 201


@habits_bp.route("/api/habits/<int:habit_id>", methods=["DELETE"])
@login_required
def delete_habit(habit_id):
    query(
        "DELETE FROM habits WHERE id = ? AND user_id = ?",
        (habit_id, session["user_id"]),
    )
    return jsonify({"success": True, "status": "deleted"})


@habits_bp.route("/api/habits/<int:habit_id>/toggle", methods=["POST"])
@habits_bp.route("/api/habits/toggle/<int:habit_id>", methods=["POST"])
@login_required
def toggle_habit(habit_id):
    user_id = session["user_id"]
    today = date.today().isoformat()

    habit = query(
        "SELECT id FROM habits WHERE id = ? AND user_id = ? AND is_active = 1",
        (habit_id, user_id),
        one=True,
    )
    if not habit:
        return jsonify({"success": False, "message": "Habito nao encontrado"}), 404

    existing = query(
        "SELECT id FROM habit_logs WHERE habit_id = ? AND user_id = ? AND date = ?",
        (habit_id, user_id, today),
        one=True,
    )

    if existing:
        query(
            "DELETE FROM habit_logs WHERE id = ? AND user_id = ?",
            (existing["id"], user_id),
        )
        completed = False
    else:
        query(
            "INSERT INTO habit_logs (habit_id, user_id, date) VALUES (?, ?, ?)",
            (habit_id, user_id, today),
        )
        completed = True

    return jsonify({"success": True, "completed_today": completed})
