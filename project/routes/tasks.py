from datetime import date

from flask import Blueprint, jsonify, request, session

from project.routes.helpers import login_required
from project.services.db import query


tasks_bp = Blueprint("tasks", __name__)
PRIORITIES = {"baixa", "media", "alta"}
STATUSES = {"pending", "completed"}


def _task_to_dict(row):
    item = dict(row)
    item["done"] = bool(item.get("done"))
    item["is_overdue"] = (
        bool(item.get("due_date"))
        and item["status"] != "completed"
        and item["due_date"] < date.today().isoformat()
    )
    return item


def _validate_task_payload(data, partial=False):
    errors = []
    title = (data.get("title") or "").strip()
    priority = data.get("priority") or "media"
    due_date = (data.get("due_date") or "").strip() or None
    status = data.get("status")

    if "done" in data and status is None:
        status = "completed" if data.get("done") else "pending"

    if not partial or "title" in data:
        if not title:
            errors.append("Informe o titulo da tarefa")
        elif len(title) > 120:
            errors.append("O titulo deve ter no maximo 120 caracteres")

    if priority not in PRIORITIES:
        errors.append("Prioridade invalida")

    if status is not None and status not in STATUSES:
        errors.append("Status invalido")

    if due_date:
        try:
            date.fromisoformat(due_date)
        except ValueError:
            errors.append("Data limite invalida")

    return {
        "errors": errors,
        "title": title,
        "priority": priority,
        "due_date": due_date,
        "status": status,
    }


@tasks_bp.route("/api/tasks", methods=["GET"])
@login_required
def get_tasks():
    user_id = session["user_id"]
    current_filter = request.args.get("filter", "all")

    sql = "SELECT * FROM tasks WHERE user_id = ?"
    params = [user_id]

    if current_filter == "pending":
        sql += " AND status = 'pending'"
    elif current_filter == "completed":
        sql += " AND status = 'completed'"

    sql += """
        ORDER BY
            CASE priority WHEN 'alta' THEN 1 WHEN 'media' THEN 2 ELSE 3 END,
            CASE WHEN due_date IS NULL THEN 1 ELSE 0 END,
            due_date ASC,
            created_at DESC
    """

    tasks = query(sql, tuple(params))
    return jsonify([_task_to_dict(task) for task in tasks])


@tasks_bp.route("/api/tasks/<int:task_id>", methods=["GET"])
@login_required
def get_task(task_id):
    task = query(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"]),
        one=True,
    )
    if not task:
        return jsonify({"error": "Tarefa nao encontrada"}), 404
    return jsonify(_task_to_dict(task))


@tasks_bp.route("/api/tasks", methods=["POST"])
@login_required
def create_task():
    data = request.get_json(silent=True) or {}
    payload = _validate_task_payload(data)

    if payload["errors"]:
        return jsonify({"success": False, "message": payload["errors"][0]}), 400

    task_id = query(
        """
        INSERT INTO tasks (user_id, title, priority, due_date, status, done)
        VALUES (?, ?, ?, ?, 'pending', 0)
        """,
        (session["user_id"], payload["title"], payload["priority"], payload["due_date"]),
    )

    task = query(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"]),
        one=True,
    )
    return jsonify({"success": True, "task": _task_to_dict(task)}), 201


@tasks_bp.route("/api/tasks/<int:task_id>", methods=["PATCH", "PUT"])
@login_required
def update_task(task_id):
    existing = query(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"]),
        one=True,
    )
    if not existing:
        return jsonify({"success": False, "message": "Tarefa nao encontrada"}), 404

    data = request.get_json(silent=True) or {}
    payload = _validate_task_payload(data, partial=True)

    if payload["errors"]:
        return jsonify({"success": False, "message": payload["errors"][0]}), 400

    title = payload["title"] if "title" in data else existing["title"]
    priority = payload["priority"] if "priority" in data else existing["priority"]
    due_date = payload["due_date"] if "due_date" in data else existing["due_date"]
    status = payload["status"] if payload["status"] is not None else existing["status"]
    done = 1 if status == "completed" else 0

    query(
        """
        UPDATE tasks
        SET title = ?, priority = ?, due_date = ?, status = ?, done = ?,
            completed_at = CASE WHEN ? = 'completed' THEN COALESCE(completed_at, CURRENT_TIMESTAMP) ELSE NULL END,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND user_id = ?
        """,
        (title, priority, due_date, status, done, status, task_id, session["user_id"]),
    )

    task = query(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"]),
        one=True,
    )
    return jsonify({"success": True, "task": _task_to_dict(task)})


@tasks_bp.route("/api/tasks/<int:task_id>/toggle", methods=["POST"])
@login_required
def toggle_task(task_id):
    task = query(
        "SELECT * FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"]),
        one=True,
    )
    if not task:
        return jsonify({"success": False, "message": "Tarefa nao encontrada"}), 404

    new_status = "pending" if task["status"] == "completed" else "completed"

    query(
        """
        UPDATE tasks
        SET status = ?, done = ?,
            completed_at = CASE WHEN ? = 'completed' THEN CURRENT_TIMESTAMP ELSE NULL END,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ? AND user_id = ?
        """,
        (new_status, 1 if new_status == "completed" else 0, new_status, task_id, session["user_id"]),
    )

    return jsonify({"success": True, "status": new_status})


@tasks_bp.route("/api/tasks/<int:task_id>", methods=["DELETE"])
@login_required
def delete_task(task_id):
    query(
        "DELETE FROM tasks WHERE id = ? AND user_id = ?",
        (task_id, session["user_id"]),
    )
    return jsonify({"success": True, "status": "deleted"})
