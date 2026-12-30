# Monitoring and troubleshooting

## 1. Application logs (what the container prints)

Gunicorn writes every request and error to stdout. Azure saves it because container logging is set to
`filesystem`.

```bash
az webapp log tail -g rg-taskboard -n taskboard-maimoona          # live stream (Ctrl+C to stop)
az webapp log download -g rg-taskboard -n taskboard-maimoona --log-file logs.zip
```

**Portal:** Web app → **Monitoring → Log stream**.

Locally: `docker logs <container>`, or `docker compose logs web`.

## 2. Deployment logs (what the platform did)

| Where | Shows |
|---|---|
| GitHub → **Actions → CD → run** | test, build, push, deploy and verify steps; the run summary lists the new and previous image |
| Jenkins → **taskboard → build → Pipeline Overview / Console Output** | the eight stages with timings and logs |
| Portal → web app → **Deployment Center → Logs** | when the container image changed |
| Portal → web app → **Activity log** | who changed what (the managed identity or the service principal), and when |
| `az monitor activity-log list -g rg-taskboard --offset 1d -o table` | the same in the terminal |
| Portal → web app → **Diagnose and solve problems → Container issues** | why a container failed to start |

## 3. Azure Monitor metrics

Portal → web app → **Monitoring → Metrics**. Useful charts:

- **Http5xx** (server errors), **Http4xx**
- **Requests** and **Response Time**
- **Health check status** (100 = healthy)
- **CPU Percentage** and **Memory Percentage** (App Service plan)

Terminal:

```bash
APP_ID=$(az webapp show -g rg-taskboard -n taskboard-maimoona --query id -o tsv)
MSYS_NO_PATHCONV=1 az monitor metrics list --resource "$APP_ID" --metric Http5xx Requests --interval PT5M --offset 1h -o table
```

## 4. Alerts

[scripts/azure-monitoring.sh](../scripts/azure-monitoring.sh) creates:

| Alert | Condition | Severity |
|---|---|---|
| `alert-taskboard-http5xx` | more than 5 HTTP 5xx responses in 5 minutes | 2 (warning) |
| `alert-taskboard-health` | health check status below 100% | 1 (error) |

Both email the address in the `ag-taskboard` action group. Portal: **Monitor → Alerts**.

Also, the GitHub **Availability check** workflow calls `/health` every 30 minutes. A failure turns red and
GitHub emails the owner.

## 5. Common deployment errors and fixes

| Symptom | Likely cause | Fix |
|---|---|---|
| Site shows *Application Error*, log says the container didn't respond on port 80 | `WEBSITES_PORT` missing | `az webapp config appsettings set ... --settings WEBSITES_PORT=8000` |
| *Container didn't respond to HTTP pings… within 230 s* | slow first start, or the app crashed | Check the log stream. `WEBSITES_CONTAINER_START_TIME_LIMIT=300` is already set. |
| Log shows `exec format error` | image built for ARM (Apple Silicon) | Build with `--platform linux/amd64` (both pipelines do) |
| `manifest unknown` / `pull access denied` | wrong image name or tag, or a private repository | `docker manifest inspect maimoona123khan/taskboard:<tag>`; keep the repository public, or add registry credentials |
| GitHub `azure/login`: *AADSTS700213: No matching federated identity record found* | the OIDC subject doesn't match | The job must use `environment: production`. The subject must be the **immutable** form `repo:maimoona22@321920134/taskboard@1518422074:environment:production`. |
| GitHub `azure/login`: *Unable to get ACTIONS_ID_TOKEN_REQUEST_URL* | missing `id-token: write` permission | Add it to the job's `permissions` |
| `AuthorizationFailed … does not have authorization to perform action` | role missing or wrong scope | `az role assignment list --assignee <client-id> --all -o table`. It should show Website Contributor on the web app. Role changes can take up to 5 minutes to apply. |
| `RequestDisallowedByPolicy` when creating resources | university region policy | Use uaenorth, centralindia, indiasouthcentral, koreacentral or polandcentral |
| `az ad sp create-for-rbac`: *Insufficient privileges* | the tenant blocks app registrations | See *If the university blocks the Jenkins service principal* in [AZURE.md](AZURE.md) |
| Jenkins: `permission denied … /var/run/docker.sock` | wrong `DOCKER_GID` | `getent group docker` in Ubuntu → set `DOCKER_GID` in `jenkins/.env` → `docker compose up -d` |
| Jenkins stops when you close the terminal | WSL idle shutdown | `%USERPROFILE%\.wslconfig` sets `instanceIdleTimeout=-1` and `vmIdleTimeout=-1` |
| `docker push`: timeouts / *use of closed network connection* | slow home upload | Retry (Docker reuses layers already uploaded). Pushing from GitHub Actions avoids the home connection. |
| Gunicorn: `Control server error: Permission denied '/app/.gunicorn'` | gunicorn 27's control socket in a read-only home folder | `control_socket_disable = True` in `gunicorn.conf.py` (done) |
| Verification times out, then rollback runs | the new image is unhealthy, or the other pipeline deployed at the same time | Read the log stream. Check `/version` to see which pipeline is live. Rerun. |
| Data disappeared after a deployment | SQLite lives in the container, by design | See *Data* in [AZURE.md](AZURE.md) |
