# TaskBoard

A small team task tracker built with **Python, Flask and SQLite**. It's the application for a university DevOps
project. The same Azure web app is deployed by **two independent CI/CD pipelines: Jenkins and GitHub Actions**.

## Features

- **Dashboard:** totals, tasks by status, progress per project, open tasks per member
- **Projects:** create, view, delete (deleting a project deletes its tasks)
- **Tasks:** add with assignee, status and due date; change status; delete
- **Team members:** add, remove (their tasks become unassigned)
- **`/health`:** JSON liveness check that also queries the database (HTTP 503 if it fails)
- **`/version`:** JSON showing the live commit, build number and the pipeline that deployed it
- **Security:** CSRF tokens on every form, safe response headers, parameterised SQL, secret key from the environment

## Run it locally (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
$env:SECRET_KEY = "local-dev-only"
.\.venv\Scripts\flask --app taskboard run --port 8000
```

Open http://127.0.0.1:8000. On first start, the database is created in `instance/` and filled with demo data.

## Tests and lint

```powershell
.\.venv\Scripts\ruff check .
.\.venv\Scripts\ruff format --check .
.\.venv\Scripts\python -m pytest
```

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `SECRET_KEY` | Signs session cookies. **Set it in production.** | random per start |
| `DATABASE_PATH` | SQLite file location | `instance/taskboard.sqlite` |
| `SEED_DEMO_DATA` | Add demo data to an empty database | `true` |
| `SESSION_COOKIE_SECURE` | Send the cookie over HTTPS only | `false` |
| `GIT_COMMIT`, `BUILD_NUMBER`, `PIPELINE`, `BUILD_TIME` | Shown by `/version`; set by the pipelines at build time | `unknown` / `local` |

## Project layout

```
taskboard/          the Flask application
  views.py          dashboard, projects, tasks, members
  ops.py            /health and /version
  db.py, schema.sql SQLite access and tables
  security.py       CSRF and response headers
  templates/, static/
tests/              pytest tests
wsgi.py             entry point for gunicorn
docs/               team guide, diagrams, report material
```

## How we work

We use one branch per issue, pull requests into `main`, and a review before each merge. See
[docs/TEAM_GUIDE.md](docs/TEAM_GUIDE.md).

## Team

Team members (each person adds their own name in their first pull request):
