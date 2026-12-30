"""Small security helpers: CSRF protection for forms and safe HTTP response headers."""

import hmac
import secrets

from flask import abort, request, session


def csrf_token():
    """Return this session's CSRF token, creating it on first use. Used in every form."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def init_security(app):
    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def check_csrf():
        if request.method != "POST" or not app.config.get("CSRF_ENABLED", True):
            return
        expected = session.get("csrf_token")
        sent = request.form.get("csrf_token", "")
        if not expected or not hmac.compare_digest(sent, expected):
            abort(400)

    @app.after_request
    def set_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        return response
