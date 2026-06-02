from flask import Blueprint, jsonify, session
from project.services.streak import update_streak
from project.routes.helpers import login_required

streak_bp = Blueprint("streak", __name__)

@streak_bp.route("/api/streak")
@login_required
def get_streak():
    data = update_streak(session["user_id"])
    return jsonify(data)
