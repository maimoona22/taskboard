"""Builds docs/report/TaskBoard_Report.docx from real results and the files in docs/screenshots.

Run:  .venv/Scripts/python docs/report/build_report.py
Screenshots that don't exist yet appear as a highlighted "[Insert screenshot …]" placeholder.
"""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_COLOR_INDEX
from docx.shared import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / "docs" / "screenshots"
DIAGRAMS = ROOT / "docs" / "diagrams"
OUT = Path(__file__).with_name("TaskBoard_Report.docx")

doc = Document()
doc.styles["Normal"].font.name = "Calibri"
doc.styles["Normal"].font.size = Pt(11)


def para(text, bold=False, italic=False):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.bold, run.italic = bold, italic
    return p


def todo(text):
    run = doc.add_paragraph().add_run(f"[{text}]")
    run.font.highlight_color = WD_COLOR_INDEX.YELLOW


def bullets(items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def table(header, rows):
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Light Grid Accent 1"
    for cell, text in zip(t.rows[0].cells, header, strict=True):
        cell.text = text
    for row in rows:
        for cell, text in zip(t.add_row().cells, row, strict=True):
            cell.text = text
    doc.add_paragraph()


def image(path, caption, width=6.3):
    if path.exists():
        doc.add_picture(str(path), width=Inches(width))
        para(caption, italic=True)
    else:
        todo(f"Insert screenshot {path.name}: {caption}")


def code(text):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9)


# ---------------------------------------------------------------- title
doc.add_heading("TaskBoard: CI/CD to Microsoft Azure with Jenkins and GitHub Actions", 0)
para("DevOps course project · Institute of Management Sciences")
para("Team: Maimoona Khan, Dua Binte Irfan, Muhammad Huzaifa")
para("Repository: https://github.com/maimoona22/taskboard")
para("Live app: https://taskboard-maimoona.azurewebsites.net")
para("Date: 30 December 2026")

# ---------------------------------------------------------------- 1
doc.add_heading("1. Introduction", 1)
para(
    "TaskBoard is a small Flask and SQLite web application for tracking projects, tasks and team members. "
    "The goal of the project is DevOps, not the app itself: the same container image is built, tested and "
    "deployed to the same Azure App Service web app by two independent CI/CD pipelines, Jenkins and "
    "GitHub Actions."
)

# ---------------------------------------------------------------- 2
doc.add_heading("2. Architecture", 1)
image(DIAGRAMS / "architecture.png", "Figure 1: Architecture")
table(
    ["Part", "Technology"],
    [
        ["Application", "Python 3.13, Flask 3.1.3, SQLite, gunicorn 27.0.1"],
        ["Quality", "pytest 9.2.0 (26 tests), ruff 0.17.8 (lint, format, security rules)"],
        [
            "Source control",
            "Git, GitHub (public repo, protected main, pull requests, issues, Projects)",
        ],
        [
            "Container",
            "Docker, python:3.13-slim, non-root uid 10001, HEALTHCHECK, port 8000, linux/amd64",
        ],
        ["Registry", "Docker Hub: maimoona123khan/taskboard"],
        ["Hosting", "Azure App Service for Linux (container), Free F1 plan, Central India"],
        ["CI/CD", "GitHub Actions; Jenkins LTS (Java 21) in Docker, configured as code"],
        [
            "Monitoring",
            "App Service container logs, Azure Monitor metrics and alerts, scheduled check",
        ],
    ],
)

# ---------------------------------------------------------------- 3
doc.add_heading("3. Application", 1)
bullets(
    [
        "Dashboard: totals, tasks by status, progress per project, open tasks per member.",
        "Projects, tasks (assignee, status, due date) and team members: create, update, delete.",
        "/health: JSON status; also runs SELECT 1 on the database and returns 503 if it fails.",
        "/version: JSON with the live commit, build number, pipeline and build time (baked into the image).",
    ]
)
image(SHOTS / "12-live-app-dashboard.png", "Figure 2: Live dashboard on Azure")
image(SHOTS / "13-live-version.png", "Figure 3: /version on Azure")
para("Real result, local checks (30 Dec 2026):", bold=True)
code(
    "ruff check .           -> All checks passed!\nruff format --check .  -> 13 files already formatted\npytest                 -> 26 passed"
)

# ---------------------------------------------------------------- 4
doc.add_heading("4. Source control and teamwork", 1)
bullets(
    [
        "main is protected: no direct pushes, pull request with 1 approving review, no force-push or deletion.",
        "Every change came through a feature branch and a squash-merged pull request "
        "(#1 app, #2 team guide, #6 Docker, #7 pipelines).",
        "One feature issue per member (#3 overdue tasks, #4 project search, #5 /api/stats) on a GitHub "
        "Projects board; docs/TEAM_GUIDE.md gives every member the branch → commit → push → PR → review → "
        "merge steps and a simulated merge conflict.",
    ]
)
image(SHOTS / "01-github-repo.png", "Figure 4: GitHub repository")
image(SHOTS / "02-pull-requests.png", "Figure 5: Pull requests")
image(SHOTS / "02c-commits.png", "Figure 5b: Commit history on main")
image(SHOTS / "02d-pr7-pipelines.png", "Figure 5c: Pull request #7 (pipelines)")
image(SHOTS / "03-project-board.png", "Figure 6: Projects board")

# ---------------------------------------------------------------- 5
doc.add_heading("5. Docker", 1)
para(
    "The image uses the slim Python base, installs dependencies in a cached layer, runs as an unprivileged "
    "user, exposes port 8000 and has a HEALTHCHECK on /health. It is built for linux/amd64, which App "
    "Service requires."
)
para("Real results:", bold=True)
code(
    "Image size: 187 MB on disk, 45.5 MB compressed\n"
    "docker ps  -> taskboard-test  Up 53 seconds (healthy)\n"
    "docker exec taskboard-test id -> uid=10001(app) gid=10001(app)\n"
    "Pushed maimoona123khan/taskboard:d3b6c39 and :latest, removed the local copy, pulled it back:\n"
    '/version -> {"commit":"d3b6c39724109efd275be83f3e08c72e5754d45d","pipeline":"manual",...}'
)
image(SHOTS / "04-docker-hub-tags.png", "Figure 7: Docker Hub tags (linux/amd64)")

# ---------------------------------------------------------------- 6
doc.add_heading("6. Azure", 1)
table(
    ["Resource", "Value"],
    [
        ["Resource group", "rg-taskboard (uaenorth)"],
        ["App Service plan", "asp-taskboard, Linux, F1 (free), centralindia"],
        ["Web app", "taskboard-maimoona, container from Docker Hub, HTTPS only, TLS 1.2+, FTP off"],
        [
            "App settings",
            "WEBSITES_PORT=8000, SECRET_KEY (random, hidden), SESSION_COOKIE_SECURE=true",
        ],
        ["Logging / health", "container logs to file system; health check path /health"],
        [
            "GitHub identity",
            "user-assigned managed identity id-taskboard-github, Website Contributor on the web app only",
        ],
    ],
)
para("What happened (real):", bold=True)
bullets(
    [
        "Azure required MFA before creating resources (RequestDisallowedByAzure); the student signed in again with MFA.",
        "The university policy allows only five regions. F1 in uaenorth was refused: "
        "'Current Limit (F1 App Service instances): 0', so the plan was created in centralindia.",
        "After setup: /health returned 200, /version showed commit d3b6c39, and http:// redirected (301) to https://.",
    ]
)
image(
    SHOTS / "05-azure-resource-group.png",
    "Figure 8: Azure resources and web app settings (Azure CLI output, SECRET_KEY hidden)",
)
image(
    SHOTS / "07-oidc-federated-credential.png",
    "Figure 8b: Federated credential with the immutable subject, and the role scoped to the web app",
)

# ---------------------------------------------------------------- 7
doc.add_heading("7. GitHub Actions", 1)
image(DIAGRAMS / "github-actions.png", "Figure 9: GitHub Actions workflows")
bullets(
    [
        "ci.yml: on branch pushes and pull requests: ruff, pytest, Docker build and container smoke test.",
        "cd.yml: on main: test, build and push gha-<sha>, deploy, verify /version = commit and /health = 200; "
        "on failure, restore the previous image and keep the run red.",
        "rollback.yml: manual, deploy any existing tag and verify it. availability.yml: /health every 30 minutes.",
        "Azure login uses OIDC with a user-assigned managed identity: no secret is stored in GitHub. This repository "
        "was created after 15 July 2026, so GitHub uses the immutable subject "
        "repo:maimoona22@321920134/taskboard@1518422074:environment:production, which is what the federated "
        "credential trusts.",
    ]
)
image(SHOTS / "09-github-actions.png", "Figure 10a: GitHub Actions page")
para(
    "For several hours GitHub assigned no runner, so runs stayed queued. When they finally ran, CD run #5 "
    "failed at Lint and test: the runner called pytest directly and Python could not find the taskboard "
    "package (ModuleNotFoundError, exit code 4). Nothing was built or deployed, because the later jobs "
    'depend on the tests. Adding pythonpath = ["."] to the pytest configuration fixed it (PR #10), and CI '
    "then passed. The scheduled availability check also ran and passed against the live site."
)
image(
    SHOTS / "20-gha-cd-failed.png",
    "Figure 10b: Failed CD run: tests failed, build and deploy skipped",
)
image(
    SHOTS / "10-gha-ci-success.png",
    "Figure 10c: CI run after the fix: Lint and test and Docker build passed",
)
image(SHOTS / "09b-gha-availability-success.png", "Figure 10d: Scheduled availability check passed")
image(SHOTS / "09c-gha-runs.png", "Figure 10e: GitHub Actions run history")
para(
    "After the fix was merged, CD run #6 passed end to end: tests, image push (gha-c5d725c), deployment "
    "to Azure through OIDC with the managed identity, and verification. The live /version then returned "
    "commit c5d725c, build 6, pipeline github-actions.",
    bold=True,
)
image(
    SHOTS / "10-gha-cd-success.png",
    "Figure 10f: Successful CD run: test, build and push, deploy and verify",
)
image(
    SHOTS / "13c-live-version-gha.png",
    "Figure 10g: Live /version after the GitHub Actions deployment",
)
image(
    SHOTS / "12c-live-app-after-gha.png", "Figure 10h: Live app after the GitHub Actions deployment"
)

# ---------------------------------------------------------------- 8
doc.add_heading("8. Jenkins", 1)
image(DIAGRAMS / "jenkins.png", "Figure 11: Jenkins pipeline", width=5.0)
bullets(
    [
        "Jenkins LTS (Java 21) runs in Docker in WSL Ubuntu, with plugins, credentials and the job defined in "
        "code (jenkins/Dockerfile, plugins.txt, casc.yaml). Secrets come from the git-ignored jenkins/.env.",
        "Stages: Source Code Checkout, Dependency Installation, Build, Testing, Docker Build, Image Publishing, "
        "Deployment, Verification. GitHub is polled every 2 minutes; /github-webhook/ is supported.",
        "Rollback: the ROLLBACK_TAG parameter skips the build stages and deploys an earlier image.",
        "The university tenant refused the service principal ('Insufficient privileges to complete the "
        "operation'). As a workaround, Jenkins deploys with an Azure CLI session stored in the container. "
        "This is recorded as a limitation (section 12).",
    ]
)
image(
    SHOTS / "08-jenkins-dashboard.png",
    "Figure 12a: Jenkins dashboard (job created by configuration as code)",
)
image(SHOTS / "11-jenkins-stages.png", "Figure 12b: Jenkins Stage View for builds #1-#4")
image(
    SHOTS / "11b-jenkins-build3-graph.png",
    "Figure 12c: Build #3 started by Jenkins Admin, revision eb85fa4, tests passed",
)
image(SHOTS / "11c-jenkins-test-report.png", "Figure 12d: Jenkins JUnit test report")
para("Real Jenkins results (31 Dec 2026):", bold=True)
table(
    ["Build", "Result", "Reason"],
    [
        [
            "#1 (started by polling)",
            "Stages 1-5 passed; failed at Image Publishing",
            'Docker Hub token was not yet in jenkins/.env ("password is empty")',
        ],
        ["#2", "Interrupted", "Jenkins was restarted to load the token"],
        [
            "#3",
            "Stages 1-6 passed (image jenkins-eb85fa4 pushed); failed at Deployment",
            "No Azure sign-in: the university blocks service principals and device-code sign-in",
        ],
    ],
)
image(
    SHOTS / "22-jenkins-failed-build1-console.png", "Figure 12e: Failed pipeline: build #1 console"
)
image(
    SHOTS / "23-jenkins-build3-deploy-failed-console.png",
    "Figure 12f: Failed pipeline: build #3 console at Deployment",
)

# ---------------------------------------------------------------- 9
doc.add_heading("9. Scenarios", 1)
table(
    ["Scenario", "Expected", "Actual result", "Evidence"],
    [
        [
            "Successful deployment",
            "both pipelines green, /version shows new commit",
            "GitHub Actions: yes. CD run #6 deployed and verified commit c5d725c (/version shows pipeline "
            "github-actions). Jenkins: partly. It built, tested and published jenkins-eb85fa4, but its deploy "
            "was blocked by the university sign-in policy.",
            "10, 11, 13",
        ],
        [
            "Deliberately failed test",
            "CI red, PR blocked, nothing deployed",
            "Happened for real: GitHub Actions CD run #5 failed at Lint and test (pytest could not import "
            "the package), so build and deploy were skipped and the live site was untouched. Fixed in "
            "PR #10; CI then passed. Jenkins build #1 also stopped before deploying.",
            "10b, 10c, 12e",
        ],
        [
            "New feature release",
            "PR reviewed, merged, CD green, feature live",
            "Done: the fix in PR #10 was reviewed, merged into protected main, and deployed automatically "
            "by GitHub Actions CD run #6; /version showed the new commit.",
            "5, 5b, 5c",
        ],
        [
            "Recovery",
            "failed verification rolls back; manual rollback restores old commit",
            "Not run: needs a pipeline that can deploy. The rollback logic is in cd.yml, rollback.yml, "
            "the Jenkinsfile and scripts/rollback.sh.",
            "code",
        ],
    ],
)

# ---------------------------------------------------------------- 10
doc.add_heading("10. Monitoring", 1)
bullets(
    [
        "Application logs: az webapp log tail / portal Log stream (gunicorn access and error log).",
        "Deployment logs: GitHub Actions run logs, Jenkins console, Azure Activity log.",
        "Azure Monitor: Requests, Http5xx, Response Time, Health check status.",
        "Alerts (scripts/azure-monitoring.sh): Http5xx > 5 in 5 minutes; health check below 100%.",
        "Common errors and fixes: docs/MONITORING.md.",
    ]
)
image(SHOTS / "50-log-stream.png", "Figure 13: Live log stream (az webapp log tail)")
para(
    "The alert rules in scripts/azure-monitoring.sh were written but not created, because each rule costs "
    "money and the project uses the free plan."
)

# ---------------------------------------------------------------- 11
doc.add_heading("11. Security", 1)
bullets(
    [
        "No secrets in Git: .env files are ignored; SECRET_KEY is an Azure app setting; Docker Hub token is a "
        "GitHub secret and a Jenkins credential.",
        "GitHub → Azure uses OIDC (short-lived tokens) bound to the immutable repository subject and the "
        "production environment, which only protected branches may use.",
        "Least privilege: the managed identity has Website Contributor on the single web app only.",
        "HTTPS only, TLS 1.2+, FTP and basic-auth publishing disabled, secure session cookie.",
        "App: CSRF tokens on all forms, parameterised SQL, safe response headers, input length limits; "
        "ruff security (bandit) rules in CI.",
        "Container runs as a non-root user; slim base image; .dockerignore keeps tests, docs and secrets out.",
        "Protected main branch with required review.",
    ]
)

# ---------------------------------------------------------------- 12
doc.add_heading("12. Jenkins and GitHub Actions compared", 1)
table(
    ["Aspect", "Jenkins", "GitHub Actions"],
    [
        [
            "Hosting",
            "self-hosted (our Docker container); we patch and secure it",
            "hosted by GitHub; nothing to run",
        ],
        ["Configuration", "Jenkinsfile + JCasC YAML + plugins", "YAML workflows in the repo"],
        [
            "Triggers",
            "polling every 2 min; webhook needs a public URL",
            "native push, PR, schedule, manual events",
        ],
        ["Azure login", "client secret, or (here) a stored user session", "OIDC, no stored secret"],
        ["Cost", "free software, but our machine and time", "free for public repositories"],
        [
            "Flexibility",
            "any plugin, any tool on the agent",
            "large marketplace; limited to runner images",
        ],
        [
            "Visibility",
            "Stage View, JUnit trends on our server",
            "run logs and summaries next to the code",
        ],
    ],
)

# ---------------------------------------------------------------- 13
doc.add_heading("13. Limitations", 1)
bullets(
    [
        "SQLite lives inside the container: data resets on every restart or deployment.",
        "Free F1 plan: no Always On (cold starts), 60 CPU minutes per day, single instance.",
        "Jenkins runs on a laptop: it only works while the laptop is on; the webhook needs a tunnel.",
        "Jenkins deploys with the student's own Azure session because the university blocks service principals "
        "(not least privilege).",
        "Both pipelines deploy every commit to main; whichever finishes last stays live.",
        "During the project, GitHub Actions runs on this repository stayed queued for long periods, and the home "
        "internet connection repeatedly timed out.",
    ]
)

# ---------------------------------------------------------------- 14
doc.add_heading("14. Contributions", 1)
table(
    ["Member", "GitHub", "What they did", "Pull requests / commits"],
    [
        [
            "Maimoona Khan",
            "maimoona22",
            "Repository owner: app, Docker, Azure setup and sign-ins, both pipelines, report",
            "PRs #1, #2, #6, #7, #8; all 5 commits on main",
        ],
        [
            "Dua Binte Irfan",
            "duabinteirfan",
            "Collaborator; planned task: search projects by name (issue #4)",
            "None on GitHub yet (issue #4 open)",
        ],
        [
            "Muhammad Huzaifa",
            "Zaifh6",
            "Collaborator; planned task: /api/stats JSON endpoint (issue #5)",
            "None on GitHub yet (issue #5 open)",
        ],
    ],
)

# ---------------------------------------------------------------- 15
doc.add_heading("15. Use of AI", 1)
para(
    "Claude Code (Anthropic) was used as an assistant to write the application code, tests, Dockerfile, "
    "pipeline definitions, setup scripts, documentation, diagrams and this report's structure, and to run and "
    "debug commands. All results in this report come from commands that were actually run; nothing was "
    "invented. The team reviewed the work, did all sign-ins and approvals, and is responsible for it."
)

doc.save(OUT)
print(f"Saved {OUT}")
