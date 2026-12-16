#!/bin/sh
# Drives /load so the HPA can add pods. Port-forward first:
#   kubectl port-forward -n dev svc/myapp 8080:80
#   k8s/loadtest.sh
# Watch with: kubectl get hpa -n dev -w
set -eu

BASE_URL="${1:-http://localhost:8080}"
DURATION="${2:-90}"
WORKERS="${3:-8}"

echo "GET $BASE_URL/load for ${DURATION}s with $WORKERS workers"
i=1
while [ "$i" -le "$WORKERS" ]; do
  (
    end=$(( $(date +%s) + DURATION ))
    while [ "$(date +%s)" -lt "$end" ]; do
      curl -s -o /dev/null "$BASE_URL/load" || true
    done
  ) &
  i=$((i + 1))
done
wait
echo "done. kubectl get hpa -n dev"
