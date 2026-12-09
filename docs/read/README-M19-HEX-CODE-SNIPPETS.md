# M19 — Pattern + short hex check + code snippets

## Protocol

1. Sender drafts package, chooses a 6–9-dot pattern, and presses OK. Sender stays on that pattern for 60 seconds.
2. Receiver draws the pattern, which turns green for 1 second if correct.
3. Server generates a *sender-only* two-character hexadecimal code (`00`–`FF`) deterministically via HMAC-SHA256 over the transfer ID using `SENDIX_PATTERN_SECRET`. This value is never stored raw. A **new 60-second timer** starts when the pattern is matched.
4. Receiver types the code. The backend verifies it using a timing-safe comparison and rejects confirmation before verification. Four verification attempts/minute/session are permitted by the filter (per-IP limits also apply).
5. The existing device review, 8-second auto-confirm, and Pause button follow. Only after both devices confirm can the sender upload.

**Security caveat:** a two-character hexadecimal code provides only 8 bits of entropy. It helps prevent mistaken pairing; do not market it as strong authentication or encryption. Browser device data is self-reported.

## Files and schema

- Flyway V14 adds `verification_code_verified`, `CODE` items, code language/title columns and constraints.
- The sender can add up to 10 source-code snippets alongside up to 10 text entries and 10 files. Snippets have a language and optional title; default title is `language-script-N`.
- Syntax coloring, line numbers, code-copy, and the live preview are all rendered as escaped React text nodes (no `dangerouslySetInnerHTML`). No code is executed.
- The 20-MiB package limit also includes UTF-8 snippet content.
- Images are decoded in the browser before the first upload (without modifying bytes). Backend format validation remains authoritative.

## Test / deploy

```bash
python3 scripts/setup/install_m19.py
bash scripts/tests/test_m19_source.sh
git diff --check
(cd backend && ./mvnw test)
(cd frontend && npm run build)
docker build -t sendix:m19 .
# Backend and local PostgreSQL must be running:
BASE=http://localhost:8080 bash scripts/tests/test_pattern_pairing.sh
BASE=http://localhost:8080 bash scripts/tests/test_package_files_e2e.sh
```

Then test original Panasonic JPEGs plus sending/receiving snippets from two devices. **Don't deploy before local tests pass.** The server and frontend API must be deployed together. No changes to `SENDIX_PATTERN_SECRET` are required; keep the existing value. Don't commit the environment file.

The old M18 protocol cannot pair against M19 until both sides refresh. A pending M18 transfer won't magically gain a code; completed transfers are not removed.
