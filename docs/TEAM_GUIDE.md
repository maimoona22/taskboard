# Team guide: branch, commit, push, pull request, review, merge

Repository: https://github.com/maimoona22/taskboard

| Member | GitHub | Role in the repository | Issue |
|---|---|---|---|
| Maimoona Khan | `maimoona22` | Owner: reviews and merges pull requests | Highlight overdue tasks |
| Dua Binte Irfan | `duabinteirfan` | Collaborator | Search projects by name |
| Muhammad Huzaifa | `Zaifh6` | Collaborator | `/api/stats` JSON endpoint |

`main` is protected. Nobody pushes to it directly. Every change arrives through a pull request that the CI checks
pass and someone other than the author reviews.

---

## One-time setup (each member, on your own computer)

1. Accept the invitation. GitHub emails it, or open https://github.com/maimoona22/taskboard/invitations.
2. Install Git and Python 3.12 or newer. Then:

```powershell
git config --global user.name "Your Name"
git config --global user.email "the-email-on-your-github-account"
git clone https://github.com/maimoona22/taskboard.git
cd taskboard
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest
```

All tests should pass before you change anything.

---

## The workflow for your issue

### 1. Start from an up-to-date `main` and create a branch

```powershell
git switch main
git pull
git switch -c feature/<issue-number>-<short-name>     # e.g. feature/2-project-search
```

### 2. Make the change, then check it

```powershell
.\.venv\Scripts\ruff check .
.\.venv\Scripts\ruff format .
.\.venv\Scripts\python -m pytest
$env:SECRET_KEY = "dev"; .\.venv\Scripts\flask --app taskboard run --port 8000
```

Every feature needs at least one new test in `tests/`.

### 3. Commit with a clear message

```powershell
git add taskboard tests
git commit -m "Add search box to the projects page (#2)"
```

Good messages say *what* changed, in the imperative ("Add …", "Fix …"), and name the issue number.

### 4. Push and open a pull request

```powershell
git push -u origin feature/2-project-search
gh pr create --base main --fill        # or use the "Compare & pull request" button on GitHub
```

Write `Closes #2` in the description. GitHub then closes the issue when the pull request merges.

### 5. Review

- The CI workflow runs lint, tests and a Docker build on your pull request. It must be green.
- A teammate opens **Files changed**, comments on lines and chooses **Approve** or **Request changes**.
- If changes are requested, commit more on the same branch and `git push`. The pull request updates itself.

### 6. Merge and clean up

The owner merges with **Squash and merge**. Merging into `main` starts deployment to Azure. Afterwards:

```powershell
git switch main
git pull
git branch -d feature/2-project-search
```

---

## Practice: a simulated merge conflict (Dua and Huzaifa)

A merge conflict happens when two branches change **the same line** differently. Git can't choose, so a person
must.

1. **Both** of you, on your own feature branches, add your name to the **last line** of `README.md` (the line
   after "Team members …"). For example:
   - Dua writes: `Dua Binte Irfan (duabinteirfan)`
   - Huzaifa writes: `Muhammad Huzaifa (Zaifh6)`
2. Both commit and push, and both open pull requests.
3. The owner merges **Dua's** pull request first.
4. Huzaifa's pull request now says **"This branch has conflicts that must be resolved."** Huzaifa fixes it locally:

```powershell
git switch main
git pull
git switch feature/3-api-stats
git merge main
```

Git stops with `CONFLICT (content): Merge conflict in README.md`. Open the file. You'll see:

```
<<<<<<< HEAD
Muhammad Huzaifa (Zaifh6)
=======
Dua Binte Irfan (duabinteirfan)
>>>>>>> main
```

5. Keep **both** names, each on its own line, and delete the three marker lines (`<<<<<<<`, `=======`,
   `>>>>>>>`). Then:

```powershell
git add README.md
git commit -m "Merge main into feature/3-api-stats and resolve README conflict"
git push
```

6. The pull request turns green, and the owner merges it.

Take a screenshot of step 4 (the conflict message on GitHub) and step 5 (the resolved file) for the report.
