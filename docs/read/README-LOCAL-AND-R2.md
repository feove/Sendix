# Sendix — local Vite proxy fix, development pairing codes, R2 diagnostics

This patch was built against the source structure of Milestones 14/16. It does **not** read `.env`, change `render.yaml`, or include any credentials. Inspect all changed files before committing. It deliberately keeps existing CSRF/origin protections rather than disabling them in development.

## Stage A — Fix LOCAL first

From repo root:

```bash
unzip -o ~/Downloads/sendix-dev-prod-fixes.zip -d .
python scripts/setup/fix_local_dev.py
git diff --check
```

**What changes?**

- `frontend/vite.config.ts`: `changeOrigin: true` → `false`. The proxy now forwards the browser-facing `Host`, so the backend origin check sees `http://localhost:5173` as both Origin and Host.
- `TransferService`: a 2-hex-character code is allowed only when the Spring `dev` profile is active **and** `sendix.cookie.secure` is false. Default/production remains 12 hexadecimal characters; all other lengths except 10–12 are invalid in production.
- `frontend/src/App.tsx`: a 2-character placeholder in Vite dev mode; max length still permits 12 for other workflows.
- `scripts/tests/test_security.sh`: can run both 2- and 12-character code tests.
- New Java origin-guard tests and new end-to-end shell tests.

**Backend terminal (LOCAL, explicitly use 2-character codes):**

```bash
cd ~/Documents/projects/java/sendix
source scripts/env.sh
unset DB_URL DB_USER SENDIX_RETENTION_AVAILABLE_SECONDS SENDIX_CLEANUP_INTERVAL_MS SENDIX_ORPHAN_INTERVAL_MS
export SPRING_PROFILES_ACTIVE=dev
export SENDIX_CODE_LENGTH=2
export SESSION_COOKIE_SECURE=false
export SENDIX_STORAGE_MODE=local
docker compose up -d
cd backend
./mvnw clean spring-boot:run
```

**Frontend terminal:**

```bash
cd ~/Documents/projects/java/sendix/frontend
npm run dev -- --host 0.0.0.0
```

Restart Vite after changing its proxy configuration.

**Tests terminal:**

```bash
cd ~/Documents/projects/java/sendix
bash scripts/tests/test_vite_proxy.sh
EXPECTED_CODE_LENGTH=2 bash scripts/tests/test_security.sh
EXPECTED_CODE_LENGTH=2 bash scripts/tests/test_package_files_e2e.sh
# Optionally test an actual JPEG/PDF (never send private files to production during diagnosis):
EXPECTED_CODE_LENGTH=2 bash scripts/tests/test_package_files_e2e.sh /path/to/photo.JPG
bash scripts/tests/test_upload_rejections.sh
cd backend && ./mvnw test
```

`test_package_files_e2e.sh` runs the full package flow, including a text item and file upload/download with byte-for-byte comparison. With no explicit arguments it tests the repository's JPG and WebP fixtures plus an automatically generated PDF and TXT.

`test_upload_rejections.sh` intentionally sends a 10 MiB+1 byte text file and a malformed PDF. Run **locally only**. The test should see HTTP 400 and HTTP 413; if not, record the returned status to investigate error mapping.

If the two-digit dev mode does not start, confirm `SPRING_PROFILES_ACTIVE=dev`, `SENDIX_CODE_LENGTH=2`, `SESSION_COOKIE_SECURE=false` are set **in the backend terminal**. Production must never use these development settings.

## Stage B — R2 upload failure diagnosis, locally first

On Render, text transfer works but file upload gives HTTP 500. This is *not* caused by the Vite proxy; the file storage layer wraps an `IOException` as `Could not store attachment`. The older R2 orphan-sweep stack trace suggests a cloud S3 operation failure, but the exact cause (credentials, endpoint, permissions or networking) requires the **first exception/error code**.

Apply safe server-side logging:

```bash
cd ~/Documents/projects/java/sendix
python scripts/setup/add_r2_diagnostics.py
cd backend && ./mvnw test
```

This adds log lines such as `R2 upload failed: S3 HTTP 403, code=AccessDenied, requestId=...` without logging passwords/access keys, while retaining the generic HTTP 500 message for clients.

**LOCAL R2 test, with local PostgreSQL:** stop backend, then:

```bash
cd ~/Documents/projects/java/sendix
source scripts/env.sh
unset DB_URL DB_USER
export SPRING_PROFILES_ACTIVE=dev
export SENDIX_CODE_LENGTH=2
export SESSION_COOKIE_SECURE=false
export SENDIX_STORAGE_MODE=r2
cd backend && ./mvnw spring-boot:run
```

In another terminal:

```bash
cd ~/Documents/projects/java/sendix
EXPECTED_CODE_LENGTH=2 bash scripts/tests/test_package_files_e2e.sh
```

If this passes, current local R2 credentials/endpoint are usable. If Render still fails, verify Render's `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET=sendix-uploads`, and the **EU-jurisdiction** `R2_ENDPOINT`. Credentials in Render are entered separately from your local `.env`; they can be stale even when local tests work.

The Render S3 credentials must be the **R2 Access Key ID** and **R2 Secret Access Key** from the same token, with Object Read & Write permission for `sendix-uploads` (not the Cloudflare dashboard API token string). Rotate the previously exposed values, and keep them private.

The relevant error codes often mean:

| Server log | Likely issue |
|---|---|
| S3 HTTP 403 / `AccessDenied` | Insufficient R2 permissions, wrong/expired credentials |
| `SignatureDoesNotMatch` | Wrong secret or endpoint/signature mismatch |
| `NoSuchBucket` | Wrong bucket or missing `.eu.` jurisdiction endpoint |
| `SdkClientException` | DNS, networking, TLS or transport issue |
| HTTP 429/500 from R2 | Service-side rate limiting or transient failure |

After a commit/deploy with diagnostics, find **`R2 upload failed:`** or **`R2 orphan sweep failed:`** in Render Logs. Share just those error lines; **never** share environment variables or full connection strings.

**Test public Sendix with disposable files only**:

```bash
BASE=https://sendix-svif.onrender.com EXPECTED_CODE_LENGTH=12 \
  bash scripts/tests/test_package_files_e2e.sh
```

If the R2 upload still fails, this test prints the failing HTTP status and sanitized application error response. Check the corresponding Render log around the timestamp.

## Stage C — Verify production safety and commit

The default/backend production code length must remain 12; no Render environment change is needed. **Never** put `SPRING_PROFILES_ACTIVE=dev` or `SENDIX_CODE_LENGTH=2` in Render.

```bash
cd ~/Documents/projects/java/sendix
# Optional: verify production build (does not use dev profile)
docker build -t sendix:test-fix .
git diff --check
git status --short
# stage only intended changes
git add frontend/vite.config.ts frontend/src/App.tsx \
  backend/src/main/java/com/sendix/backend/service/TransferService.java \
  backend/src/main/java/com/sendix/backend/service/storage/R2StorageBackend.java \
  backend/src/test/java/com/sendix/backend/security/ApiRequestGuardFilterTests.java \
  scripts/setup/fix_local_dev.py scripts/setup/add_r2_diagnostics.py \
  scripts/tests/test_security.sh scripts/tests/test_vite_proxy.sh \
  scripts/tests/test_package_files_e2e.sh scripts/tests/test_upload_rejections.sh \
  README-LOCAL-AND-R2.md

git diff --cached --check
git diff --cached --stat
git commit -m 'fix(dev): preserve Vite origin and diagnose R2 failures'
git push origin main
```

The `render.yaml` in this project has disabled automatic deploy, so after the push redeploy the latest GitHub commit manually in Render if you want these server-side R2 logs in production. Do not run destructive Docker commands such as `docker compose down -v`.

## Known limitations

- Two-digit codes are deliberately weak and may collide; they are **local-development only**.
- Shell tests without an `Origin` header don't catch browser proxy regressions; the separate `test_vite_proxy.sh` does.
- Passing a local R2 test does not prove the Render environment uses the same credential values. A production log with an S3 error code is still necessary for a definitive diagnosis.
- R2 is private, and all files still pass through the backend's authorized file endpoints. Do not add a public R2 bucket URL or browser-to-bucket bypass to work around errors.
