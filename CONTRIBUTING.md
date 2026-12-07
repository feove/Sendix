# Contributing to Sendix

Thanks for your interest in testing or improving Sendix! This project is under active development. Bug reports, UI suggestions, documentation improvements, and carefully scoped pull requests are welcome.

## 1. Set up your development environment

Requirements: Git, Java 21+, Node.js 22+ and npm, Docker with Docker Compose, plus `curl` and `jq` for the Bash API integration tests.

```bash
git clone https://github.com/feove/Sendix.git
cd Sendix
cp .env.example .env
```

Edit `.env` to set a local database password. In the current development configuration, `POSTGRES_PASSWORD` (used by Docker) and `DB_PASSWORD` (used by Spring Boot) must match.

### Terminal 1 — PostgreSQL + Spring Boot

```bash
# From the Sendix repository root
source scripts/env.sh
export SESSION_COOKIE_SECURE=false

docker compose up -d

cd backend
./mvnw spring-boot:run
```

The API is available at `http://localhost:8080`.

### Terminal 2 — React frontend

```bash
# From the Sendix repository root
cd frontend
npm ci
npm run dev -- --host 0.0.0.0
```

The interface is available at `http://localhost:5173`. The Vite development proxy forwards `/api` requests to Spring Boot. On another device on the same local network, use Vite's printed `Network` address rather than `localhost`.

**Security:** This is a development setup. Exposing Vite to the network and disabling secure cookies is suitable only for trusted local testing with dummy files. Do not deploy this configuration to the public Internet.

## 2. Check your changes

From `frontend/`:

```bash
npm run build
npm run lint
```

From `backend/` with PostgreSQL running and environment variables loaded:

```bash
./mvnw test
```

Some backend tests require the local development database. Avoid running destructive database commands against shared databases.

### Optional API integration tests

From the repository root, while backend and PostgreSQL are running:

```bash
bash scripts/tests/test_multiple_texts.sh
bash scripts/tests/test_attachments.sh /tmp/sendix-fixtures
bash scripts/tests/test_photos.sh
bash scripts/tests/test_expiration.sh /tmp/sendix-fixtures
```

Tests that use `/tmp/sendix-fixtures` require the sample fixture files from the development test archive. **Expiration tests require short test-specific retention settings**; consult their script comments before running them. Never point cleanup tests at a database containing important data.

## 3. Project conventions

- Put HTTP route handling in `backend/.../controller`, core logic in `service`, database mappings in `entity`, and database access in `repository`.
- Add schema changes as **new Flyway migrations** (`V12__description.sql`, etc.). Never edit an already-applied migration.
- Keep API calls and reusable helpers separate from React page components where practical.
- Preserve the authorization checks that limit transfer access to the paired sender and receiver.
- Do not commit `.env`, session cookies, compiled files, or uploaded attachments.
- Keep changes focused, and describe how you tested them in the pull request.

## 4. Open a pull request

1. Fork the repository and create a descriptive branch (`fix/...`, `feat/...`, or `docs/...`).
2. Make your changes and run the applicable checks.
3. Open a pull request against `main`, explaining the change, why it is needed, and the test steps/results.
4. For user-interface changes, screenshots of desktop and mobile layouts are helpful.

If you find a security issue, avoid publicly posting reproduction steps that could enable misuse; contact the maintainer privately instead.

## 5. Current limitations

Sendix is not production-hardened. Short pairing codes, rate limiting, CSRF protection, durable cloud attachment storage, and deployment configuration need work before unrestricted Internet availability.
