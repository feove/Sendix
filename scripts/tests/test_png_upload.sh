#!/usr/bin/env bash
set -euo pipefail
BASE="${BASE:-http://localhost:8080}"
PNG="${1:-/tmp/sendix-fixtures/sample.png}"
[[ -f "$PNG" ]] || { echo "PNG not found: $PNG" >&2; exit 2; }
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
curl -fsS -c "$temp/sender" -X POST "$BASE/api/sessions" >/dev/null
curl -fsS -c "$temp/receiver" -X POST "$BASE/api/sessions" >/dev/null
transfer="$(curl -fsS -b "$temp/sender" -X POST "$BASE/api/transfers")"
id="$(jq -r .id <<<"$transfer")"; code="$(jq -r .code <<<"$transfer")"
echo "Transfer: $id (code $code)"
curl -fsS -b "$temp/receiver" -H 'Content-Type: application/json' \
  -d "$(jq -n --arg code "$code" '{code:$code}')" "$BASE/api/transfers/pair" >/dev/null
curl -fsS -b "$temp/sender" -X POST "$BASE/api/transfers/$id/confirm" >/dev/null
curl -fsS -b "$temp/receiver" -X POST "$BASE/api/transfers/$id/confirm" >/dev/null
echo 'Uploading a real PNG...'
response="$(curl -sS -w '\n%{http_code}' -b "$temp/sender" \
  -F "file=@$PNG;filename=real.png;type=image/png" "$BASE/api/transfers/$id/files")"
status="${response##*$'\n'}"
content="${response%$'\n'*}"
if [[ "$status" != 201 ]]; then
  echo "PNG upload refused with HTTP $status:"; echo "$content"; exit 1
fi
echo "$content" | jq .
echo 'PASS: valid PNG accepted'
printf 'This is not a PNG file.\n' > "$temp/fake.png"
response="$(curl -sS -w '\n%{http_code}' -b "$temp/sender" \
  -F "file=@$temp/fake.png;filename=fake.png;type=image/png" "$BASE/api/transfers/$id/files")"
status="${response##*$'\n'}"; content="${response%$'\n'*}"
echo "Malformed PNG: HTTP $status $content"
[[ "$status" == 400 ]] || { echo "FAIL: fake PNG not rejected with HTTP 400" >&2; exit 1; }
echo 'PASS: fake PNG rejected with an explanatory reason'
