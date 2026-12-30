#!/usr/bin/env bash
# Azure Monitor alert: email when the web app returns server errors (HTTP 5xx).
# Run after scripts/azure-setup.sh:  ALERT_EMAIL=you@example.com bash scripts/azure-monitoring.sh
# Cost: a metric alert rule with one time series is about US$0.10 per month; email is free.
set -euo pipefail
export MSYS_NO_PATHCONV=1

RG=rg-taskboard
APP=taskboard-maimoona
: "${ALERT_EMAIL:?Set ALERT_EMAIL to the address that should receive alerts}"

APP_ID="$(az webapp show -g "$RG" -n "$APP" --query id -o tsv)"

echo "== Action group: who gets notified"
az monitor action-group create -g "$RG" -n ag-taskboard --short-name taskboard \
  --action email owner "$ALERT_EMAIL" --tags project=taskboard -o none

echo "== Alert: more than 5 server errors (HTTP 5xx) within 5 minutes"
az monitor metrics alert create -g "$RG" -n alert-taskboard-http5xx \
  --scopes "$APP_ID" \
  --condition "total Http5xx > 5" \
  --window-size 5m --evaluation-frequency 1m --severity 2 \
  --description "TaskBoard is returning server errors (HTTP 5xx)" \
  --action ag-taskboard --tags project=taskboard -o none

echo "== Alert: health check below 100% (Azure's /health probe is failing)"
az monitor metrics alert create -g "$RG" -n alert-taskboard-health \
  --scopes "$APP_ID" \
  --condition "avg HealthCheckStatus < 100" \
  --window-size 5m --evaluation-frequency 1m --severity 1 \
  --description "TaskBoard /health is failing on Azure" \
  --action ag-taskboard --tags project=taskboard -o none

az monitor metrics alert list -g "$RG" --query "[].{name:name, enabled:enabled, severity:severity}" -o table
