import sqlite3

from flask import Blueprint, jsonify, render_template, request, session

from project.routes.analytics import build_stats
from project.routes.helpers import login_required
from project.services.db import query


profile_bp = Blueprint("profile", __name__)


def _clean(value):
    return (value or "").strip()


def _valid_email(email):
    return not email or ("@" in email and "." in email.split("@")[-1])


@profile_bp.route("/profile")
@login_required
def profile_page():
    return render_template("profile.html")


@profile_bp.route("/api/profile", methods=["GET"])
@login_required
def get_profile():
    user = query(
        "SELECT id, username, email, created_at FROM users WHERE id = ?",
        (session["user_id"],),
        one=True,
    )
    if not user:
        session.clear()
        return jsonify({"error": "Usuario nao encontrado"}), 404

    return jsonify({"user": dict(user), "stats": build_stats(session["user_id"])})


@profile_bp.route("/api/profile", methods=["PATCH"])
@login_required
def update_profile():
    data = request.get_json(silent=True) or {}
    username = _clean(data.get("username"))
    email = _clean(data.get("email")).lower() or None

    if len(username) < 3 or len(username) > 30:
        return jsonify({"success": False, "message": "Use um username com 3 a 30 caracteres"}), 400

    if not _valid_email(email):
        return jsonify({"success": False, "message": "Informe um email valido"}), 400

    try:
        query(
            """
            UPDATE users
            SET username = ?, email = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (username, email, session["user_id"]),
        )
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Username ou email ja cadastrado"}), 409

    return jsonify({"success": True})
