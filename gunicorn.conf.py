"""Gunicorn settings for the Docker image."""

import os

bind = f"0.0.0.0:{os.environ.get('PORT', '8000')}"
workers = int(os.environ.get("GUNICORN_WORKERS", "2"))
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
timeout = 60
# Load the app once before forking workers: the database is created a single time
# and every worker shares the same SECRET_KEY.
preload_app = True
# Gunicorn 27 adds a control socket under the home folder; we don't use it, and the
# non-root user may not write there.
control_socket_disable = True
accesslog = "-"  # access log to stdout, so `docker logs` and Azure log stream show it
errorlog = "-"
