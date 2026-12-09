#!/usr/bin/env bash
set -euo pipefail
# Local-only defensive tests: rejects fake files and individual files above 10 MiB.
# Requires Python 3 + curl + jq and a locally running backend.
BASE="${BASE:-http://127.0.0.1:8080}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

curl -fsS --max-time 30 -c "$TMP/sender" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS --max-time 30 -c "$TMP/receiver" -X POST "$BASE/api/sessions" >/dev/null
pattern="$(python3 "$(dirname "$0")/pattern_fixture.py")"
transfer="$(curl -fsS --max-time 30 -b "$TMP/sender" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg pattern "$pattern" '{pattern:$pattern}')" "$BASE/api/transfers")"
id="$(jq -r '.id' <<< "$transfer")"
curl -fsS --max-time 30 -b "$TMP/receiver" -H 'Content-Type: application/json' \
  -d "$(jq -n --arg pattern "$pattern" '{pattern:$pattern}')" "$BASE/api/transfers/pair" >/dev/null
# M19: receiver must enter sender-only two-character code.
m19_hex="$(curl -fsS -b "$TMP/sender" "$BASE/api/transfers/$id" | jq -r '.code // empty')"
[[ "$m19_hex" =~ ^[0-9A-F]{2}$ ]] || { echo "FAIL: sender-only hex challenge missing" >&2; exit 1; }
curl -fsS -b "$TMP/receiver" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg code "$m19_hex" '{code:$code}')" \
  "$BASE/api/transfers/$id/verify-code" >/dev/null
curl -fsS --max-time 30 -b "$TMP/sender" -X POST "$BASE/api/transfers/$id/confirm" >/dev/null
curl -fsS --max-time 30 -b "$TMP/receiver" -X POST "$BASE/api/transfers/$id/confirm" >/dev/null

printf 'This file is not a PDF' > "$TMP/fake.pdf"
status="$(curl -sS --max-time 30 -o "$TMP/error" -w '%{http_code}' -b "$TMP/sender" \
  -F "file=@$TMP/fake.pdf" "$BASE/api/transfers/$id/files")"
[[ "$status" == 400 ]] || { echo "FAIL: fake PDF returned HTTP $status, expected 400" >&2; cat "$TMP/error" >&2; exit 1; }
echo 'PASS: fake PDF rejected (HTTP 400)'

python - "$TMP/too-big.txt" <<'PY'
import sys
from pathlib import Path
Path(sys.argv[1]).write_bytes(b"A" * (10 * 1024 * 1024 + 1))
PY
status="$(curl -sS --max-time 90 -o "$TMP/error" -w '%{http_code}' -b "$TMP/sender" \
  -F "file=@$TMP/too-big.txt" "$BASE/api/transfers/$id/files")"
[[ "$status" == 413 ]] || { echo "FAIL: >10MiB TXT returned HTTP $status, expected 413" >&2; cat "$TMP/error" >&2; exit 1; }
echo 'PASS: >10 MiB file rejected (HTTP 413)'
