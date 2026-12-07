# Sendix

**Send text and small files between devices, without creating an account.**

Sendix is a work-in-progress web application that lets two browsers pair using a temporary code, review basic device information, confirm the connection, and transfer a package containing text and attachments.

> **Development status:** Sendix is a prototype, **not yet ready for unrestricted public deployment**. Its short pairing codes and other security controls still need hardening. Use non-sensitive test files on a trusted network.

## Features

- Anonymous sender and receiver sessions
- Temporary pairing codes and confirmation from both devices
- Optional, browser-reported device information (not proof of identity)
- Multiple text entries and small attachments (PDF, PNG, JPEG, WebP, TXT)
- Individual downloads and a ZIP download for multiple attachments
- Upload size checks and automatic cleanup of expired packages
- React interface with light/dark themes and English/French controls

## Technology

- **Frontend:** React, TypeScript, Vite
- **Backend:** Java, Spring Boot, Spring Data JPA, Flyway
- **Database:** PostgreSQL 17 (Docker for local development)
- **Storage:** Local filesystem for development; external object storage is planned for hosting

## Run locally

### Requirements

Install Java **21+**, Node.js **22+** with npm, Docker with the Compose plugin, and Git. The backend uses the included Maven wrapper; no separate Maven install is required.

### 1. Clone and configure

```bash
git clone https://github.com/feove/Sendix.git
cd Sendix
cp .env.example .env
```

Edit `.env` and replace the placeholder database password. **For the current local configuration, set `POSTGRES_PASSWORD` and `DB_PASSWORD` to the same value.** Never commit `.env`.

### 2. Terminal 1 — PostgreSQL + Spring Boot

Run from the repository root:

```bash
source scripts/env.sh
export SESSION_COOKIE_SECURE=false

docker compose up -d

cd backend
./mvnw spring-boot:run
```

The backend starts at **http://localhost:8080**. Flyway applies the database migrations automatically.

### 3. Terminal 2 — React frontend

Open a second terminal **from the repository root**:

```bash
cd frontend
npm ci
npm run dev -- --host 0.0.0.0
```

Open **http://localhost:5173** on your computer. To test from a phone connected to the same Wi-Fi/hotspot, use the `Network` URL printed by Vite (for example, `http://192.168.x.x:5173`). Do not use `localhost` on the phone—it refers to the phone itself.

> `--host 0.0.0.0` exposes the development frontend to devices on the local network. Only use it on a network you trust, with non-sensitive test data. `SESSION_COOKIE_SECURE=false` is only for local HTTP development.

### Stop the application

Stop Spring Boot and Vite with **Ctrl+C** in their terminals, then stop PostgreSQL from the repository root:

```bash
docker compose down
```

This keeps the PostgreSQL Docker volume. **Do not run `docker compose down -v`** unless you deliberately want to delete the development database.

## Project layout

```text
backend/               Spring Boot API and Flyway migrations
frontend/              React / TypeScript user interface
scripts/env.sh         Loads local environment variables
scripts/tests/         API and attachment integration test scripts
compose.yaml           Local PostgreSQL container
.env.example           Example environment configuration
```

## Development and contribution

See [CONTRIBUTING.md](CONTRIBUTING.md) for build checks, tests, code changes, and pull request guidance.

## Project links

- **Source code:** https://github.com/feove/Sendix
- **Report a problem or suggest a feature:** https://github.com/feove/Sendix/issues

Sendix is made by [feove](https://github.com/feove).
