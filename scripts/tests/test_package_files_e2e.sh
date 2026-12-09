#!/usr/bin/env bash
set -euo pipefail
# End-to-end package test: anonymous sessions, pair, confirm, upload text+files,
# complete, download to receiver and compare exact file bytes.
# Usage: BASE=http://localhost:8080 bash scripts/tests/test_package_files_e2e.sh [file ...]
# For production: BASE=https://sendix-svif.onrender.com bash ...
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
BASE="${BASE:-http://localhost:8080}"
pattern="$(python3 "$ROOT/scripts/tests/pattern_fixture.py")"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

if (( $# > 0 )); then
  files=("$@")
else
  files=("$ROOT/scripts/tests/fixtures/sample.jpg" "$ROOT/scripts/tests/fixtures/sample.webp")
  # Produce a valid minimal PDF and UTF-8 text without requiring external PDF software.
  python - "$TMP/fixture.pdf" <<'PY'
import sys
from pathlib import Path
stream = b"BT /F1 12 Tf 72 700 Td (Sendix transfer test) Tj ET"
objs = [
    b"<< /Type /Catalog /Pages 2 0 R >>",
    b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
    b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
]
out = bytearray(b"%PDF-1.4\n"); offsets = [0]
for i, obj in enumerate(objs, 1):
    offsets.append(len(out))
    out += f"{i} 0 obj\n".encode() + obj + b"\nendobj\n"
xref = len(out)
out += f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode()
for offset in offsets[1:]:
    out += f"{offset:010d} 00000 n \n".encode()
out += f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
Path(sys.argv[1]).write_bytes(out)
PY
  printf 'Sendix UTF-8 test: café 你好\n' > "$TMP/fixture.txt"
  files+=("$TMP/fixture.pdf" "$TMP/fixture.txt")
fi
if (( ${#files[@]} < 1 || ${#files[@]} > 10 )); then echo 'Provide 1-10 files' >&2; exit 2; fi
for file in "${files[@]}"; do
  [[ -f "$file" ]] || { echo "Missing file: $file" >&2; exit 2; }
done

# Wake Render Free BEFORE creating sessions (cold starts may exceed 45s).
if [[ "$BASE" == https://*.onrender.com* ]]; then
  echo 'Checking Render readiness...'
  status="$(curl -sS --max-time 135 -o /dev/null -w '%{http_code}' "$BASE/api/sessions/me")" || {
    echo 'FAIL: Render not ready within 135 seconds' >&2; exit 1;
  }
  [[ "$status" == 401 || "$status" == 200 ]] || {
    echo "FAIL: Render readiness HTTP $status" >&2; exit 1;
  }
fi

curl -fsS --max-time 90 -c "$TMP/sender.cookies" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS --max-time 90 -c "$TMP/receiver.cookies" -X POST "$BASE/api/sessions" >/dev/null
transfer="$(curl -fsS --max-time 90 -b "$TMP/sender.cookies" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg p "$pattern" '{pattern:$p}')" "$BASE/api/transfers")"
id="$(jq -r '.id' <<<"$transfer")"
[[ -n "$id" && "$id" != null ]] || { echo 'FAIL: no transfer ID' >&2; exit 1; }
[[ "$(jq -r '.code // empty' <<<"$transfer")" == '' ]] || { echo 'FAIL: secret leaked' >&2; exit 1; }
echo 'PASS: created hidden-pattern transfer'

curl -fsS --max-time 90 -b "$TMP/receiver.cookies" \
  -H 'Content-Type: application/json' \
  -d "$(jq -n --arg pattern "$pattern" '{pattern:$pattern}')" \
  "$BASE/api/transfers/pair" | jq -e '.status == "WAITING_FOR_CONFIRMATION"' >/dev/null
# M19: receiver must enter sender-only two-character code.
m19_hex="$(curl -fsS -b "$TMP/sender.cookies" "$BASE/api/transfers/$id" | jq -r '.code // empty')"
[[ "$m19_hex" =~ ^[0-9A-F]{2}$ ]] || { echo "FAIL: sender-only hex challenge missing" >&2; exit 1; }
curl -fsS -b "$TMP/receiver.cookies" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg code "$m19_hex" '{code:$code}')" \
  "$BASE/api/transfers/$id/verify-code" >/dev/null
curl -fsS --max-time 90 -b "$TMP/sender.cookies" -X POST "$BASE/api/transfers/$id/confirm" >/dev/null
curl -fsS --max-time 90 -b "$TMP/receiver.cookies" -X POST "$BASE/api/transfers/$id/confirm" \
  | jq -e '.status == "TRANSFERRING"' >/dev/null
echo 'PASS: paired and confirmed sender + receiver'

curl -fsS --max-time 90 -b "$TMP/sender.cookies" \
  -H 'Content-Type: application/json' -d '{"texts":["Sendix text+file smoke test"]}' \
  "$BASE/api/transfers/$id/texts" >/dev/null
echo 'PASS: text upload'

for file in "${files[@]}"; do
  name="$(basename "$file")"
  status="$(curl -sS --max-time 90 -b "$TMP/sender.cookies" -F "file=@$file" \
    -o "$TMP/upload-response" -w '%{http_code}' "$BASE/api/transfers/$id/files")"
  if [[ ! "$status" =~ ^2[0-9][0-9]$ ]]; then
    echo "FAIL: upload $name: HTTP $status" >&2
    cat "$TMP/upload-response" >&2
    echo >&2
    exit 1
  fi
  jq -e --arg n "$name" '.filename == $n' "$TMP/upload-response" >/dev/null
  echo "PASS: uploaded $name"
done

curl -fsS --max-time 90 -b "$TMP/sender.cookies" -X POST "$BASE/api/transfers/$id/complete" \
  | jq -e --argjson count "$((${#files[@]} + 1))" '.status == "AVAILABLE" and .itemCount == $count' >/dev/null
items="$(curl -fsS --max-time 90 -b "$TMP/receiver.cookies" "$BASE/api/transfers/$id/files")"
[[ "$(jq length <<<"$items")" == "${#files[@]}" ]] || { echo 'FAIL: wrong attachment count' >&2; exit 1; }
for file in "${files[@]}"; do
  name="$(basename "$file")"
  itemid="$(jq -r --arg name "$name" '.[] | select(.filename == $name) | .id' <<<"$items" | head -n 1)"
  [[ -n "$itemid" && "$itemid" != null ]] || { echo "FAIL: missing $name" >&2; exit 1; }
  curl -fsS --max-time 90 -b "$TMP/receiver.cookies" \
    "$BASE/api/transfers/$id/files/$itemid" -o "$TMP/retrieved-$itemid"
  cmp "$file" "$TMP/retrieved-$itemid" || { echo "FAIL: bytes differ $name" >&2; exit 1; }
  echo "PASS: downloaded and byte-compared $name"
done
echo "PASS: end-to-end text + ${#files[@]} attachments on $BASE"
