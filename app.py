import os

from dotenv import load_dotenv
from flask import Flask, redirect, render_template, session
from flask_session import Session


load_dotenv()


def create_app():
    base_dir = os.path.dirname(os.path.abspath(__file__))

    app = Flask(
        __name__,
        template_folder=os.path.join(base_dir, "project/templates"),
        static_folder=os.path.join(base_dir, "project/static"),
    )

    # Assisted by AI: configuration was hardened to avoid committing secrets.
    app.secret_key = os.getenv("SECRET_KEY")
    if not app.secret_key:
        raise RuntimeError("SECRET_KEY is not configured. Create a .env file based on .env.example.")

    app.config["SESSION_TYPE"] = "filesystem"
    app.config["SESSION_PERMANENT"] = False
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    Session(app)

    from project.routes.analytics import analytics_bp
    from project.routes.auth import auth_bp
    from project.routes.habits import habits_bp
    from project.routes.profile import profile_bp
    from project.routes.streak import streak_bp
    from project.routes.tasks import tasks_bp
    from project.services.init_db import init_db

    if os.environ.get("WERKZEUG_RUN_MAIN") == "true" or not app.debug:
        with app.app_context():
            init_db()

    app.register_blueprint(auth_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(habits_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(streak_bp)

    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.route("/")
    def index():
        if session.get("user_id"):
            return redirect("/dashboard")
        return render_template("index.html")

    @app.route("/dashboard")
    def dashboard():
        if not session.get("user_id"):
            return redirect("/login")
        return render_template("dashboard.html")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
