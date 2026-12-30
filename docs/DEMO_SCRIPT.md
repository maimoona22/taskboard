# Demo script (about 12 minutes)

Open beforehand: the live site (wake it up, since F1 sleeps), GitHub repo, Actions tab, Jenkins
(http://localhost:8080), Docker Hub tags, the Azure portal resource group, and VS Code.

| Time | Who | Show | Say |
|---|---|---|---|
| 0:00 | Maimoona | architecture diagram | "One Flask app on Azure App Service, deployed by two independent pipelines: Jenkins and GitHub Actions. Both build the same Docker image and deploy to the same web app." |
| 1:00 | | live site: dashboard, a project, add a task | "TaskBoard tracks projects, tasks and team members. Data is in SQLite." |
| 2:00 | | `/health`, `/version` | "`/health` checks the database. `/version` shows the live commit and which pipeline deployed it." |
| 2:30 | Dua | GitHub repo, branches, closed pull requests, Projects board | "Every change is a feature branch and a reviewed pull request. `main` is protected." |
| 3:30 | Huzaifa | the merge-conflict pull request | "Two of us edited the same README line. This is how we resolved it." |
| 4:00 | | `Dockerfile`, Docker Hub tags | "Slim Python base, non-root user, health check, port 8000, built for linux/amd64. Tags say which pipeline built them." |
| 5:00 | Maimoona | Azure portal: resource group, settings, identity | "Free F1 plan, HTTPS only, `WEBSITES_PORT` 8000, secret key as an app setting. GitHub signs in by OIDC, with no stored secret. Jenkins uses a service principal. Both are limited to this one web app." |
| 6:00 | | **Live change:** edit the footer text in `base.html`, commit on a branch, open a PR, CI green, merge | "Watch CD: test, push, deploy, verify." |
| 7:30 | | Jenkins picks up the same commit within 2 minutes | "Jenkins polls every 2 minutes and runs 8 stages, from checkout to verification." |
| 8:30 | Dua | **Failed test:** PR with a broken assert | "CI goes red and the PR can't merge. Nothing is deployed." |
| 9:30 | Huzaifa | **Recovery:** Rollback workflow, or Jenkins ROLLBACK_TAG | "If verification fails, the pipeline restores the previous image automatically. We can also roll back by hand to any tag." |
| 10:30 | | Log stream, metrics, alert rule | "Container logs, Azure Monitor metrics, an alert on server errors, and an availability check every 30 minutes." |
| 11:00 | Maimoona | comparison table from the report | "Jenkins gives full control but we run and secure it ourselves. GitHub Actions is hosted and supports OIDC without secrets." |
| 12:00 | | | Questions |

**Backup plan if the internet fails:** show the screenshots in `docs/screenshots/` and run the app locally with
`docker compose up`.

## Quiz questions (practise these)

1. Why does the app listen on 8000, and how does Azure know? *(WEBSITES_PORT=8000)*
2. What is OIDC and why is it better than a stored secret? *(short-lived token, nothing to leak or rotate)*
3. What does "immutable subject" mean for this repo? *(owner and repo IDs in the `sub` claim, so a rename can't take over the trust)*
4. Why Website Contributor on the web app and not Contributor on the subscription? *(least privilege)*
5. What happens if verification fails? *(previous image restored, run stays red)*
6. Why is the container non-root? *(limits damage if the app is compromised)*
7. Why build for linux/amd64? *(App Service runs amd64; ARM images give exec format error)*
8. Difference between CI and CD here? *(CI on branches and PRs, no deploy; CD on main, deploys)*
9. Why does data reset after deploy? *(SQLite inside the container; a limitation)*
10. Polling vs webhook? *(polling needs no public URL but up to 2 minutes delay; the webhook is instant but needs a reachable Jenkins)*
11. Where are Jenkins secrets? *(git-ignored jenkins/.env → JCasC credentials)*
12. What does `/health` check? *(app answers and SQLite runs `SELECT 1`)*
