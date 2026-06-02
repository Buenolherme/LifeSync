import sqlite3

from flask import Blueprint, jsonify, redirect, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from project.services.db import query


auth_bp = Blueprint("auth", __name__)


def _clean(value):
    return (value or "").strip()


def _valid_email(email):
    return not email or ("@" in email and "." in email.split("@")[-1])


@auth_bp.route("/login")
def login_page():
    if session.get("user_id"):
        return redirect("/dashboard")
    return render_template("login.html")


@auth_bp.route("/register")
def register():
    if session.get("user_id"):
        return redirect("/dashboard")
    return render_template("register.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@auth_bp.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    username = _clean(data.get("username"))
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"success": False, "message": "Preencha todos os campos"}), 400

    user = query(
        "SELECT * FROM users WHERE username = ?",
        (username,),
        one=True,
    )

    if not user or not check_password_hash(user["hash"], password):
        return jsonify({"success": False, "message": "Usuario ou senha invalidos"}), 401

    session.clear()
    session["user_id"] = user["id"]

    return jsonify({"success": True, "redirect": "/dashboard"})


@auth_bp.route("/api/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    username = _clean(data.get("username"))
    email = _clean(data.get("email")).lower() or None
    password = data.get("password") or ""

    if not username or not password:
        return jsonify({"success": False, "message": "Preencha todos os campos"}), 400

    if len(username) < 3 or len(username) > 30:
        return jsonify({"success": False, "message": "Use um username com 3 a 30 caracteres"}), 400

    if len(password) < 6:
        return jsonify({"success": False, "message": "Use uma senha com pelo menos 6 caracteres"}), 400

    if not _valid_email(email):
        return jsonify({"success": False, "message": "Informe um email valido"}), 400

    try:
        query(
            "INSERT INTO users (username, email, hash) VALUES (?, ?, ?)",
            (username, email, generate_password_hash(password)),
        )
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Username ou email ja cadastrado"}), 409

    return jsonify({"success": True, "redirect": "/login"})
