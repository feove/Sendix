#!/usr/bin/env bash
set -euo pipefail
# Run against an M17 backend, local test database and port 8080.
BASE="${BASE:-http://127.0.0.1:8080}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

curl -fsS -c "$TMP/sender" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS -c "$TMP/receiver" -X POST "$BASE/api/sessions" >/dev/null

pattern="$(python3 "$(dirname "$0")/pattern_fixture.py")"
transfer="$(curl -fsS -b "$TMP/sender" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg pattern "$pattern" '{pattern:$pattern}')" "$BASE/api/transfers")"
[[ "$(jq -r '.code // empty' <<<"$transfer")" == '' ]] || { echo 'FAIL: raw pattern leaked' >&2; exit 1; }
echo 'PASS: gesture pairing secret is not returned'

# A foreign Origin and Fetch Metadata header must both be rejected on write endpoints.
status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/sender" -X POST \
  -H 'Origin: https://not-sendix.example' "$BASE/api/transfers")"
[[ "$status" == 403 ]] || { echo "FAIL: malicious Origin returned $status" >&2; exit 1; }
echo 'PASS: malicious Origin blocked (HTTP 403)'

status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/sender" -X POST \
  -H 'Sec-Fetch-Site: cross-site' "$BASE/api/transfers")"
[[ "$status" == 403 ]] || { echo "FAIL: cross-site fetch returned $status" >&2; exit 1; }
echo 'PASS: cross-site browser write blocked (HTTP 403)'

# M17 permits 4 pairing guesses per anonymous receiver session per 60 seconds.
wrong="$(python3 "$(dirname "$0")/pattern_fixture.py")"
while [[ "$wrong" == "$pattern" ]]; do wrong="$(python3 "$(dirname "$0")/pattern_fixture.py")"; done
for i in $(seq 1 5); do
  status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/receiver" \
    -H 'Content-Type: application/json' -d "$(jq -nc --arg pattern "$wrong" '{pattern:$pattern}')" \
    "$BASE/api/transfers/pair")"
  if [[ "$i" == 5 ]]; then
    [[ "$status" == 429 ]] || { echo "FAIL: guess $i expected 429, got $status" >&2; exit 1; }
  else
    [[ "$status" == 404 ]] || { echo "FAIL: guess $i expected 404, got $status" >&2; exit 1; }
  fi
done
echo 'PASS: pairing attempts throttled after 4 guesses (HTTP 429)'
echo 'PASS: security smoke tests'
