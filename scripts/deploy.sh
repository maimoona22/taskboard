#!/usr/bin/env bash
# Point the Azure web app at a new container image. Run after `az login`.
# Usage: scripts/deploy.sh <image:tag>
# Needs AZURE_RESOURCE_GROUP and AZURE_WEBAPP_NAME. Writes the image that was running
# before to .previous-image (and to $GITHUB_OUTPUT as previous_image) for rollback.
set -euo pipefail

NEW_IMAGE="${1:?usage: deploy.sh <image:tag>}"
: "${AZURE_RESOURCE_GROUP:?set AZURE_RESOURCE_GROUP}" "${AZURE_WEBAPP_NAME:?set AZURE_WEBAPP_NAME}"

previous="$(az webapp config show -g "$AZURE_RESOURCE_GROUP" -n "$AZURE_WEBAPP_NAME" \
  --query linuxFxVersion -o tsv | sed 's/^DOCKER|//')"
echo "Currently running: ${previous:-none}"
printf '%s\n' "$previous" > .previous-image
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
  echo "previous_image=$previous" >> "$GITHUB_OUTPUT"
fi

echo "Deploying: $NEW_IMAGE"
az webapp config container set -g "$AZURE_RESOURCE_GROUP" -n "$AZURE_WEBAPP_NAME" \
  --container-image-name "$NEW_IMAGE" \
  --container-registry-url "https://index.docker.io" \
  -o none
echo "Azure accepted the new image; the app restarts with it now."
