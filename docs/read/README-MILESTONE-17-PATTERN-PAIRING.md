# Sendix M17 v2 — Pattern-based pairing (installer repair)

## What changed

The sender **draws** a pattern on a 3×3 dot grid (6–9 different dots, at least two direction changes), then presses **OK** to start a 60-second receiver window (or **Reset** to redraw). The receiver **reproduces** it by dragging a finger, mouse or stylus over the same grid. Keyboard users can also select the numbered dots in order. Once the pattern matches, the existing two-device confirmation, attachment upload and download workflow is unchanged.

Cells are numbered in row-major order (`0=A1`, `1=B1`, `2=C1`, `3=A2`, ... `8=C3`). The HTTP body uses an **ordered path**, e.g. `0-3-6-4-2-5-8`. The grid automatically includes an unused midpoint if a gesture crosses it; the Java validator independently enforces this. A dot cannot be reused. Patterns that are too short, too simple, malformed or use repeated/missing midpoint dots are rejected.

Endpoints:

```http
POST /api/transfers
Content-Type: application/json

{"pattern":"0-3-6-4-2-5-8"}
```

The create response contains transfer ID, status, expiration and confirmation flags, **but no raw pattern or fingerprint**. The receiver posts the same body to `POST /api/transfers/pair`. After successful pairing, both users must confirm before transfer.

## Storage, security and limitations

* V13 widens the existing `transfers.pairing_code` column from VARCHAR(12) to VARCHAR(64). It is a **legacy database column name**; its content is now an HMAC-SHA256 fingerprint, never the raw pattern. Flyway preserves existing data. Existing waiting code-based transfers cannot pair after switching to M17; they expire normally after 60 seconds.
* A stable secret named `SENDIX_PATTERN_SECRET` is recommended on Render; generate privately with `openssl rand -hex 32`, save as a Render **Environment Variable**, never commit, print or paste it into chat. At least 16 bytes required. Without it, a 32-byte ephemeral key is generated per JVM instance, sufficient for local development only; pending pattern matches will stop working after a JVM restart.
* Only one waiting transfer can use a particular pattern at a time. A collision returns HTTP 409; draw another pattern.
* The rate limiter allows **4 attempts per anonymous session per minute**, with further remote/global request caps. The pairing transaction locks the row before claiming, preventing competing receivers from pairing simultaneously. Each transfer expires after one minute without pairing. The existing confirmation step stays mandatory.
* A 3×3 pattern is **weaker than a randomly chosen 12-character hexadecimal code**, especially because people choose predictable gestures. This is a convenience-based pairing method, not strong identity authentication or encryption. Do not share sensitive data with unknown devices; verify the peer before confirming.
* Existing completed package access does not change. An old browser tab still running pre-M17 JS cannot create or pair new transfers; reload both devices after deployment.

## Install (in repo root)

```bash
unzip -o ~/Downloads/sendix-pattern-m17-v2.zip -d .
python3 scripts/setup/install_pattern_pairing.py
bash scripts/tests/test_pattern_installation.sh
git diff --check
```

The v2 installer replaces the old transfer-service constructor regardless of how M16 added its dev-only guards, and preserves the nullable `code` response field for compatibility. It checks all required anchors before writing changes. It does not inspect `.env` and does not touch R2/Neon credentials. Run it **once** on the unchanged code-based source. The previous M17 attempt stopped before editing source files; running v2 after that failure is expected.

## Local tests

Stop the backend, then start with normal local storage and cookies. `SENDIX_CODE_LENGTH` and the `dev` profile no longer affect pairing.

```bash
cd ~/Documents/projects/java/sendix
source scripts/env.sh
unset DB_URL DB_USER SENDIX_CODE_LENGTH
export SESSION_COOKIE_SECURE=false SENDIX_STORAGE_MODE=local
# Optional: unset SPRING_PROFILES_ACTIVE
unset SPRING_PROFILES_ACTIVE
docker compose up -d
cd backend
./mvnw clean test
./mvnw spring-boot:run
```

Restart Vite in a second terminal:

```bash
cd ~/Documents/projects/java/sendix/frontend
npm run build
npm run dev -- --host 0.0.0.0
```

Third terminal (scripts use **fresh random patterns**; none of the strings are printed):

```bash
cd ~/Documents/projects/java/sendix
bash scripts/tests/test_pattern_installation.sh
bash scripts/tests/test_pattern_pairing.sh
bash scripts/tests/test_security.sh
bash scripts/tests/test_vite_proxy.sh
bash scripts/tests/test_package_files_e2e.sh
bash scripts/tests/test_upload_rejections.sh
bash scripts/tests/test_photos.sh

docker build -t sendix:pattern-m17 .
```

Finally draw a pattern on the laptop, reproduce it on your phone, confirm from both devices, and transfer a test PDF. Test the grid in both dark/light themes.

## Production rollout

1. In Render → **Environment**, add `SENDIX_PATTERN_SECRET` set to the private output of `openssl rand -hex 32`. Do not paste the secret into chat. Retain `SENDIX_STORAGE_MODE=r2` and `SESSION_COOKIE_SECURE=true`; `SENDIX_CODE_LENGTH` becomes obsolete.
2. Review the changed files and run Java, Vite, Docker and local end-to-end tests.
3. Commit/push to `main`, deploy. The V13 Flyway migration should succeed and the service should become Live. Reopen the website on both devices (avoid stale browser tabs).
4. Run:

```bash
BASE=https://sendix-svif.onrender.com bash scripts/tests/test_pattern_pairing.sh
BASE=https://sendix-svif.onrender.com bash scripts/tests/test_package_files_e2e.sh
```

5. Test a real transfer to your phone. If anything fails, share error messages only (no secrets), and do not change R2/Neon settings unless those services show their own errors.

**Rollback note:** Flyway's schema-history version is advanced to V13 after deployment. If rolling the application binary back, keep the V13 migration available in the older checkout or use a forward fix; do not manually delete Flyway history or database data.

## Repair note for M17 v1 failure

The v1 installer raised `expected one pattern in TransferService.java` and made no
Java/UI source edits. The new pattern files were extracted but not referenced.
A successful Docker build therefore still contained the old code-based interface.
Apply v2 and confirm `test_pattern_installation.sh` passes before restarting
Spring Boot and Vite. Do not commit/deploy an incompletely installed patch.

The sender grid has **Reset** and **OK** buttons in the pattern panel. Pressing
**OK** creates the 60-second pairing window. The receiver redraws the pattern
and presses **OK**, after which both devices confirm as before.
