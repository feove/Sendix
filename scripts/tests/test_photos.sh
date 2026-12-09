#!/usr/bin/env bash
set -euo pipefail

# Runs entirely on localhost. Browser pairing test is done separately on phone + laptop.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FIXTURES="${1:-$ROOT/scripts/tests/fixtures}"
BASE="${BASE:-http://localhost:8080}"
for name in sample.jpg sample.webp; do
  [[ -f "$FIXTURES/$name" ]] || { echo "Missing $FIXTURES/$name" >&2; exit 2; }
done

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
sender="$tmp/sender.cookies"
receiver="$tmp/receiver.cookies"

curl -fsS -c "$sender" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS -c "$receiver" -X POST "$BASE/api/sessions" >/dev/null
pattern="$(python3 "$ROOT/scripts/tests/pattern_fixture.py")"
transfer="$(curl -fsS -b "$sender" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg pattern "$pattern" '{pattern:$pattern}')" "$BASE/api/transfers")"
id="$(jq -r '.id' <<< "$transfer")"
[[ -n "$id" && "$id" != null ]]
echo "Created pattern transfer $id"

# Pair immediately — within the 60-second deadline.
curl -fsS -b "$receiver" -H 'Content-Type: application/json' \
  -d "$(jq -n --arg pattern "$pattern" '{pattern:$pattern}')" \
  "$BASE/api/transfers/pair" | jq -e '.status == "WAITING_FOR_CONFIRMATION"' >/dev/null
# M19: receiver must enter sender-only two-character code.
m19_hex="$(curl -fsS -b "$sender" "$BASE/api/transfers/$id" | jq -r '.code // empty')"
[[ "$m19_hex" =~ ^[0-9A-F]{2}$ ]] || { echo "FAIL: sender-only hex challenge missing" >&2; exit 1; }
curl -fsS -b "$receiver" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg code "$m19_hex" '{code:$code}')" \
  "$BASE/api/transfers/$id/verify-code" >/dev/null
curl -fsS -b "$sender" -X POST "$BASE/api/transfers/$id/confirm" >/dev/null
curl -fsS -b "$receiver" -X POST "$BASE/api/transfers/$id/confirm" \
  | jq -e '.status == "TRANSFERRING"' >/dev/null

for name in sample.jpg sample.webp; do
  echo "Uploading $name"
  curl -fsS -b "$sender" -F "file=@$FIXTURES/$name" \
    "$BASE/api/transfers/$id/files" | jq -e --arg name "$name" '.filename == $name' >/dev/null
done

# Extension alone is not enough: fake photo must be rejected by backend signature checks.
printf 'not actually jpeg data' > "$tmp/fake.jpg"
status="$(curl -sS -o "$tmp/fake.error" -w '%{http_code}' -b "$sender" \
  -F "file=@$tmp/fake.jpg" "$BASE/api/transfers/$id/files")"
[[ "$status" == 400 ]] || {
  echo "FAIL: fake JPEG should get HTTP 400 (got $status)" >&2
  cat "$tmp/fake.error" >&2
  exit 1
}
echo 'PASS: fake JPEG refused (HTTP 400)'

curl -fsS -b "$sender" -X POST "$BASE/api/transfers/$id/complete" \
  | jq -e '.status == "AVAILABLE" and .itemCount == 2' >/dev/null
items="$(curl -fsS -b "$receiver" "$BASE/api/transfers/$id/files")"
jq -e 'length == 2' <<< "$items" >/dev/null

for name in sample.jpg sample.webp; do
  itemid="$(jq -r --arg name "$name" '.[] | select(.filename == $name) | .id' <<< "$items")"
  [[ -n "$itemid" && "$itemid" != null ]]
  curl -fsS -b "$receiver" "$BASE/api/transfers/$id/files/$itemid" -o "$tmp/$name"
  cmp "$FIXTURES/$name" "$tmp/$name"
  echo "PASS: $name downloaded, exact byte-for-byte match"
done

echo 'PASS: JPEG + WebP upload, invalid JPEG rejection, completion and downloads'
