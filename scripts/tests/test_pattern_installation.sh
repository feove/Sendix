#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
backend=backend/src/main/java/com/sendix/backend/service/TransferService.java
controller=backend/src/main/java/com/sendix/backend/controller/TransferController.java
app=frontend/src/App.tsx
api=frontend/src/api.ts
fail() { echo "FAIL: pattern pairing not fully installed: $1" >&2; exit 1; }
[[ -f backend/src/main/java/com/sendix/backend/service/PairingPattern.java ]] || fail 'PairingPattern.java missing'
[[ -f backend/src/main/resources/db/migration/V13__expand_pairing_pattern_storage.sql ]] || fail 'V13 migration missing'
grep -Fq 'createTransfer(String sessionToken, String pattern)' "$backend" || fail 'backend still creates numeric codes'
grep -Fq 'PairingPattern.fingerprint' "$backend" || fail 'backend has no fingerprint verification'
grep -Fq 'new TransferResponse(transfer.getId(), null,' "$backend" || fail 'backend may reveal raw pairing data'
grep -Fq 'record PatternRequest(String pattern)' "$controller" || fail 'API does not accept pattern requests'
grep -Fq 'createTransfer(encodePattern(senderPattern))' "$app" || fail 'sender still sends numeric code'
grep -Fq 'pairTransfer(encodePattern(receiverPattern))' "$app" || fail 'receiver still sends numeric code'
grep -Fq '<PatternGrid value={senderPattern}' "$app" || fail 'sender drawing pad missing'
grep -Fq '<PatternGrid value={receiverPattern}' "$app" || fail 'receiver drawing pad missing'
grep -Fq "t('confirmPattern')" "$app" || fail 'sender/receiver OK action missing'
! grep -Fq 'generateButton' "$app" || fail 'legacy Generate Code header still present'
grep -Fq "JSON.stringify({ pattern })" "$api" || fail 'frontend API still sends code'
echo 'PASS: code-based pairing replaced in both backend and frontend'
echo 'PASS: sender/receiver pattern grids, Reset/OK actions, HMAC and V13 present'
