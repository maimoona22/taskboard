#!/usr/bin/env bash
# Restore an earlier image and wait until the app is healthy again.
# Usage: scripts/rollback.sh <image:tag>      (for example the content of .previous-image)
set -euo pipefail

IMAGE="${1:-}"
if [[ -z "$IMAGE" ]]; then
  echo "No previous image recorded; nothing to roll back to."
  exit 1
fi

echo "Rolling back to: $IMAGE"
"$(dirname "$0")/deploy.sh" "$IMAGE"
"$(dirname "$0")/verify.sh" "https://${AZURE_WEBAPP_NAME}.azurewebsites.net" "" 420
echo "Rollback complete: the app is healthy on $IMAGE"
