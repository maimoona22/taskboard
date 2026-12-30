"""Web pages: dashboard, projects, tasks and team members."""

import sqlite3
from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .db import get_db

bp = Blueprint("views", __name__)

STATUSES = {"todo": "To do", "in_progress": "In progress", "done": "Done"}
MAX_NAME = 100
MAX_DESCRIPTION = 500


def _check_text(value, label, limit, required=True):
    """Return an error message, or None if the value is acceptable."""
    if required and not value:
        return f"{label} is required."
    if len(value) > limit:
        return f"{label} must be at most {limit} characters."
    return None


def _form(field):
    return request.form.get(field, "").strip()


def _get_or_404(table, row_id):
    # `table` is always one of our own constants, never user input.
    queries = {
        "projects": "SELECT * FROM projects WHERE id = ?",
        "tasks": "SELECT * FROM tasks WHERE id = ?",
        "members": "SELECT * FROM members WHERE id = ?",
    }
    row = get_db().execute(queries[table], (row_id,)).fetchone()
    if row is None:
        abort(404)
    return row


# ---------------------------------------------------------------- dashboard


@bp.get("/")
def dashboard():
    db = get_db()
    totals = db.execute(
        "SELECT (SELECT COUNT(*) FROM projects) AS projects,"
        " (SELECT COUNT(*) FROM members) AS members,"
        " (SELECT COUNT(*) FROM tasks) AS tasks"
    ).fetchone()
    by_status = dict.fromkeys(STATUSES, 0)
    for row in db.execute("SELECT status, COUNT(*) AS n FROM tasks GROUP BY status"):
        by_status[row["status"]] = row["n"]
    projects = db.execute(
        "SELECT p.id, p.name, COUNT(t.id) AS total,"
        " COALESCE(SUM(t.status = 'done'), 0) AS done"
        " FROM projects p LEFT JOIN tasks t ON t.project_id = p.id"
        " GROUP BY p.id ORDER BY p.name"
    ).fetchall()
    workload = db.execute(
        "SELECT m.id, m.name, m.role, COUNT(t.id) AS open_tasks"
        " FROM members m LEFT JOIN tasks t ON t.member_id = m.id AND t.status != 'done'"
        " GROUP BY m.id ORDER BY open_tasks DESC, m.name"
    ).fetchall()
    return render_template(
        "dashboard.html",
        totals=totals,
        by_status=by_status,
        statuses=STATUSES,
        projects=projects,
        workload=workload,
    )


# ---------------------------------------------------------------- projects


@bp.route("/projects", methods=["GET", "POST"])
def projects():
    db = get_db()
    if request.method == "POST":
        name, description = _form("name"), _form("description")
        error = _check_text(name, "Project name", MAX_NAME) or _check_text(
            description, "Description", MAX_DESCRIPTION, required=False
        )
        if error is None:
            try:
                db.execute(
                    "INSERT INTO projects (name, description) VALUES (?, ?)", (name, description)
                )
                db.commit()
            except sqlite3.IntegrityError:
                error = f'A project called "{name}" already exists.'
        if error:
            flash(error, "error")
        else:
            flash(f'Project "{name}" created.', "success")
        return redirect(url_for("views.projects"))

    rows = db.execute(
        "SELECT p.*, COUNT(t.id) AS task_count FROM projects p"
        " LEFT JOIN tasks t ON t.project_id = p.id GROUP BY p.id ORDER BY p.name"
    ).fetchall()
    return render_template("projects.html", projects=rows)


@bp.get("/projects/<int:project_id>")
def project_detail(project_id):
    project = _get_or_404("projects", project_id)
    db = get_db()
    tasks = db.execute(
        "SELECT t.*, m.name AS member_name FROM tasks t"
        " LEFT JOIN members m ON m.id = t.member_id WHERE t.project_id = ?"
        " ORDER BY CASE t.status WHEN 'todo' THEN 0 WHEN 'in_progress' THEN 1 ELSE 2 END, t.id",
        (project_id,),
    ).fetchall()
    members = db.execute("SELECT id, name FROM members ORDER BY name").fetchall()
    return render_template(
        "project_detail.html", project=project, tasks=tasks, members=members, statuses=STATUSES
    )


@bp.post("/projects/<int:project_id>/delete")
def delete_project(project_id):
    project = _get_or_404("projects", project_id)
    db = get_db()
    db.execute("DELETE FROM projects WHERE id = ?", (project_id,))
    db.commit()
    flash(f'Project "{project["name"]}" deleted.', "success")
    return redirect(url_for("views.projects"))


# ---------------------------------------------------------------- tasks


def _member_id_from_form():
    """Return (member_id or None, error or None) for the optional assignee field."""
    raw = _form("member_id")
    if not raw:
        return None, None
    if not raw.isdigit():
        return None, "Unknown team member."
    row = get_db().execute("SELECT id FROM members WHERE id = ?", (int(raw),)).fetchone()
    return (row["id"], None) if row else (None, "Unknown team member.")


@bp.post("/projects/<int:project_id>/tasks")
def add_task(project_id):
    _get_or_404("projects", project_id)
    title, status, due_date = _form("title"), _form("status") or "todo", _form("due_date")
    member_id, error = _member_id_from_form()
    error = _check_text(title, "Task title", MAX_NAME) or error
    if error is None and status not in STATUSES:
        error = "Unknown status."
    if error is None and due_date:
        try:
            date.fromisoformat(due_date)
        except ValueError:
            error = "Due date must look like 2026-12-31."

    if error:
        flash(error, "error")
    else:
        db = get_db()
        db.execute(
            "INSERT INTO tasks (project_id, member_id, title, status, due_date)"
            " VALUES (?, ?, ?, ?, ?)",
            (project_id, member_id, title, status, due_date or None),
        )
        db.commit()
        flash(f'Task "{title}" added.', "success")
    return redirect(url_for("views.project_detail", project_id=project_id))


@bp.post("/tasks/<int:task_id>/status")
def update_task_status(task_id):
    task = _get_or_404("tasks", task_id)
    status = _form("status")
    if status not in STATUSES:
        flash("Unknown status.", "error")
    else:
        db = get_db()
        db.execute("UPDATE tasks SET status = ? WHERE id = ?", (status, task_id))
        db.commit()
        flash(f'"{task["title"]}" is now {STATUSES[status]}.', "success")
    return redirect(url_for("views.project_detail", project_id=task["project_id"]))


@bp.post("/tasks/<int:task_id>/delete")
def delete_task(task_id):
    task = _get_or_404("tasks", task_id)
    db = get_db()
    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    flash(f'Task "{task["title"]}" deleted.', "success")
    return redirect(url_for("views.project_detail", project_id=task["project_id"]))


# ---------------------------------------------------------------- team members


@bp.route("/members", methods=["GET", "POST"])
def members():
    db = get_db()
    if request.method == "POST":
        name, role = _form("name"), _form("role")
        error = _check_text(name, "Name", MAX_NAME) or _check_text(
            role, "Role", MAX_NAME, required=False
        )
        if error:
            flash(error, "error")
        else:
            db.execute("INSERT INTO members (name, role) VALUES (?, ?)", (name, role))
            db.commit()
            flash(f"{name} added to the team.", "success")
        return redirect(url_for("views.members"))

    rows = db.execute(
        "SELECT m.*, COUNT(t.id) AS task_count FROM members m"
        " LEFT JOIN tasks t ON t.member_id = m.id GROUP BY m.id ORDER BY m.name"
    ).fetchall()
    return render_template("members.html", members=rows)


@bp.post("/members/<int:member_id>/delete")
def delete_member(member_id):
    member = _get_or_404("members", member_id)
    db = get_db()
    db.execute("DELETE FROM members WHERE id = ?", (member_id,))
    db.commit()
    flash(f"{member['name']} removed. Their tasks are now unassigned.", "success")
    return redirect(url_for("views.members"))
