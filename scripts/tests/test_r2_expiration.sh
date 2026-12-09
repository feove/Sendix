#!/usr/bin/env bash
set -euo pipefail

# Start backend with SENDIX_STORAGE_MODE=r2, AVAILABLE_SECONDS=15, CLEANUP_INTERVAL_MS=2000.
# Checks database and browser download authorization; verify R2 bucket deletion in Cloudflare.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
FIXTURE="${1:-/tmp/sendix-fixtures/sample.png}"
BASE="${BASE:-http://127.0.0.1:8080}"
[[ -f "$FIXTURE" ]] || { echo "Missing fixture: $FIXTURE" >&2; exit 2; }
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

curl -fsS -c "$TMP/send.cookies" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS -c "$TMP/recv.cookies" -X POST "$BASE/api/sessions" >/dev/null
pattern="$(python3 "$ROOT/scripts/tests/pattern_fixture.py")"
transfer="$(curl -fsS -b "$TMP/send.cookies" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg pattern "$pattern" '{pattern:$pattern}')" "$BASE/api/transfers")"
id="$(jq -r '.id' <<< "$transfer")"
echo "Transfer: $id (pair within 60 seconds; handled automatically)"
curl -fsS -b "$TMP/recv.cookies" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg pattern "$pattern" '{pattern:$pattern}')" \
  "$BASE/api/transfers/pair" >/dev/null
# M19: receiver must enter sender-only two-character code.
m19_hex="$(curl -fsS -b "$TMP/send.cookies" "$BASE/api/transfers/$id" | jq -r '.code // empty')"
[[ "$m19_hex" =~ ^[0-9A-F]{2}$ ]] || { echo "FAIL: sender-only hex challenge missing" >&2; exit 1; }
curl -fsS -b "$TMP/recv.cookies" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg code "$m19_hex" '{code:$code}')" \
  "$BASE/api/transfers/$id/verify-code" >/dev/null
curl -fsS -b "$TMP/send.cookies" -X POST "$BASE/api/transfers/$id/confirm" >/dev/null
curl -fsS -b "$TMP/recv.cookies" -X POST "$BASE/api/transfers/$id/confirm" >/dev/null
item="$(curl -fsS -b "$TMP/send.cookies" -F "file=@$FIXTURE" "$BASE/api/transfers/$id/files")"
item_id="$(jq -r '.id' <<< "$item")"
curl -fsS -b "$TMP/send.cookies" -X POST "$BASE/api/transfers/$id/complete" >/dev/null
curl -fsS -b "$TMP/recv.cookies" "$BASE/api/transfers/$id/files/$item_id" -o "$TMP/received.png"
cmp "$FIXTURE" "$TMP/received.png"
echo "PASS: Downloaded file matches; check object sendix/<UUID> in Cloudflare R2"

# Local Docker database for metadata. Not the Neon cloud database.
dbuser="${POSTGRES_USER:-feove}"
dbname="${POSTGRES_DB:-sendix_db}"
query() { docker compose exec -T postgres psql -U "$dbuser" -d "$dbname" -tAc "$1" | tr -d '[:space:]'; }
key="$(query "SELECT storage_key FROM transfer_items WHERE id = '$item_id'::uuid")"
[[ "$key" =~ ^[0-9a-f-]{36}$ ]] || { echo "FAIL: missing storage key" >&2; exit 1; }
echo "R2 object to inspect: sendix/$key"
echo "Waiting 17 seconds (only use 15-second retention test settings)..."
sleep 17
status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/recv.cookies" "$BASE/api/transfers/$id/files/$item_id")"
[[ "$status" == 404 || "$status" == 410 ]] || { echo "FAIL: expired download returned $status" >&2; exit 1; }
echo "PASS: expired download denied (HTTP $status)"
for _ in $(seq 1 20); do
  count="$(query "SELECT count(*) FROM transfers WHERE id = '$id'::uuid")"
  if [[ "$count" == 0 ]]; then
    echo "PASS: database transfer + file metadata cleaned up"
    echo "FINAL CHECK: In Cloudflare R2, sendix/$key should now be absent."
    exit 0
  fi
  sleep 2
done
echo "FAIL: expired transfer remains in database" >&2
exit 1
