# Scenarios and screenshots

Do these after Azure is set up (`scripts/azure-setup.sh`) and both pipelines are running. Save screenshots in
`docs/screenshots/` with **exactly** these names. The report refers to them.

## Before you start (setup evidence)

| # | When | Take a screenshot of | File name |
|---|---|---|---|
| 01 | Repo page on GitHub | code, README, branches | `01-github-repo.png` |
| 02 | Insights → Network, or the closed pull requests list | feature branches merged by pull request | `02-pull-requests.png` |
| 03 | Projects board | issues #3–#5 in columns | `03-project-board.png` |
| 04 | hub.docker.com → maimoona123khan/taskboard → Tags | `d3b6c39`, `gha-…`, `jenkins-…` tags | `04-docker-hub-tags.png` |
| 05 | Azure portal → rg-taskboard | the resource list | `05-azure-resource-group.png` |
| 06 | Web app → Configuration (values hidden) | `WEBSITES_PORT`, `SECRET_KEY` shown as hidden | `06-azure-app-settings.png` |
| 07 | Managed identity → Federated credentials | the immutable subject | `07-oidc-federated-credential.png` |
| 08 | http://localhost:8080 | the Jenkins dashboard with the `taskboard` job | `08-jenkins-dashboard.png` |

## Scenario 1: successful deployment

1. Merge pull request #7 (pipelines) into `main`.
2. GitHub → Actions → **CD** runs: test → build-push → deploy → verify. Wait for green.
3. Within 2 minutes, Jenkins starts a build from polling. Wait for all 8 stages to go green.
4. Open `https://taskboard-maimoona.azurewebsites.net/version`.

| File | Shows |
|---|---|
| `10-gha-cd-success.png` | the green CD run with all jobs |
| `11-jenkins-success-stages.png` | the 8 green stages (Pipeline Overview / Stage View) |
| `12-live-app-dashboard.png` | the live site in the browser |
| `13-live-version.png` | `/version` showing the commit and `"pipeline": "jenkins"` or `"github-actions"` |

## Scenario 2: deliberately failed test

1. `git switch -c demo/failing-test`
2. In `tests/test_ops.py`, change `assert response.status_code == 200` in `test_health_reports_ok` to `== 201`.
3. Commit, push, and open a pull request.
4. CI goes **red** at *Lint and test*. The pull request can't be merged. Nothing is deployed.
5. Optional, for Jenkins: Jenkins only builds `main`, so to show its *Testing* stage failing, push the same
   change through an admin merge. **Then revert it straight away**, because GitHub CD will also stop at its test
   job, so nothing is deployed.
6. Close the pull request and delete the branch.

| File | Shows |
|---|---|
| `20-gha-ci-failed-test.png` | the red CI run with the failing assert in the log |
| `21-pr-blocked.png` | the pull request showing "checks failed" |
| `22-jenkins-failed-testing.png` | (optional) Jenkins red at *Testing*, later stages skipped |

## Scenario 3: new feature release

Use a teammate's real feature (issue #4 or #5) or yours (#3). Follow [TEAM_GUIDE.md](TEAM_GUIDE.md): branch → commit →
pull request → review → merge.

| File | Shows |
|---|---|
| `30-feature-pr-review.png` | the pull request with an approving review |
| `31-feature-cd-run.png` | the green CD run for the merge commit |
| `32-feature-live.png` | the new feature on the live site, with `/version` showing the new commit |

## Scenario 4: recovery (rollback)

**Automatic:** deploy an image that never becomes healthy. For example, temporarily set `WEBSITES_PORT=9000` in the
portal. Run **CD** (Run workflow). Verification times out, the previous image is restored, and the run stays
**red**. Set `WEBSITES_PORT=8000` back afterwards.

**Manual (GitHub):** Actions → **Rollback** → Run workflow → `image_tag` = the tag from before the feature
(e.g. `gha-<old sha>`).

**Manual (Jenkins):** taskboard → **Build with Parameters** → `ROLLBACK_TAG` = an older `jenkins-<sha>`.

| File | Shows |
|---|---|
| `40-gha-auto-rollback.png` | the red CD run with the "Roll back to the previous image" step |
| `41-gha-manual-rollback.png` | the green Rollback run |
| `42-jenkins-rollback.png` | the Jenkins build "ROLLBACK to jenkins-…" |
| `43-version-after-rollback.png` | `/version` showing the old commit again |

## Monitoring

| File | Shows |
|---|---|
| `50-log-stream.png` | web app → Log stream (gunicorn request lines) |
| `51-metrics-http5xx.png` | Monitor → Metrics: Requests and Http5xx |
| `52-alert-rule.png` | Monitor → Alerts → Alert rules |
| `53-activity-log.png` | deployments by the managed identity and the service principal |
| `54-availability-check.png` | GitHub Actions → Availability check runs |
