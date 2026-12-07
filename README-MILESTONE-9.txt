SENDIX MILESTONE 9 (LOCAL DEVELOPMENT ONLY)

1. Unzip this archive from the Sendix repository root (it contains replacement
   Java files and new files). Check git diff before committing.
2. Merge CONFIGURATION.txt settings into backend/src/main/resources/application.yaml.
   Do not overwrite the existing application.yaml.
3. Add `backend/data/` to the root .gitignore.
4. Run: source scripts/env.sh && cd backend && ./mvnw clean spring-boot:run
5. Run tests from repo root: bash scripts/tests/test_attachments.sh /path/to/sendix-test-files

New behavior:
- Sender and receiver still pair and confirm as before.
- Upload texts with POST /{id}/texts, zero or one time.
- Upload PDF, PNG, or UTF-8 TXT attachments with POST /{id}/files (multipart file).
- Sender finishes with POST /{id}/complete (required for text-only AND mixed packages).
- Receiver lists files at GET /{id}/files and downloads GET /{id}/files/{itemId}.
- Receiver retrieves text via existing GET /{id}/texts after complete.
- Limits: 10 MiB/file, 20 MiB/package, max 10 files and 10 texts.
- Uploads are stored privately on the local filesystem; database stores metadata.
- Existing test_multiple_texts.sh must call /complete before retrieval.

This is a LOCAL PROTOTYPE. No public deployment until CSRF, rate limiting,
concurrent pairing handling, storage cleanup, privacy and authorization tests,
request expiry, and safer production object storage are implemented.
