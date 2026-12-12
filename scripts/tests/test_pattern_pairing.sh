#!/usr/bin/env bash
set -euo pipefail
# Security and correctness for the gesture pairing flow. Does not print patterns.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BASE="${BASE:-http://127.0.0.1:8080}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
pattern="$(python3 "$ROOT/scripts/tests/pattern_fixture.py")"
wrong="$(python3 "$ROOT/scripts/tests/pattern_fixture.py")"
while [[ "$wrong" == "$pattern" ]]; do wrong="$(python3 "$ROOT/scripts/tests/pattern_fixture.py")"; done

curl -fsS -c "$TMP/sender" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS -c "$TMP/receiver" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS -c "$TMP/other" -X POST "$BASE/api/sessions" >/dev/null
payload="$(jq -nc --arg p "$pattern" '{pattern:$p}')"
created="$(curl -fsS -b "$TMP/sender" -H 'Content-Type: application/json' -d "$payload" "$BASE/api/transfers")"
id="$(jq -r '.id' <<<"$created")"
[[ "$id" =~ ^[0-9a-f-]{36}$ ]] || { echo 'FAIL: invalid transfer id' >&2; exit 1; }
# Critical: the response must contain neither the raw pattern nor its digest.
[[ "$(jq -r '.code // empty' <<<"$created")" == '' && "$created" != *"$pattern"* ]] \
  || { echo 'FAIL: server exposed pattern' >&2; exit 1; }
echo 'PASS: sender pattern stored without returning the secret'

status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/other" \
  -H 'Content-Type: application/json' -d "$payload" "$BASE/api/transfers")"
[[ "$status" == 409 ]] || { echo "FAIL: expected duplicate pattern conflict, got $status" >&2; exit 1; }
echo 'PASS: duplicate active pattern rejected (409)'

status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/other" \
  -H 'Content-Type: application/json' -d '{"pattern":"0-1-2-3"}' "$BASE/api/transfers")"
[[ "$status" == 400 ]] || { echo "FAIL: weak short pattern returned $status" >&2; exit 1; }
echo 'PASS: too-short pattern rejected (400)'

status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/receiver" \
  -H 'Content-Type: application/json' -d "$(jq -nc --arg p "$wrong" '{pattern:$p}')" "$BASE/api/transfers/pair")"
[[ "$status" == 404 ]] || { echo "FAIL: wrong pattern returned $status" >&2; exit 1; }
echo 'PASS: wrong pattern rejected (404)'

status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/sender" \
  -H 'Content-Type: application/json' -d "$payload" "$BASE/api/transfers/pair")"
[[ "$status" == 409 ]] || { echo "FAIL: sender self-pair returned $status" >&2; exit 1; }
echo 'PASS: cannot pair with own session (409)'

curl -fsS -b "$TMP/receiver" -H 'Content-Type: application/json' -d "$payload" \
  "$BASE/api/transfers/pair" | jq -e --arg id "$id" '.status == "WAITING_FOR_CONFIRMATION" and .transferId == $id' >/dev/null
for side in sender receiver; do
  curl -fsS -b "$TMP/$side" "$BASE/api/transfers/$id" |
    jq -e '.status == "WAITING_FOR_CONFIRMATION" and .verificationRequired == false and .code == null and .senderConfirmed == false and .receiverConfirmed == false' >/dev/null
done
echo 'PASS: both devices enter review without a code or automatic server confirmation'
curl -fsS -b "$TMP/sender" -X POST "$BASE/api/transfers/$id/confirm" |
  jq -e '.status == "WAITING_FOR_CONFIRMATION" and .senderConfirmed and (.receiverConfirmed | not)' >/dev/null
curl -fsS -b "$TMP/receiver" -X POST "$BASE/api/transfers/$id/confirm" \
  | jq -e '.status == "TRANSFERRING"' >/dev/null
echo 'PASS: correct pattern pairs and both devices confirm'

status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/other" \
  -H 'Content-Type: application/json' -d "$payload" "$BASE/api/transfers/pair")"
[[ "$status" == 404 ]] || { echo "FAIL: second receiver returned $status" >&2; exit 1; }
echo 'PASS: consumed pattern cannot be reused by a second receiver'
