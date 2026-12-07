#!/usr/bin/env bash
set -euo pipefail

# Run as: bash scripts/tests/test_expiration.sh /tmp/sendix-fixtures
# Test configuration: available-seconds=15, cleanup.interval-ms=2000
cd "$(dirname "$0")/../.."
FIXTURES="${1:-/tmp/sendix-fixtures}"
[[ -f "$FIXTURES/sample.pdf" ]] || { echo "Missing $FIXTURES/sample.pdf"; exit 2; }
BASE="http://localhost:8080"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

# Separate sessions, pair immediately (within the 60-second pairing-code lifetime).
curl -fsS -c "$TMP/sender.cookies" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS -c "$TMP/receiver.cookies" -X POST "$BASE/api/sessions" >/dev/null
TRANSFER="$(curl -fsS -b "$TMP/sender.cookies" -X POST "$BASE/api/transfers")"
ID="$(jq -r '.id' <<< "$TRANSFER")"
CODE="$(jq -r '.code' <<< "$TRANSFER")"
echo "Created transfer $ID with code $CODE"
curl -fsS -b "$TMP/receiver.cookies" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg code "$CODE" '{code:$code}')" "$BASE/api/transfers/pair" \
  | jq -e '.status == "WAITING_FOR_CONFIRMATION"' >/dev/null
curl -fsS -b "$TMP/sender.cookies" -X POST "$BASE/api/transfers/$ID/confirm" >/dev/null
curl -fsS -b "$TMP/receiver.cookies" -X POST "$BASE/api/transfers/$ID/confirm" \
  | jq -e '.status == "TRANSFERRING"' >/dev/null

# Upload, complete, and download BEFORE the short testing retention period ends.
ITEM="$(curl -fsS -b "$TMP/sender.cookies" -F "file=@$FIXTURES/sample.pdf" \
  "$BASE/api/transfers/$ID/files")"
ITEM_ID="$(jq -r '.id' <<< "$ITEM")"
curl -fsS -b "$TMP/sender.cookies" -X POST "$BASE/api/transfers/$ID/complete" \
  | jq -e '.status == "AVAILABLE"' >/dev/null
curl -fsS -b "$TMP/receiver.cookies" "$BASE/api/transfers/$ID/files/$ITEM_ID" -o "$TMP/download.pdf"
cmp "$FIXTURES/sample.pdf" "$TMP/download.pdf"
echo 'PASS: file downloadable immediately after completion'

DB_NAME="${POSTGRES_DB:-sendix_db}"
DB_USER="${POSTGRES_USER:-feove}"
query() {
  docker compose exec -T postgres psql -U "$DB_USER" -d "$DB_NAME" -tAc "$1" | tr -d '[:space:]'
}
KEY="$(query "SELECT storage_key FROM transfer_items WHERE id = '$ITEM_ID'::uuid")"
[[ "$KEY" =~ ^[a-f0-9-]{36}$ ]] || { echo 'Missing storage key'; exit 1; }
STORAGE="backend/data/uploads/$KEY"
[[ -f "$STORAGE" ]] || { echo "Expected file missing: $STORAGE"; exit 1; }
echo "Storage file exists: $KEY"

echo 'Waiting 17 seconds for the 15-second test expiration...'
sleep 17
STATUS="$(curl -s -o /dev/null -w '%{http_code}' -b "$TMP/receiver.cookies" \
  "$BASE/api/transfers/$ID/files/$ITEM_ID")"
[[ "$STATUS" == 410 || "$STATUS" == 404 ]] || {
  echo "FAIL: expired download returned HTTP $STATUS (expected 410 or 404)"; exit 1;
}
echo "PASS: expired download rejected (HTTP $STATUS)"

# Scheduler should prune SQL records and corresponding file. Allow a little scheduling jitter.
for i in $(seq 1 15); do
  COUNT="$(query "SELECT count(*) FROM transfers WHERE id = '$ID'::uuid")"
  if [[ "$COUNT" == 0 && ! -e "$STORAGE" ]]; then
    echo 'PASS: expired transfer, item metadata, and file removed'
    exit 0
  fi
  sleep 2
done
echo "FAIL: cleanup did not finish; row count=$COUNT; file exists=$([[ -e "$STORAGE" ]] && echo yes || echo no)" >&2
exit 1
