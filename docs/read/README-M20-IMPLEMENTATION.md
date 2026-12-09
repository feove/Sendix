# M20 — Multilingual UI and two-step send flow

## Scope

- Adds **Prepare your package → Verify the connection** to the sender, preserving selected `File` references, text, code snippets, and titles while moving between stages. Files are never uploaded during Prepare.
- Uses the existing M19 pattern, hex-code and 8-second review backend protocol **unchanged**.
- Adds Simplified Chinese (`zh-CN`) and a real three-option language selector; localizes code editor/preview controls.
- Improves received code file headers and clipboard icons; preserves safe React text-based syntax highlighting.
- Adds an animated submit control with a reduced-motion fallback; the upload API determines success/failure, never the animation.
- Replaces GitHub README screenshots with supplied home/editor/pattern images, and uses the exact circular Sendix logo badge.

## Installation

From the local repository, before committing or pushing M20:

```bash
unzip -o ~/Downloads/sendix-m20.zip -d .
python3 scripts/setup/install_m20.py
bash scripts/tests/test_m20_source.sh
git diff --check
```

The installer checks its source anchors before writing and does not modify backend files, Flyway migrations, Render environment variables, Neon, or R2. If it reports an unmatched anchor, **do not push**; use the mismatch to update the patch against your exact source.

## Build and run

```bash
source scripts/env.sh
docker compose up -d
(cd backend && ./mvnw test)
(cd frontend && npm run build)
docker build -t sendix:m20 .
```

Start Spring Boot with `cd backend && ./mvnw spring-boot:run` and Vite in another terminal with `cd frontend && npm run dev -- --host 0.0.0.0`.

Before running API E2E tests, confirm the server responds:

```bash
curl --max-time 3 -o /dev/null -s -w '%{http_code}\n' http://127.0.0.1:8080/api/sessions/me
```

A `401` is acceptable for an unauthenticated request; `000` means it isn't reachable. With the backend running:

```bash
timeout 90s bash scripts/tests/test_pattern_pairing.sh
timeout 120s bash scripts/tests/test_package_files_e2e.sh
timeout 90s bash scripts/tests/test_upload_rejections.sh
```

## Manual acceptance checklist

1. Select **Send** and verify the first page is **Prepare your package**, not the pattern grid. Confirm Continue is disabled for an empty package.
2. Add a text entry, a Python snippet with a title, and a JPEG. Continue. Verify the pattern appears and no data has been uploaded yet.
3. Click **Edit package**, confirm texts, snippet title and image remain, then continue again.
4. Reproduce the pattern on a second device and enter the sender's **two-digit hex code**. Verify review/auto-confirm still works and Pause remains available.
5. Click **Finish & Send**; observe the bubble/arrow animation and genuine progress. On failure the real error should remain visible; no false success state.
6. On the receiver, verify snippet file name and language tag, copy exact whitespace with the icon, and download the JPEG; compare SHA-256 hashes.
7. Switch to English, French and 简体中文 while editing. Verify Chinese layout at 360px and 390px mobile widths and dark mode.
8. Test reduced-motion OS preference: no nonessential bubble/arrow animation.
9. Verify README images and circular logo on GitHub after push.

## Release rules

Do not push M20 until the final frontend build, backend tests and local two-device flow pass. Stage only `frontend/src/App.tsx`, `frontend/src/App.css`, `frontend/src/i18n.ts`, `frontend/src/CodeSnippet.tsx`, the new README/assets/docs, and the installer/test files. Do not commit credentials, `.env`, caches, or unrelated Neon CLI files.
