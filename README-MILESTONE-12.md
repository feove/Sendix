# Sendix Milestone 12 — mixed packages + peer device information

## Installation

Stop Spring Boot and Vite. From the repository root:

```bash
unzip -o ~/Downloads/sendix-m12.zip -d .
```

Existing frontend `App.tsx`, `api.ts`, and `App.css` are replaced. Backend TransferService and TransferController are NOT changed. Flyway migration V11 adds `transfer_device_info`; never edit previous applied migrations.

## Start backend

```bash
cd ~/Documents/projects/java/sendix
source scripts/env.sh
export SESSION_COOKIE_SECURE=false
cd backend
./mvnw clean spring-boot:run
```

Verify migration 11 succeeds. The env var is for HTTP localhost/hotspot testing only.

## Start frontend

```bash
cd ~/Documents/projects/java/sendix/frontend
npm run build
npm run dev -- --host 0.0.0.0
```

Laptop and phone should use the same HTTP address shown by Vite (e.g. http://10.242.98.91:5173/). Keep Vite and backend running. Use a private hotspot and dummy files only.

## Manual end-to-end

1. Sender laptop: SEND -> optionally enter a self-reported location label; prepare text and <=10 PDF/PNG/TXT attachments. Package max 20 MiB, file max 10 MiB. Click Generate pairing code.
2. Receiver phone: RECEIVE -> optionally enter its own location label -> enter code WITHIN 60 seconds. After pairing, both parties see browser/OS/device category/timezone and optional manually entered location label. These are indicative, not authenticated identity.
3. Verify device descriptions; both confirm.
4. Sender clicks Finish & Send. Receiver waits until AVAILABLE, then sees text and download buttons.
5. Download a PDF/PNG/TXT on the phone and verify its contents.
6. Reverse roles for phone -> laptop. The backend stores a completed package for 24h by default, but anonymous sessions also expire after 24h.

The 60-second pairing code is not the transfer deadline. The package is uploaded only after BOTH confirmations. Do not refresh tabs midway: pending drafts/current transfer IDs are only in React memory in this version.

## Privacy

No exact geolocation, MAC address, or client IP is shown. Location label is optional and user-provided; the timezone is browser-provided. Device/browser information can be inaccurate or spoofed. For real security, pairing codes must be lengthened, rate-limited, and brute-force protected before Internet exposure.

## Notes

- Files are not uploaded until Finish & Send. If an upload partly succeeds then fails, currently uploaded parts remain in the server-side TRANSFERRING package until expiration. Reattempting texts may produce HTTP 409. Future work: resumable/idempotent upload.
- Two-character pairing codes are for local testing only.
- New metadata rows are removed automatically when a transfer is deleted because of the V11 foreign key ON DELETE CASCADE.
