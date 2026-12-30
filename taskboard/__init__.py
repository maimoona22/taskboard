"""TaskBoard: a small team task tracker built with Flask and SQLite."""

import logging
import os
import secrets

from flask import Flask, render_template

from . import db
from .ops import bp as ops_bp
from .ops import build_info
from .security import init_security
from .views import bp as views_bp

__version__ = "1.0.0"


def create_app(test_config=None):
    """Create and configure the Flask application (the "application factory" pattern)."""
    app = Flask(__name__, instance_relative_config=True)

    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        # Fine for local development; in Azure SECRET_KEY is set as an app setting.
        secret_key = secrets.token_hex(32)
        logging.getLogger(__name__).warning("SECRET_KEY is not set; using a temporary random key.")

    app.config.from_mapping(
        APP_VERSION=__version__,
        SECRET_KEY=secret_key,
        DATABASE=os.environ.get("DATABASE_PATH")
        or os.path.join(app.instance_path, "taskboard.sqlite"),
        SEED_DEMO_DATA=os.environ.get("SEED_DEMO_DATA", "true").lower() == "true",
        CSRF_ENABLED=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)

    db.init_app(app)
    init_security(app)
    app.register_blueprint(views_bp)
    app.register_blueprint(ops_bp)

    @app.context_processor
    def inject_build_info():
        return {"build": build_info()}

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", code=404, message="Page not found."), 404

    @app.errorhandler(400)
    def bad_request(_error):
        return render_template("error.html", code=400, message="Bad request."), 400

    with app.app_context():
        db.init_db(seed=app.config["SEED_DEMO_DATA"])

    return app
