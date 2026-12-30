#!/usr/bin/env bash
# Creates the Azure resources for TaskBoard and the GitHub Actions identity.
# Run after `az login`, from Git Bash or WSL:  bash scripts/azure-setup.sh
# Cost: free. Uses the Free F1 Linux plan (set SKU=B1 for Basic, ~US$13/month, if the free limits hurt).
# Safe to re-run: existing resources are kept; SECRET_KEY is only created if missing.
set -euo pipefail
export MSYS_NO_PATHCONV=1   # stop Git Bash from rewriting /subscriptions/... paths

LOCATION="${LOCATION:-uaenorth}"   # university policy allows: uaenorth, centralindia,
                                   # indiasouthcentral, koreacentral, polandcentral
RG=rg-taskboard
PLAN=asp-taskboard
SKU="${SKU:-F1}"
APP=taskboard-maimoona
IMAGE="${IMAGE:-maimoona123khan/taskboard:latest}"
IDENTITY=id-taskboard-github
# This repository uses GitHub's immutable OIDC subject format (created after 15 July 2026):
# repo:<owner>@<owner-id>/<repo>@<repo-id>:environment:<name>
GITHUB_SUBJECT="repo:maimoona22@321920134/taskboard@1518422074:environment:production"
TAGS=(project=taskboard course=devops)

step() { printf '\n== %s\n' "$*"; }

step "Resource group $RG in $LOCATION"
# The group can stay where it is; the plan and app may be in another allowed region.
if [[ "$(az group exists -n "$RG")" != "true" ]]; then
  az group create -n "$RG" -l "$LOCATION" --tags "${TAGS[@]}" -o none
fi

step "Linux App Service plan $PLAN ($SKU)"
az appservice plan create -g "$RG" -n "$PLAN" -l "$LOCATION" --is-linux --sku "$SKU" --tags "${TAGS[@]}" -o none

step "Container web app $APP running $IMAGE"
if ! az webapp show -g "$RG" -n "$APP" -o none 2>/dev/null; then
  az webapp create -g "$RG" -p "$PLAN" -n "$APP" \
    --container-image-name "$IMAGE" --container-registry-url "https://index.docker.io" \
    --https-only true --tags "${TAGS[@]}" -o none
fi

step "App settings: port, secret key, secure cookies"
if [[ -z "$(az webapp config appsettings list -g "$RG" -n "$APP" --query "[?name=='SECRET_KEY'].name" -o tsv)" ]]; then
  SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))' 2>/dev/null || python -c 'import secrets; print(secrets.token_hex(32))')"
  az webapp config appsettings set -g "$RG" -n "$APP" --settings SECRET_KEY="$SECRET_KEY" -o none
  unset SECRET_KEY
fi
az webapp config appsettings set -g "$RG" -n "$APP" -o none --settings \
  WEBSITES_PORT=8000 \
  SESSION_COOKIE_SECURE=true \
  SEED_DEMO_DATA=true \
  WEBSITES_ENABLE_APP_SERVICE_STORAGE=false \
  WEBSITES_CONTAINER_START_TIME_LIMIT=300

step "HTTPS only, TLS 1.2+, no FTP, HTTP/2"
az webapp update -g "$RG" -n "$APP" --https-only true -o none
az webapp config set -g "$RG" -n "$APP" -o none \
  --min-tls-version 1.2 --ftps-state Disabled --http20-enabled true
if [[ "$SKU" != "F1" ]]; then
  az webapp config set -g "$RG" -n "$APP" --always-on true -o none   # not available on Free
fi

step "Health check on /health"
az webapp config set -g "$RG" -n "$APP" -o none \
  --generic-configurations '{"healthCheckPath": "/health"}' \
  || echo "WARNING: this plan refused the health check setting; the pipelines still check /health."

step "Turn off basic-auth publishing credentials (deployments use Azure AD instead)"
for policy in ftp scm; do
  az resource update -g "$RG" --namespace Microsoft.Web --resource-type basicPublishingCredentialsPolicies \
    --parent "sites/$APP" -n "$policy" --set properties.allow=false -o none
done

step "Container logs to the file system (7 days, 35 MB)"
az webapp log config -g "$RG" -n "$APP" --docker-container-logging filesystem -o none

APP_ID="$(az webapp show -g "$RG" -n "$APP" --query id -o tsv)"

step "User-assigned managed identity $IDENTITY for GitHub Actions"
az identity create -g "$RG" -n "$IDENTITY" -l "$LOCATION" --tags "${TAGS[@]}" -o none
CLIENT_ID="$(az identity show -g "$RG" -n "$IDENTITY" --query clientId -o tsv)"
PRINCIPAL_ID="$(az identity show -g "$RG" -n "$IDENTITY" --query principalId -o tsv)"

step "Federated credential: trust GitHub OIDC tokens for the production environment only"
if ! az identity federated-credential show -g "$RG" --identity-name "$IDENTITY" -n github-production -o none 2>/dev/null; then
  az identity federated-credential create -g "$RG" --identity-name "$IDENTITY" -n github-production \
    --issuer "https://token.actions.githubusercontent.com" \
    --subject "$GITHUB_SUBJECT" \
    --audiences "api://AzureADTokenExchange" -o none
fi

step "Role: Website Contributor on this web app only (not the resource group or subscription)"
if [[ -z "$(az role assignment list --assignee "$PRINCIPAL_ID" --scope "$APP_ID" --query "[?roleDefinitionName=='Website Contributor'].id" -o tsv)" ]]; then
  az role assignment create --assignee-object-id "$PRINCIPAL_ID" --assignee-principal-type ServicePrincipal \
    --role "Website Contributor" --scope "$APP_ID" -o none
fi

step "Done"
echo "Web app:            https://$APP.azurewebsites.net"
echo "AZURE_CLIENT_ID:    $CLIENT_ID   (GitHub variable; an ID, not a secret)"
echo "AZURE_TENANT_ID:    $(az account show --query tenantId -o tsv)"
echo "AZURE_SUBSCRIPTION_ID: $(az account show --query id -o tsv)"
