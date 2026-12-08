#!/usr/bin/env bash
set -euo pipefail

# Tests real browser-like requests through Vite proxy to Spring Boot, not just curl direct to :8080.
BASE="${BASE:-http://localhost:5173}"
ORIGIN="${ORIGIN:-$BASE}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

status="$(curl -sS -m 30 -o "$TMP/ok.json" -w '%{http_code}' \
  -c "$TMP/session.cookies" -X POST \
  -H "Origin: $ORIGIN" -H 'Sec-Fetch-Site: same-origin' \
  "$BASE/api/sessions")"
if [[ ! "$status" =~ ^2[0-9][0-9]$ ]]; then
  echo "FAIL: browser-like session POST via Vite returned HTTP $status (expected 2xx)" >&2
  cat "$TMP/ok.json" >&2
  exit 1
fi
echo 'PASS: same-origin write through Vite proxy accepted'

status="$(curl -sS -m 30 -o "$TMP/bad.json" -w '%{http_code}' \
  -b "$TMP/session.cookies" -X POST \
  -H 'Origin: https://evil.example' -H 'Sec-Fetch-Site: cross-site' \
  "$BASE/api/transfers")"
if [[ "$status" != 403 ]]; then
  echo "FAIL: hostile browser origin returned HTTP $status (expected 403)" >&2
  cat "$TMP/bad.json" >&2
  exit 1
fi
echo 'PASS: malicious cross-origin write still rejected (HTTP 403)'
echo 'PASS: Vite proxy security regression tests'
