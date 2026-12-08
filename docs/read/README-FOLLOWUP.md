# Sendix — focused frontend follow-up

Based on the Sendix targeted-ui archive (the user confirmed its Vite production build passes).

## Changes
- Back button uses a small chevron SVG and restrained styling.
- Incorrect pairing codes show an alert at the top of the receive screen.
- Received package panel is before Transfer Status when the transfer becomes AVAILABLE.
- Small revolving indicator after the homepage headline (honors reduced-motion preferences).
- Send/Receive icons changed to simple upload/download SVGs.
- In receive mode, topbar text says RECEIVER DEVICE rather than Connected.
- Home tagline says made by feove (EN/FR).
- Logo has a thin dark circular outline on a white background.
- Safe PNG signature preflight (before uploading text) and attachment-name error context.
- Backend handler surfaces the application-level rejection reason for application HTTP errors such as 400.

## Install
From your Sendix repository root:

```bash
unzip -o ~/Downloads/sendix-ui-followup.zip -d .
git diff --check
```

Stop and restart Spring Boot if adding `ApiRequestErrorHandler.java` (only a new Java class, no Flyway migration).
Build the frontend: `cd frontend && npm run build`.

## PNG diagnostic test
Before browser testing, start backend (with local HTTP cookie setting `SESSION_COOKIE_SECURE=false`) and run:

```bash
bash scripts/tests/test_png_upload.sh /tmp/sendix-fixtures/sample.png
```

For a failed phone PNG, open browser Developer Tools → Network → failed `POST /api/transfers/{id}/files` → Response. The backend now returns the application reason in the `error` field. Use the new error message and the offending filename to identify the root cause. No upload limits or file-signature validation were weakened.

## Review / commit
```bash
git status --short
git diff --check
git add frontend/src/App.tsx frontend/src/App.css frontend/src/api.ts frontend/src/i18n.ts backend/src/main/java/com/sendix/backend/controller/ApiRequestErrorHandler.java scripts/tests/test_png_upload.sh
# Plus any previous uncommitted milestone changes you want to keep, after reviewing them.
```
