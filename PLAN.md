# Sendix — Development Plan

Last updated: 2026-12-05

## Goal

Build a simple, anonymous, browser-based service for transferring text and small files between two devices over the Internet, even when they are on different networks. No account or permanent device registration is required.

## User workflow

1. Open Sendix and choose **SEND** or **RECEIVE**.
2. **SEND:** compose an editable text entry (such as a long URL) and optionally attach small files (PDF, PNG, TXT, etc.). Review the package before sending.
3. Select **Finish and Send** to start a temporary pairing session and display a short hexadecimal code, rotating every 60 seconds until claimed.
4. **RECEIVE:** enter the displayed code from another browser/device.
5. Both screens show a confirmation prompt with available, approximate browser/OS information and a package summary (counts/types; no file contents exposed yet).
6. Both parties press **CONFIRM**. Only then does the sender upload the package to the server.
7. The receiver sees the package in a temporary inbox, can read/copy its text and download attachments.
8. The server deletes uploaded data after an expiration period (initial default: 24 hours). The session and metadata also expire.

### Pairing and privacy rules

- A pairing has exactly one sender session and at most one receiver session.
- Sender and receiver must have distinct anonymous session credentials; a sender cannot claim their own code as receiver.
- A valid code only requests pairing. It is **not** a download credential.
- When a receiver claims a code, invalidate that code for further claims and stop rotating; give the pair a separate confirmation deadline (initial target: 3 minutes).
- Record two confirmations independently. Transfer proceeds only after both are confirmed.
- Server issues cryptographically random session credentials in secure HttpOnly cookies; use HTTPS in deployment. Protect state-changing requests against CSRF.
- Code lookup must be rate-limited, with limits on wrong guesses, attempts per IP/session, active sessions, and concurrent transfers.
- **Two hexadecimal characters (`D2`) are allowed only in a local learning prototype.** A public service must use a configurable longer code (initial production target: 8 hexadecimal characters) even with few users; rotation alone does not fix guessing risk.
- A browser cannot normally reveal its MAC address. Display approximate browser/OS information and optionally coarse IP-based location, explicitly labeled as approximate; do not expose IP addresses by default.
- Limit file types and sizes, store files privately outside static resources, use generated storage keys, and require receiver-session authorization for each download.

## Technology

- **Backend:** Java 21 source/target, Spring Boot 4.2, Spring Web MVC
- **Database:** PostgreSQL 17 in Docker Compose
- **Persistence:** Spring Data JPA / Hibernate
- **Migrations:** Flyway
- **Frontend:** responsive web interface (framework to be decided; React + TypeScript is an option)
- **Realtime:** simple HTTP polling first; WebSockets optional later
- **Files:** temporary private local storage in MVP; object storage later if useful
- **Local environment:** Bash environment loader and Docker Compose

## Data model (planned, not implemented)

- `anonymous_sessions`: random ID, hashed/otherwise protected session credential reference, created/last-seen/expiration timestamps, revocation state.
- `transfers`: sender session, optional receiver session, temporary pairing-code reference and expiry, transfer state, both confirmations, creation and expiration timestamps.
- `transfer_items`: transfer ID, kind (`TEXT` or `FILE`), display name, declared/detected media type, size, private storage key or text content, creation timestamp.

Use a server-enforced state machine such as `WAITING_FOR_RECEIVER` → `WAITING_FOR_CONFIRMATION` → `TRANSFERRING` → `AVAILABLE`; also support `CANCELLED`, `FAILED`, and `EXPIRED`.

Do not put actual upload bytes inside PostgreSQL. Text can be stored in an appropriately bounded data field, and binary attachments in private server storage. Drafts stay in the sender's browser until mutual confirmation. If a sender closes the page before uploading, the unsent draft may be lost in the MVP.

## Implementation roadmap

### Phase 0 — Existing foundation

- [x] Initialize `sendix` Git repository and project documentation.
- [x] Add PostgreSQL 17 `compose.yaml`, persistent development volume and `.env`-based configuration.
- [x] Confirm `sendix_db` and PostgreSQL role are accessible with `psql`.
- [x] Generate the Spring Boot/Maven application.
- [x] Configure JDBC connection, JPA and Flyway; verify Spring Boot starts and connects to PostgreSQL.
- [x] Add and test a basic HTTP controller and `@RequestParam` example.
- [x] Create an educational `User` JPA entity and Flyway `V1` migration for `users`.
- [x] Add environment setup/checking scripts and startup documentation.

### Phase 1 — Adapt the backend data model (NEXT)

- [ ] Remove the educational `User.java` mapping after confirming that no code depends on it.
- [ ] Add a **new** Flyway `V2` migration to retire the old `users` table and introduce the anonymous-session/transfer schema. Do not edit an applied `V1` migration.
- [ ] Create JPA entities and repositories matching the new schema.
- [ ] Test that migrations apply on the current database and a fresh empty database.

### Phase 2 — Anonymous sessions and pairing

- [ ] Issue an anonymous session cookie on first use; implement session expiry and revoke behavior.
- [ ] Create a transfer for a sender session; generate a random pairing code and expiration time.
- [ ] Implement code rotation and invalidation; reserve a claimed code atomically for one receiver.
- [ ] Restrict receiver claims to RECEIVE mode, distinct from the sender session.
- [ ] Implement sender/receiver status endpoints for polling and pairing timeout.
- [ ] Add rate limits and security tests for guessing, replay and concurrent claims.

### Phase 3 — Confirmation and text transfer

- [ ] Return safe, approximate peer information and package summary for confirmation.
- [ ] Record confirmation from sender and receiver separately; support cancel/timeout.
- [ ] Accept text content after both confirmations; enforce limits and authorization.
- [ ] Expose a receiver-only inbox API and text retrieval/copy flow.
- [ ] Add integration tests for unauthorized access and invalid state transitions.

### Phase 4 — Small attachments and retention

- [ ] Support validated TXT/PDF/PNG and other allowed file types; define small per-file and per-package limits.
- [ ] Implement private file storage, safe filenames/storage keys and authorized downloads.
- [ ] Enforce aggregate package limits and upload completion states.
- [ ] Add scheduled deletion (default 24 hours after availability), cleanup for abandoned sessions and file-metadata consistency.

### Phase 5 — Browser interface

- [ ] Build responsive SEND/RECEIVE landing page.
- [ ] Build editable text/package composer and attachment list.
- [ ] Show rotating hex code with countdown.
- [ ] Build code entry, peer confirmation, polling and error/timeout states.
- [ ] Build temporary receiver inbox with copy/download controls.
- [ ] Test desktop-to-phone and phone-to-desktop across different networks.

### Phase 6 — Before public deployment

- [ ] Use HTTPS, secure cookies, CSRF protection, CORS rules and production secrets.
- [ ] Require a stronger pairing code (target: 8 hex characters) and enforce rate limiting.
- [ ] Review anonymous abuse risks, file limits, storage quotas and cleanup reliability.
- [ ] Document deployment, logging, retention and user-facing privacy information.

## Deliberately postponed

- Permanent accounts, contact lists and device registration
- Native Android/iOS/desktop applications
- Direct peer-to-peer connections
- WebSockets (polling first)
- QR pairing, optional after the core flow works
- End-to-end encryption and object storage

## Repository conventions

- Commit `compose.yaml`, `pom.xml`, SQL migrations, safe configuration examples, source code and documentation.
- Never commit `.env`, passwords, uploaded files, real database data or production dumps.
- Keep `LOGBOOK.md` chronological. Use Conventional Commits, and keep experiments separate from product milestones.

## Immediate next step

Review the revised architecture and implement **Phase 1, one piece at a time**: retire the tutorial `User` mapping, plan the transfer/session tables, then write `V2` and the matching JPA entities. No frontend or authentication framework yet.
