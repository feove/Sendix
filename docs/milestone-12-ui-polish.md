# Sendix — Milestone 12 UI polish + photo support

This update builds on Milestone 12. It keeps the existing anonymous-session and transfer APIs.

## Changes

- Light/dark theme toggle, persisted locally per browser.
- EN/FR language toggle, persisted locally per browser.
- New Sendix logo on home page, header and favicon.
- Centered, larger SEND / RECEIVE choice buttons; introductory sentence moved underneath.
- Pairing code displayed first, ahead of device-information cards.
- When a pairing code expires, **Generate a new code** creates a fresh transfer ID without clearing the local draft/selected files. The old unused transfer is deleted by the existing cleanup policy.
- After successful sending, **Send again** reuses the local draft in a new transfer; **New package** clears it.
- After receiving, **Receive another** returns to the pairing form.
- Copy text/code uses the asynchronous Clipboard API where available; on insecure LAN HTTP contexts it attempts a legacy copy fallback. Copy and file-download requests display short confirmation animations. Failure offers a manual-copy explanation.
- No more permanent polling after a transfer becomes AVAILABLE. HTTP 404/410 during a pending transfer is treated as an expired transfer rather than a confusing red network error. Other API errors remain visible.
- File selection and backend accept valid JPG/JPEG and WebP in addition to PDF, PNG and UTF-8 TXT. File signatures are checked on the server. Limits remain 10 MiB/file, 20 MiB/package.

## Install

Stop backend and frontend. From the root of the Sendix repository:

```bash
unzip -o ~/Downloads/sendix-m12-polish.zip -d .
git status --short
git diff --check
```

This ZIP replaces the current `frontend/index.html`, `frontend/src/App.tsx`, `frontend/src/App.css`, `frontend/src/index.css`, `frontend/src/api.ts`, and `backend/src/main/java/com/sendix/backend/service/TransferService.java`. It adds two frontend utilities, a logo, this document and a JPEG/WebP test script + fixtures. It does not change previous Flyway migrations, PostgreSQL schema, or your environment variables.

Rebuild the backend after changes:

```bash
cd ~/Documents/projects/java/sendix
source scripts/env.sh
export SESSION_COOKIE_SECURE=false
cd backend
./mvnw clean spring-boot:run
```

Then the frontend:

```bash
cd ~/Documents/projects/java/sendix/frontend
npm run build
npm run dev -- --host 0.0.0.0
```

## Check 1 — New image types, automated

Run in a third terminal:

```bash
cd ~/Documents/projects/java/sendix
bash scripts/tests/test_photos.sh
```

Expected: the service accepts a valid JPEG and WebP and returns exact copies to the receiver; it refuses a fake JPEG with HTTP 400. `test_attachments.sh` from the previous milestone should continue passing.

## Check 2 — Expired pairing code (manual)

1. Open the Vite Network URL on laptop and phone (private hotspot; HTTP, dummy data only).
2. On laptop, choose SEND, add a text entry and a sample image. Take as long as you want to prepare.
3. Click Generate pairing code and intentionally **wait 65 seconds without pairing** (60-second code lifetime).
4. The sender should show an expired-code message and a **Generate a new code** button; the text and selected file must still be present.
5. Click Generate a new code. A new transfer/code appears. Enter the new code on the phone **within 60 seconds**.
6. Check device info, confirm both ends, Finish & Send on sender, receive/download on phone.

The new button creates a **new transfer**, not an in-place rotation of the expired database row. The old row is cleaned up later (5 minutes by default). Draft contents remain **in React memory** only; refreshing the tab still discards them.

## Check 3 — UI, copy, download and repeat

- Toggle light/dark theme, then EN/FR in the header; reload the page to verify preferences persist.
- Verify the pairing code appears before device information.
- Copy received text. The button and a toast should indicate success, or display an explanation if clipboard access fails.
- Download a JPEG/WebP from the phone and verify that it opens. The UI confirms the browser download was requested; the browser controls when it is actually saved.
- On sender, click Send again to create a new pairing code with the **same local draft**. On receiver, click Receive another to use that code.
- Use New package if you want a blank draft instead.

## Notes / limitations

- The phone's file picker can still show formats such as HEIC in some galleries, but HEIC is **not supported**. Use JPEG, PNG or WebP. The browser file chooser `accept` attribute is only a hint; backend signatures remain the authoritative validation.
- Checking JPEG/WebP signature is not deep content inspection or antivirus scanning. Do not deploy publicly yet.
- Copying with `navigator.clipboard.writeText()` generally requires HTTPS or loopback. A phone visiting a laptop's `http://10.x.x.x:5173` is **not** a secure context. The legacy fallback is attempted but is browser-dependent; manual selection remains available.
- Two-character pairing codes, missing rate limits, and plain HTTP are for private local prototypes only.
- If any HTTP 404 appears again, capture the failing URL and request status from the browser's Network panel. A true 404 can mean a transfer has expired or been deleted; copy itself does not call the backend.
