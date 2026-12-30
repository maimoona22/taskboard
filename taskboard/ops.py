"""Operational endpoints used by the pipelines and Azure: /health and /version."""

import os
import sqlite3

from flask import Blueprint, current_app, jsonify

from .db import get_db

bp = Blueprint("ops", __name__)


def build_info():
    """Which code is running. The pipelines bake these values into the Docker image."""
    return {
        "app": "taskboard",
        "version": current_app.config["APP_VERSION"],
        "commit": os.environ.get("GIT_COMMIT", "unknown"),
        "build": os.environ.get("BUILD_NUMBER", "local"),
        "pipeline": os.environ.get("PIPELINE", "local"),
        "build_time": os.environ.get("BUILD_TIME", "unknown"),
    }


@bp.get("/health")
def health():
    """Liveness check: the app answers and the database can run a query."""
    try:
        get_db().execute("SELECT 1").fetchone()
    except sqlite3.Error:
        return jsonify(status="error", database="unreachable"), 503
    return jsonify(status="ok", database="ok")


@bp.get("/version")
def version():
    return jsonify(build_info())
