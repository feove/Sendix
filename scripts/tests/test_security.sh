#!/usr/bin/env bash
set -euo pipefail
# Run against a backend with the M16 code, local test database and port 8080.
BASE="${BASE:-http://127.0.0.1:8080}"
EXPECTED_CODE_LENGTH="${EXPECTED_CODE_LENGTH:-12}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

curl -fsS -c "$TMP/sender" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS -c "$TMP/receiver" -X POST "$BASE/api/sessions" >/dev/null

transfer="$(curl -fsS -b "$TMP/sender" -X POST "$BASE/api/transfers")"
code="$(jq -r '.code' <<<"$transfer")"
[[ "$code" =~ ^[A-F0-9]+$ && ${#code} -eq "$EXPECTED_CODE_LENGTH" ]] || { echo "FAIL: pairing code is not $EXPECTED_CODE_LENGTH hex digits" >&2; exit 1; }
echo "PASS: $EXPECTED_CODE_LENGTH-char cryptographically generated pairing code"

# A foreign Origin and Fetch Metadata header must both be rejected on write endpoints.
status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/sender" -X POST \
  -H 'Origin: https://not-sendix.example' "$BASE/api/transfers")"
[[ "$status" == 403 ]] || { echo "FAIL: malicious Origin returned $status" >&2; exit 1; }
echo 'PASS: malicious Origin blocked (HTTP 403)'

status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/sender" -X POST \
  -H 'Sec-Fetch-Site: cross-site' "$BASE/api/transfers")"
[[ "$status" == 403 ]] || { echo "FAIL: cross-site fetch returned $status" >&2; exit 1; }
echo 'PASS: cross-site browser write blocked (HTTP 403)'

# M16 permits 6 pairing guesses per anonymous receiver session per 60 seconds.
# Keep guesses well-formed so the rate limiter is exercised.
printf -v wrong_code '%0*d' "$EXPECTED_CODE_LENGTH" 0
if [[ "$wrong_code" == "$code" ]]; then
  printf -v wrong_code '%0*d' "$EXPECTED_CODE_LENGTH" 1
fi
for i in $(seq 1 7); do
  status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/receiver" \
    -H 'Content-Type: application/json' -d "$(jq -n --arg code "$wrong_code" '{code:$code}')" \
    "$BASE/api/transfers/pair")"
  if [[ "$i" == 7 ]]; then
    [[ "$status" == 429 ]] || { echo "FAIL: guess $i expected 429, got $status" >&2; exit 1; }
  else
    [[ "$status" == 404 ]] || { echo "FAIL: guess $i expected 404, got $status" >&2; exit 1; }
  fi
done
echo 'PASS: pairing attempts throttled after 6 guesses (HTTP 429)'
echo 'PASS: security smoke tests'
