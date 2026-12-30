"""Tests for the endpoints the pipelines and Azure depend on: /health and /version."""

from taskboard import __version__


def test_health_reports_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "ok"}


def test_version_has_local_defaults(client, monkeypatch):
    for name in ("GIT_COMMIT", "BUILD_NUMBER", "PIPELINE", "BUILD_TIME"):
        monkeypatch.delenv(name, raising=False)
    data = client.get("/version").get_json()
    assert data == {
        "app": "taskboard",
        "version": __version__,
        "commit": "unknown",
        "build": "local",
        "pipeline": "local",
        "build_time": "unknown",
    }


def test_version_reports_build_details_from_environment(client, monkeypatch):
    monkeypatch.setenv("GIT_COMMIT", "abc1234def")
    monkeypatch.setenv("BUILD_NUMBER", "42")
    monkeypatch.setenv("PIPELINE", "github-actions")
    data = client.get("/version").get_json()
    assert data["commit"] == "abc1234def"
    assert data["build"] == "42"
    assert data["pipeline"] == "github-actions"


def test_footer_shows_short_commit(client, monkeypatch):
    monkeypatch.setenv("GIT_COMMIT", "abc1234def")
    assert b"abc1234" in client.get("/").data


def test_security_headers_are_set(client):
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_unknown_page_returns_404(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert b"Page not found" in response.data
