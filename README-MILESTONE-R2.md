# Sendix Milestone 14 — Cloudflare R2 storage

## Changes

- `FileStorageService` retains its public API used by TransferService and ExpirationCleanupService.
- `LocalStorageBackend` preserves the existing filesystem behavior.
- `R2StorageBackend` uses Cloudflare R2 through AWS SDK for Java v2's S3-compatible API, with R2-compatible non-chunked requests and optional CRC32 disabled.
- `sendix.storage.mode` selects `local` by default; set `SENDIX_STORAGE_MODE=r2` explicitly for R2.
- Existing database `storage_key` values stay UUIDs; objects live at `sendix/<uuid>` in the private bucket.
- Orphan sweep lists only the `sendix/` prefix and only deletes UUID-named objects older than the grace period.
- No new Flyway migration and no frontend changes.

## Install

From Sendix repository root:

```bash
unzip -o ~/Downloads/sendix-r2-milestone.zip -d .
python scripts/setup/install_r2_config.py

git diff --check
cd backend
./mvnw -DskipTests package
```

**Never paste any access keys into terminal output or chat.** The R2 access key and Neon password shared earlier must be rotated before testing. The `.env` file must remain gitignored.

## Test 1: Local mode regression (no cloud changes)

Terminal A:

```bash
cd ~/Documents/projects/java/sendix
source scripts/env.sh
export SESSION_COOKIE_SECURE=false
unset SENDIX_STORAGE_MODE
docker compose up -d
cd backend
./mvnw spring-boot:run
```

Terminal B:

```bash
cd ~/Documents/projects/java/sendix
bash scripts/tests/test_photos.sh
```

Expect `PASS: JPEG + WebP upload...` and local files under `backend/data/uploads/`.

## Test 2: Cloudflare R2 (still using LOCAL Docker PostgreSQL)

Stop the backend with Ctrl+C. In the same backend terminal:

```bash
cd ~/Documents/projects/java/sendix
set -a
source .env
set +a
export SENDIX_STORAGE_MODE=r2
export SESSION_COOKIE_SECURE=false
cd backend
./mvnw spring-boot:run
```

Then, in a separate terminal:

```bash
cd ~/Documents/projects/java/sendix
bash scripts/tests/test_photos.sh
```

Expected: two files upload and download identically; you can also see objects under `sendix/` in your *private* Cloudflare R2 bucket. No files for that test are written to `backend/data/uploads/`.

### Test 3: R2 expiration and cleanup (TEST-ONLY, intentionally 15 seconds)

Stop the R2 backend, then start it with these extra variables (in the terminal after loading `.env`):

```bash
export SENDIX_STORAGE_MODE=r2
export SENDIX_RETENTION_AVAILABLE_SECONDS=15
export SENDIX_CLEANUP_INTERVAL_MS=2000
export SENDIX_ORPHAN_INTERVAL_MS=5000
cd backend
./mvnw spring-boot:run
```

From another terminal:

```bash
cd ~/Documents/projects/java/sendix
bash scripts/tests/test_r2_expiration.sh /tmp/sendix-fixtures/sample.png
```

Test prints the exact R2 object name. The script verifies that the file was available, then expires and its database records are removed; **you must verify that the corresponding object disappeared in Cloudflare R2**, because the script does not use cloud admin credentials. Cleanup may have a few seconds of scheduling jitter.

Return to normal after testing:

```bash
unset SENDIX_RETENTION_AVAILABLE_SECONDS SENDIX_CLEANUP_INTERVAL_MS SENDIX_ORPHAN_INTERVAL_MS SENDIX_STORAGE_MODE
```

Restart Spring Boot normally; your local storage is the default again. Note: when you switch storage modes, old files stay in their original backend. Only use this switch on disposable test transfers. A deployed environment should use one consistent storage mode for its lifetime.

## Security and known limitations

- The bucket must remain private; all reads and writes go through the existing authorized Spring Boot endpoints.
- Credentials are injected through environment variables on the backend only, never the frontend.
- An R2 upload might succeed before a DB transaction rolls back, leaving an orphan; the existing scheduled sweep handles UUID objects older than 10 minutes.
- `read()` downloads small files into RAM (max 10 MiB each); this matches current app limits but isn't intended for large files.
- R2 EU-jurisdiction endpoints must be used exactly as issued by Cloudflare.
- This milestone does **not** make public deployment safe: two-character pairing codes, rate limits, CSRF protection and HTTPS/production configuration must still be addressed.
