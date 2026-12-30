#!/usr/bin/env bash
# Creates the service principal Jenkins uses, limited to the TaskBoard web app,
# and writes its ID and secret straight into jenkins/.env (git-ignored). Nothing is printed.
# Run after scripts/azure-setup.sh:  bash scripts/azure-jenkins-sp.sh
set -euo pipefail
export MSYS_NO_PATHCONV=1

RG=rg-taskboard
APP=taskboard-maimoona
SP_NAME=sp-taskboard-jenkins
ENV_FILE="$(dirname "$0")/../jenkins/.env"

APP_ID="$(az webapp show -g "$RG" -n "$APP" --query id -o tsv)"

# Many university tenants block app registrations for students. If so, this fails with
# "Insufficient privileges" and docs/AZURE.md lists the alternatives.
CREDS="$(az ad sp create-for-rbac --name "$SP_NAME" --role "Website Contributor" --scopes "$APP_ID" \
  --query "[appId, password, tenant]" -o tsv)"
read -r SP_ID SP_SECRET SP_TENANT <<< "$(echo $CREDS)"

touch "$ENV_FILE"
for pair in "AZURE_CLIENT_ID=$SP_ID" "AZURE_CLIENT_SECRET=$SP_SECRET" "AZURE_TENANT_ID=$SP_TENANT"; do
  key="${pair%%=*}"
  grep -v "^$key=" "$ENV_FILE" > "$ENV_FILE.tmp" || true
  echo "$pair" >> "$ENV_FILE.tmp"
  mv "$ENV_FILE.tmp" "$ENV_FILE"
done
unset CREDS SP_SECRET
echo "Service principal $SP_NAME created (app ID $SP_ID) with Website Contributor on $APP only."
echo "Its secret was written to jenkins/.env. Restart Jenkins: docker compose up -d (in jenkins/)."
