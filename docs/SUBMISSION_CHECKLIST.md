# Submission checklist

## Done (verified)
- [x] App: Flask + SQLite, projects, tasks, members, dashboard, `/health`, `/version`. 26 pytest tests pass, ruff clean.
- [x] GitHub: public repo, feature branches, pull requests #1, #2, #6, `.gitignore`, README, team guide, issues
  #3–#5, Projects board, `main` protected, teammates invited.
- [x] Docker: slim, non-root (uid 10001), HEALTHCHECK, port 8000, linux/amd64, compose. Pushed to Docker Hub and
  pulled back.
- [x] Pipeline code: GitHub Actions (CI, CD, rollback, availability), Jenkinsfile (8 stages, polling, webhook,
  rollback), Jenkins configuration as code.
- [x] Docs: Azure, Jenkins, monitoring, scenarios, demo script; 3 diagrams.

## To do
- [ ] **Azure MFA sign-in** → run `scripts/azure-setup.sh` (free F1). Cloud Shell works if local sign-in fails.
- [ ] `gh secret set DOCKERHUB_TOKEN -R maimoona22/taskboard`
- [ ] `gh variable set AZURE_CLIENT_ID -R maimoona22/taskboard -b <client id printed by the setup script>`
- [ ] `bash scripts/azure-jenkins-sp.sh`. If the university blocks it, see the options in `docs/AZURE.md`.
- [ ] Put `DOCKERHUB_TOKEN` in `jenkins/.env`, then `docker compose up -d --build` in `jenkins/`
- [ ] Merge pull request #7 → first deployments by both pipelines
- [ ] `ALERT_EMAIL=... bash scripts/azure-monitoring.sh`
- [ ] Dua does issue #4 and Huzaifa does issue #5, each with their own branch, pull request and merge-conflict exercise
- [ ] Scenarios 1–4 and the screenshots in `docs/SCENARIOS.md`
- [ ] Fill in the report: screenshots, the results table and the contributions table
- [ ] Practise the demo script

## After marking: delete the Azure resources

```bash
az group delete -n rg-taskboard --yes --no-wait
```

That removes the web app, plan, managed identity and alerts. If you created the Jenkins service principal, also
run `az ad sp delete --id $(az ad sp list --display-name sp-taskboard-jenkins --query "[0].appId" -o tsv)`.
