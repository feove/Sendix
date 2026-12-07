
#!/usr/bin/env bash
set -euo pipefail

cd ~/Documents/projects/java/sendix
BASE="http://localhost:8080"

# Two independent sessions
curl -fsS -c /tmp/sendix-sender.txt \
    -X POST "$BASE/api/sessions" > /dev/null

curl -fsS -c /tmp/sendix-receiver.txt \
    -X POST "$BASE/api/sessions" > /dev/null

# Create a transfer
TRANSFER=$(curl -fsS -b /tmp/sendix-sender.txt \
    -X POST "$BASE/api/transfers")

ID=$(jq -r '.id' <<< "$TRANSFER")
CODE=$(jq -r '.code' <<< "$TRANSFER")

echo "Transfer: $ID | Code: $CODE"

# Pair
curl -fsS -b /tmp/sendix-receiver.txt \
    -H "Content-Type: application/json" \
    -d "$(jq -n --arg code "$CODE" '{code: $code}')" \
    "$BASE/api/transfers/pair" > /dev/null

# Both confirm
curl -fsS -b /tmp/sendix-sender.txt \
    -X POST "$BASE/api/transfers/$ID/confirm" > /dev/null

curl -fsS -b /tmp/sendix-receiver.txt \
    -X POST "$BASE/api/transfers/$ID/confirm" > /dev/null

# Prepare the package
PACKAGE=$(jq -n '{texts: [
    "https://youtube.com/watch?v=example123",
    "Meeting tomorrow at 14:00",
    "https://github.com/feove"
]}')

# Sender uploads
echo "=== SENDER UPLOAD ==="
curl -fsS -b /tmp/sendix-sender.txt \
    -H "Content-Type: application/json" \
    -d "$PACKAGE" \
    "$BASE/api/transfers/$ID/texts" | jq

# Receiver retrieves
echo "=== RECEIVER DOWNLOAD ==="
RECEIVED=$(curl -fsS -b /tmp/sendix-receiver.txt \
    "$BASE/api/transfers/$ID/texts")

echo "$RECEIVED" | jq

# Verify content, independent of database item IDs
diff -u \
    <(jq -c '.texts' <<< "$PACKAGE") \
    <(jq -c '[.items[].text]' <<< "$RECEIVED")

echo "Package contents match!"

# Verify status
curl -fsS -b /tmp/sendix-sender.txt \
    "$BASE/api/transfers/$ID" |
    jq -e '.status == "AVAILABLE"'
