#!/usr/bin/env bash
set -euo pipefail

FIXTURES="${1:-}"
if [[ -z "$FIXTURES" || ! -d "$FIXTURES" ]]; then
  echo "Usage: bash scripts/tests/test_attachments.sh /path/to/sendix-test-files" >&2
  exit 2
fi
for filename in sample.pdf sample.png sample.txt oversize.pdf; do
  if [[ ! -f "$FIXTURES/$filename" ]]; then
    echo "Missing fixture: $FIXTURES/$filename" >&2
    exit 2
  fi
done

BASE="http://localhost:8080"
TMPDIR_TEST="$(mktemp -d)"
trap 'rm -rf "$TMPDIR_TEST"' EXIT
SENDER="$TMPDIR_TEST/sender.cookies"
RECEIVER="$TMPDIR_TEST/receiver.cookies"
STRANGER="$TMPDIR_TEST/stranger.cookies"

curl -fsS -c "$SENDER" -X POST "$BASE/api/sessions" > /dev/null
curl -fsS -c "$RECEIVER" -X POST "$BASE/api/sessions" > /dev/null
curl -fsS -c "$STRANGER" -X POST "$BASE/api/sessions" > /dev/null
PATTERN="$(python3 "$(dirname "$0")/pattern_fixture.py")"
TRANSFER="$(curl -fsS -b "$SENDER" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg pattern "$PATTERN" '{pattern:$pattern}')" "$BASE/api/transfers")"
ID="$(jq -r '.id' <<< "$TRANSFER")"
[[ -n "$ID" ]] || exit 1
echo "Pattern transfer: $ID"

curl -fsS -b "$RECEIVER" -H 'Content-Type: application/json' \
  -d "$(jq -n --arg pattern "$PATTERN" '{pattern:$pattern}')" \
  "$BASE/api/transfers/pair" | jq -e '.status == "WAITING_FOR_CONFIRMATION"' >/dev/null
# M19: receiver must enter sender-only two-character code.
m19_hex="$(curl -fsS -b "$SENDER" "$BASE/api/transfers/$ID" | jq -r '.code // empty')"
[[ "$m19_hex" =~ ^[0-9A-F]{2}$ ]] || { echo "FAIL: sender-only hex challenge missing" >&2; exit 1; }
curl -fsS -b "$RECEIVER" -H 'Content-Type: application/json' \
  -d "$(jq -nc --arg code "$m19_hex" '{code:$code}')" \
  "$BASE/api/transfers/$ID/verify-code" >/dev/null
curl -fsS -b "$SENDER" -X POST "$BASE/api/transfers/$ID/confirm" > /dev/null
curl -fsS -b "$RECEIVER" -X POST "$BASE/api/transfers/$ID/confirm" \
  | jq -e '.status == "TRANSFERRING"' > /dev/null

echo 'Uploading 2 text entries'
curl -fsS -b "$SENDER" -H 'Content-Type: application/json' \
  -d '{"texts":["https://example.com","Second text message"]}' \
  "$BASE/api/transfers/$ID/texts" | jq -e '.items | length == 2' >/dev/null

echo 'Uploading PDF, PNG, TXT'
for filename in sample.pdf sample.png sample.txt; do
  response="$(curl -fsS -b "$SENDER" -F "file=@$FIXTURES/$filename" \
    "$BASE/api/transfers/$ID/files")"
  itemid="$(jq -r '.id' <<< "$response")"
  [[ "$itemid" != null && -n "$itemid" ]]
  echo "$filename: $itemid"
done

echo 'Checking receiver cannot download before completion'
prestatus="$(curl -s -o /dev/null -w '%{http_code}' -b "$RECEIVER" \
  "$BASE/api/transfers/$ID/files")"
[[ "$prestatus" == 409 ]] || { echo "Expected 409, got $prestatus"; exit 1; }

echo 'Checking oversize PDF rejection'
oversize_status="$(curl -s -o "$TMPDIR_TEST/oversize-response" -w '%{http_code}' \
  -b "$SENDER" -F "file=@$FIXTURES/oversize.pdf" "$BASE/api/transfers/$ID/files")"
[[ "$oversize_status" == 413 ]] || {
  echo "Expected HTTP 413 for oversize, got $oversize_status" >&2
  cat "$TMPDIR_TEST/oversize-response"
  exit 1
}
echo 'Oversize PDF rejected: HTTP 413'

curl -fsS -b "$SENDER" -X POST "$BASE/api/transfers/$ID/complete" \
  | jq -e '.status == "AVAILABLE" and .itemCount == 5' > /dev/null

curl -fsS -b "$RECEIVER" "$BASE/api/transfers/$ID/texts" \
  | jq -e '.items | length == 2' > /dev/null

file_list="$(curl -fsS -b "$RECEIVER" "$BASE/api/transfers/$ID/files")"
jq -e 'length == 3' <<< "$file_list" > /dev/null
for filename in sample.pdf sample.png sample.txt; do
  itemid="$(jq -r --arg filename "$filename" '.[] | select(.filename == $filename) | .id' <<< "$file_list")"
  [[ -n "$itemid" ]] || { echo "File $filename not listed"; exit 1; }
  curl -fsS -b "$RECEIVER" "$BASE/api/transfers/$ID/files/$itemid" -o "$TMPDIR_TEST/$filename"
  cmp "$FIXTURES/$filename" "$TMPDIR_TEST/$filename"
  echo "Download verified: $filename"
done

stranger_status="$(curl -s -o /dev/null -w '%{http_code}' -b "$STRANGER" \
  "$BASE/api/transfers/$ID/files")"
[[ "$stranger_status" == 404 ]] || { echo "Expected stranger 404, got $stranger_status"; exit 1; }

poststatus="$(curl -s -o /dev/null -w '%{http_code}' -b "$SENDER" \
  -F "file=@$FIXTURES/sample.txt" "$BASE/api/transfers/$ID/files")"
[[ "$poststatus" == 409 ]] || { echo "Expected post-complete 409, got $poststatus"; exit 1; }

echo 'PASS: mixed package, files identical, oversize rejected, access controlled'
