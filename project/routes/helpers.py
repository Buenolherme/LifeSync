from functools import wraps

from flask import jsonify, redirect, request, session


def login_required(view):
    @wraps(view)
    def decorated_function(*args, **kwargs):
        if session.get("user_id") is None:
            if request.path.startswith("/api/"):
                return jsonify({"error": "Unauthorized"}), 401
            return redirect("/login")
        return view(*args, **kwargs)

    return decorated_function
