#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
BASE="http://localhost:8080"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
curl -fsS -c "$TMP/sender.cookies" -X POST "$BASE/api/sessions" >/dev/null
DATA="$(curl -fsS -b "$TMP/sender.cookies" -X POST "$BASE/api/transfers")"
ID="$(jq -r '.id' <<< "$DATA")"
echo "Abandoned transfer: $ID"
echo 'Do not pair it. Waiting 78 seconds (test abandoned retention = 75s)...'
sleep 78
DB_NAME="${POSTGRES_DB:-sendix_db}"
DB_USER="${POSTGRES_USER:-feove}"
for i in $(seq 1 15); do
  COUNT="$(docker compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" -tAc \
    "SELECT count(*) FROM transfers WHERE id = '$ID'::uuid" | tr -d '[:space:]')"
  if [[ "$COUNT" == 0 ]]; then echo 'PASS: abandoned transfer removed'; exit 0; fi
  sleep 2
done
echo "FAIL: abandoned transfer still exists" >&2
exit 1
