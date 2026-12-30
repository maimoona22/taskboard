"""Entry point for gunicorn in the Docker image: `gunicorn wsgi:app`."""

from taskboard import create_app

app = create_app()
