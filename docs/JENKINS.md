# Jenkins

Jenkins runs in Docker inside WSL Ubuntu. It's configured entirely as code:

| File | What it holds |
|---|---|
| [jenkins/Dockerfile](../jenkins/Dockerfile) | Jenkins LTS (Java 21), Docker CLI, Python 3, Azure CLI, plugins from `plugins.txt` |
| [jenkins/casc.yaml](../jenkins/casc.yaml) | admin user, security, credentials and the `taskboard` pipeline job (Job DSL) |
| [jenkins/compose.yaml](../jenkins/compose.yaml) | container, port 8080, Jenkins home volume, Docker socket |
| `jenkins/.env` | **secrets, git-ignored**: admin password, Docker Hub token, service principal secret |
| [Jenkinsfile](../Jenkinsfile) | the pipeline itself |

## Start and stop

Run these in Ubuntu (`wsl` in PowerShell):

```bash
cd "/mnt/c/Users/MAIMMONA KHAN/Desktop/azure final project/jenkins"
docker compose up -d --build     # start (first build downloads ~1 GB)
docker compose logs -f jenkins   # watch start-up; wait for "Jenkins is fully up and running"
docker compose down              # stop (the jenkins_home volume keeps build history)
```

Open http://localhost:8080 and sign in as `admin`. Show the password **in your own terminal**:

```bash
grep JENKINS_ADMIN_PASSWORD .env
```

## Fill in the secrets

Edit `jenkins/.env` and run `docker compose up -d` again to apply it:

- `DOCKERHUB_TOKEN`: your Docker Hub access token (Read & Write)
- `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET`: written automatically by `bash scripts/azure-jenkins-sp.sh`

## Pipeline stages

| # | Stage | What happens |
|---|---|---|
| 1 | Source Code Checkout | `checkout scm` from GitHub `main`; records the commit |
| 2 | Dependency Installation | Python virtual environment, `pip install -r requirements-dev.txt` |
| 3 | Build | `ruff check`, `ruff format --check`, byte-compile every module |
| 4 | Testing | `pytest`, results published as JUnit (test trend chart) |
| 5 | Docker Build | `docker build --platform linux/amd64`, tag `jenkins-<commit>` |
| 6 | Image Publishing | `docker push` to Docker Hub (token from credentials, never printed) |
| 7 | Deployment | `az login` as the service principal, then `scripts/deploy.sh` points the web app at the new image |
| 8 | Verification | `scripts/verify.sh` waits until `/version` shows this commit and `/health` returns 200; otherwise `scripts/rollback.sh` restores the previous image and the build fails |

## Triggers

- **Polling:** Jenkins checks GitHub every 2 minutes (`pollSCM('H/2 * * * *')`) and builds when `main` has a new
  commit. This works without any public URL.
- **Webhook:** GitHub can call `http://<public-jenkins-url>/github-webhook/` on every push, for an instant build.
  Jenkins on a laptop isn't reachable from the internet, so you need a tunnel. A free example is a Cloudflare
  quick tunnel:
  ```bash
  docker run --rm --network host cloudflare/cloudflared:latest tunnel --url http://localhost:8080
  ```
  It prints a `https://….trycloudflare.com` address. In GitHub: **Settings → Webhooks → Add webhook**:
  - Payload URL: `https://….trycloudflare.com/github-webhook/`
  - Content type: `application/json`
  - Events: just the push event

  **This makes the Jenkins login page public while the tunnel runs.** Keep the admin password strong, and stop the
  tunnel (Ctrl+C) after the demo. The address changes every time.

## Rollback

**Build with Parameters → ROLLBACK_TAG** = an existing image tag (for example `jenkins-1a2b3c4` or
`gha-1a2b3c4`). Stages 2–6 are skipped. Jenkins deploys that image and verifies that `/version` shows its commit.

## Why both pipelines can deploy

GitHub Actions and Jenkins both deploy every push to `main`, so the same commit is deployed twice, as `gha-<commit>`
and `jenkins-<commit>`. The one that finishes last stays live. `/version` → `pipeline` shows which one it was. Each
pipeline only verifies the *commit*, so either image passes the other's check.
