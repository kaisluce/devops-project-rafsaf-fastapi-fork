#!/usr/bin/env bash
# Sends steady traffic to the API so the dashboard and the SLO panels have
# data to show (useful for the demo and for the incident exercise).
#
#   kubectl -n dev port-forward svc/myapp 8080:80 &
#   monitoring/loadgen.sh                      # http://localhost:8080, 5 req/s
#   monitoring/loadgen.sh http://localhost:8080 20
#
# Stop with Ctrl-C.
set -uo pipefail

BASE_URL="${1:-http://localhost:8080}"
RATE="${2:-5}"
EMAIL="loadgen-$(date +%s)@example.com"
PASSWORD="$(head -c 18 /dev/urandom | base64)"

curl -fsS -o /dev/null -X POST "$BASE_URL/auth/register" \
  -H 'Content-Type: application/json' \
  -d "{\"email\": \"$EMAIL\", \"password\": \"$PASSWORD\"}" ||
  { echo "cannot register a user on $BASE_URL" >&2; exit 1; }

token() {
  curl -fsS -X POST "$BASE_URL/auth/access-token" \
    --data-urlencode "username=$EMAIL" --data-urlencode "password=$PASSWORD" |
    sed -E 's/.*"access_token":"([^"]+)".*/\1/'
}

TOKEN="$(token)"
echo "sending ~$RATE req/s to $BASE_URL as $EMAIL (Ctrl-C to stop)"

i=0
while true; do
  i=$((i + 1))
  # access tokens live 15 minutes: renew one every ~10 minutes
  if (( i % (RATE * 600) == 0 )); then TOKEN="$(token)"; fi

  case $((i % 10)) in
    0) path=/does-not-exist; auth=() ;;            # 404
    1) path=/auth/me; auth=() ;;                    # 401
    *) path=/auth/me; auth=(-H "Authorization: Bearer $TOKEN") ;;
  esac

  code=$(curl -s -o /dev/null -w '%{http_code}' ${auth[@]+"${auth[@]}"} "$BASE_URL$path")
  printf '%s %s %s\n' "$(date +%T)" "$code" "$path"
  sleep "$(LC_ALL=C awk "BEGIN {print 1 / $RATE}")"
done
