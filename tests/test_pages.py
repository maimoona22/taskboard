"""Tests for projects, tasks, team members and the dashboard."""

import html

import pytest

from taskboard import create_app


def text(response):
    """Page text with HTML escapes such as &#34; turned back into characters."""
    return html.unescape(response.get_data(as_text=True))


def add_project(client, name="Website", description=""):
    return client.post(
        "/projects", data={"name": name, "description": description}, follow_redirects=True
    )


def add_member(client, name="Ali", role="Developer"):
    return client.post("/members", data={"name": name, "role": role}, follow_redirects=True)


def add_task(client, project_id=1, **fields):
    data = {"title": "Write docs", "status": "todo", "member_id": "", "due_date": ""}
    data.update(fields)
    return client.post(f"/projects/{project_id}/tasks", data=data, follow_redirects=True)


# ---------------------------------------------------------------- members


def test_add_member(client, query):
    response = add_member(client, "Sara", "Tester")
    assert b"Sara added to the team." in response.data
    assert [tuple(r) for r in query("SELECT name, role FROM members")] == [("Sara", "Tester")]


def test_member_name_is_required(client, query):
    response = add_member(client, "   ")
    assert b"Name is required." in response.data
    assert query("SELECT * FROM members") == []


def test_removing_member_unassigns_their_tasks(client, query):
    add_project(client)
    add_member(client)
    add_task(client, member_id="1")
    client.post("/members/1/delete", follow_redirects=True)
    assert query("SELECT member_id FROM tasks")[0]["member_id"] is None


# ---------------------------------------------------------------- projects


def test_create_project_and_view_it(client):
    response = add_project(client, "Website", "Launch the new site")
    assert 'Project "Website" created.' in text(response)
    page = client.get("/projects/1")
    assert page.status_code == 200
    assert b"Launch the new site" in page.data


def test_project_names_must_be_unique(client, query):
    add_project(client, "Website")
    response = add_project(client, "Website")
    assert b"already exists" in response.data
    assert len(query("SELECT * FROM projects")) == 1


def test_project_name_length_is_limited(client, query):
    response = add_project(client, "x" * 101)
    assert b"at most 100 characters" in response.data
    assert query("SELECT * FROM projects") == []


def test_deleting_project_deletes_its_tasks(client, query):
    add_project(client)
    add_task(client)
    client.post("/projects/1/delete", follow_redirects=True)
    assert query("SELECT * FROM projects") == []
    assert query("SELECT * FROM tasks") == []


def test_missing_project_returns_404(client):
    assert client.get("/projects/999").status_code == 404


# ---------------------------------------------------------------- tasks


def test_add_task_with_assignee_and_due_date(client, query):
    add_project(client)
    add_member(client)
    response = add_task(client, title="Design logo", member_id="1", due_date="2026-12-31")
    assert 'Task "Design logo" added.' in text(response)
    task = query("SELECT title, member_id, status, due_date FROM tasks")[0]
    assert tuple(task) == ("Design logo", 1, "todo", "2026-12-31")


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"title": ""}, b"Task title is required."),
        ({"status": "finished"}, b"Unknown status."),
        ({"member_id": "99"}, b"Unknown team member."),
        ({"due_date": "31/12/2026"}, b"Due date must look like"),
    ],
)
def test_invalid_tasks_are_rejected(client, query, fields, message):
    add_project(client)
    response = add_task(client, **fields)
    assert message in response.data
    assert query("SELECT * FROM tasks") == []


def test_change_task_status(client, query):
    add_project(client)
    add_task(client)
    response = client.post("/tasks/1/status", data={"status": "done"}, follow_redirects=True)
    assert b"is now Done" in response.data
    assert query("SELECT status FROM tasks")[0]["status"] == "done"


def test_delete_task(client, query):
    add_project(client)
    add_task(client)
    client.post("/tasks/1/delete", follow_redirects=True)
    assert query("SELECT * FROM tasks") == []


# ---------------------------------------------------------------- dashboard


def test_dashboard_shows_progress_and_workload(client):
    add_project(client, "Website")
    add_member(client, "Sara")
    add_task(client, title="One", member_id="1", status="done")
    add_task(client, title="Two", member_id="1")
    page = client.get("/").data.decode()
    assert "1/2 done" in page
    assert 'aria-valuenow="50"' in page
    assert "Sara" in page


def test_empty_dashboard(client):
    page = client.get("/")
    assert page.status_code == 200
    assert b"No projects yet." in page.data


# ---------------------------------------------------------------- start-up and security


def test_demo_data_is_seeded_on_first_start(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "demo.sqlite"), "SEED_DEMO_DATA": True})
    page = app.test_client().get("/").data
    assert b"Website launch" in page


def test_post_without_csrf_token_is_rejected(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "csrf.sqlite"), "SEED_DEMO_DATA": False})
    response = app.test_client().post("/projects", data={"name": "Sneaky"})
    assert response.status_code == 400


def test_post_with_csrf_token_is_accepted(tmp_path):
    app = create_app({"DATABASE": str(tmp_path / "csrf.sqlite"), "SEED_DEMO_DATA": False})
    client = app.test_client()
    client.get("/projects")  # the form page creates the session token
    with client.session_transaction() as session:
        token = session["csrf_token"]
    response = client.post("/projects", data={"name": "Real", "csrf_token": token})
    assert response.status_code == 302
