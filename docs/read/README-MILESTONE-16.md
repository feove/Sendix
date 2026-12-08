# Sendix — Milestone 16: public-deployment hardening

Install on the commit currently at `7e75870` or its direct descendant. Keep `.env` private.

## Changes

- 12 uppercase hexadecimal pairing digits (48 bits from existing `SecureRandom`), with a 60-second code lifetime; starts reject 2–9-digit `SENDIX_CODE_LENGTH` configuration.
- Flyway V12 widens `transfers.pairing_code` from 8 to 12 and adds a waiting-code lookup index. Existing codes / transfer records are preserved.
- New server-side, fixed-window HTTP rate limits: per session, per TCP peer (`getRemoteAddr()`), and global, with a bounded in-memory key map and HTTP 429 + `Retry-After`.
- Browser-origin guard rejects cross-site Fetch Metadata and an Origin hostname/port different from the application Host. Curl without Origin is still supported for existing integration tests.
- Existing `HttpOnly; Secure` (on Render); `SameSite=Strict` session cookie remains unchanged.
- Limits on creating sessions/transfers and uploading requests, with same limits for malformed pairing attempts. Download limits also reduce repeated R2 egress.
- Frontend input/display updated for 12-character codes, including mobile layout.
- Production Render blueprint uses `SENDIX_CODE_LENGTH=12`, and Java max heap is limited to 50% container RAM.
- Backend caps JDBC pool at 5 and disables open-in-view and SQL printing by default.

## Install

From Sendix repo root (assuming ZIP is downloaded to `~/Downloads`):

```bash
unzip -o ~/Downloads/sendix-security-m16.zip -d .
python scripts/setup/install_security_hardening.py
git diff --check
cd backend && ./mvnw test && cd ..
cd frontend && npm ci && npm run build && cd ..
```

## Test

Start Docker Postgres and Spring Boot as usual. Ensure you've **unset** temporary expiration test settings.

```bash
source scripts/env.sh
unset DB_URL DB_USER SENDIX_RETENTION_AVAILABLE_SECONDS SENDIX_CLEANUP_INTERVAL_MS SENDIX_ORPHAN_INTERVAL_MS
export SESSION_COOKIE_SECURE=false
export SENDIX_STORAGE_MODE=local
export SENDIX_CODE_LENGTH=12
docker compose up -d
cd backend && ./mvnw spring-boot:run
```

In another terminal:

```bash
cd ~/Documents/projects/java/sendix
bash scripts/tests/test_security.sh
bash scripts/tests/test_photos.sh
```

Then rebuild and test combined Docker image:

```bash
docker build -t sendix:secure-test .
docker run --rm --network host --env-file .env -e PORT=10000 \
  -e SENDIX_CODE_LENGTH=12 -e SESSION_COOKIE_SECURE=false \
  -e SENDIX_STORAGE_MODE=local sendix:secure-test
```

Use `http://localhost:10000` to test cross-browser pairing. A new code should be 12 characters, not 2.

## Production requirements and limitations

- **Single-process only:** This fixed-window rate limiter is in-memory. If Render scales to multiple instances, use shared Redis / gateway rate limiting before enabling multiple replicas. Restarts clear counters.
- **Proxy IP:** Uses TCP remote IP rather than trusting potentially forged `X-Forwarded-For` headers. Behind a reverse proxy, several clients may share one per-peer allowance. Treat the *per-session* and *global* limits as important defenses; monitor 429s for false positives.
- **Abuse isn't solved completely:** Other resource creation and egress can still be abused. Consider a CDN/WAF, stricter quotas and external monitoring if usage grows.
- **CSRF:** Cookies already use `SameSite=Strict`; this patch also rejects explicit cross-origin browser writes. Browser requests with no Origin or Fetch Metadata header are still accepted for compatibility with CLI clients. For a stricter public threat model, add a server-issued CSRF token.
- **Credential rotation is manual:** All Neon, Docker/PostgreSQL and R2 secrets exposed previously must be rotated in their own providers. Do **not** copy `.env` into your image or commit it. Render stores values for `DB_PASSWORD`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` securely via its dashboard; `render.yaml` leaves them unset (`sync: false`).
- **Do not publish URL until tests + credentials rotation have been completed.**

## Commit

```bash
git status --short
git add backend/src/main/java/com/sendix/backend/security/ \
  backend/src/main/java/com/sendix/backend/service/TransferService.java \
  backend/src/main/java/com/sendix/backend/entity/Transfer.java \
  backend/src/main/resources/application.yaml \
  backend/src/main/resources/db/migration/V12__expand_pairing_codes.sql \
  backend/src/test/java/com/sendix/backend/security/ \
  frontend/src/App.tsx frontend/src/App.css \
  render.yaml scripts/setup/install_security_hardening.py \
  scripts/tests/test_security.sh README-MILESTONE-16.md

git diff --cached --check
git diff --cached --stat
git commit -m 'security: harden pairing and rate-limit API writes'
git push origin main
```
