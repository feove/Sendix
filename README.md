<div align="center">
  <a href="https://sendix-svif.onrender.com/">
    <img src="docs/assets/sendix-badge.png" alt="Sendix logo" width="104" />
  </a>

  # Sendix

  **Send text and small files between devices — no account needed.**

  [**Open Sendix**](https://sendix-svif.onrender.com/) · [How it works](#how-it-works) · [Run locally](#run-locally) · [Contribute](#contributing)

  [![GitHub stars](https://img.shields.io/github/stars/feove/Sendix?style=flat-square&logo=github)](https://github.com/feove/Sendix/stargazers)
  [![GitHub forks](https://img.shields.io/github/forks/feove/Sendix?style=flat-square&logo=github)](https://github.com/feove/Sendix/forks)
  [![Issues](https://img.shields.io/github/issues/feove/Sendix?style=flat-square)](https://github.com/feove/Sendix/issues)
  [![PRs welcome](https://img.shields.io/badge/PRs-welcome-16a085?style=flat-square)](https://github.com/feove/Sendix/pulls)

  ![React](https://img.shields.io/badge/React-TypeScript-3178C6?style=flat-square&logo=react&logoColor=white)
  ![Spring Boot](https://img.shields.io/badge/Java-Spring_Boot-6DB33F?style=flat-square&logo=springboot&logoColor=white)
  ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?style=flat-square&logo=postgresql&logoColor=white)
  ![Docker](https://img.shields.io/badge/Docker-ready-2496ED?style=flat-square&logo=docker&logoColor=white)
</div>

![Sendix home screenshot](docs/assets/sendix-home.png)

---

## What is Sendix?

Sendix is a lightweight web app for moving notes, links, PDFs, and photos from one browser to another — laptop to phone, phone to laptop, or any other two devices. No registration, installation, or shared Wi-Fi connection is required when using the hosted website.

### Features

- **Two-step pairing:** draw a 6–9-dot pattern, then the receiver enters a sender-only 2-character hexadecimal verification code.
- **Short-lived pairing:** 60 seconds for the pattern, followed by a new 60-second deadline for the hex check.
- **Device review:** view browser-reported device details before connecting. Both devices have an eight-second automatic confirmation countdown, with an option to pause and review manually.
- **Text, code, and attachments:** share notes, formatted code snippets with line numbers and syntax highlighting, PDFs, PNG, JPG/JPEG, WebP, and TXT files.
- **Convenient downloads:** download individual files or all attachments as a ZIP.
- **A simple interface:** dark/light mode, English/French, touch and mouse support.
- **Automatic expiration and cleanup** of temporary transfers and attachments.

## How it works

1. **Send:** prepare text, code snippets or attachments, draw a pattern, and press **OK**.
2. **Receive:** draw the matching pattern within 60 seconds.
3. **Double-check:** a 2-digit hex code appears on the sender. The receiver enters it within the next 60 seconds.
4. **Review:** inspect device information. Connection approval happens after a brief countdown unless paused.
5. **Transfer:** send the package, then download files or copy snippets on the receiving device.

**Current limits:** up to **10 files** (10 MiB each), **20 MiB** in total per package, **10 text entries** and **10 code snippets** (up to 10,000 characters each).

## Tech stack & hosting

| Layer | Technology | Role |
| --- | --- | --- |
| Frontend | React, TypeScript, Vite | Web interface, pattern grid, and code editor |
| Backend | Java, Spring Boot | API, pairing, sessions, and transfer logic |
| Database | PostgreSQL, Spring Data JPA, Flyway | Transfer metadata and schema migrations |
| File storage | Cloudflare R2 | Temporary uploaded attachments |
| Hosting | Render | Public web service and backend |
| Production database | Neon | Hosted PostgreSQL |
| Local development | Docker Compose | PostgreSQL container |

The public version is available at **[sendix-svif.onrender.com](https://sendix-svif.onrender.com/)**. Render's free tier may display a loading screen on the first visit after the service has been idle.

## Run locally

**Requirements:** Java 21+, Node.js 22+, npm, Docker with Compose, and Git.

Clone the project and create your local environment file:

```bash
git clone https://github.com/feove/Sendix.git
cd Sendix
cp .env.example .env
```

Set the local PostgreSQL password in `.env`, and use the **same value** for `POSTGRES_PASSWORD` and `DB_PASSWORD`. Never commit `.env`.

**Terminal 1 — database and API:**

```bash
source scripts/env.sh
unset DB_URL DB_USER SPRING_PROFILES_ACTIVE
export SESSION_COOKIE_SECURE=false SENDIX_STORAGE_MODE=local

docker compose up -d
cd backend
./mvnw spring-boot:run
```

**Terminal 2 — frontend:**

```bash
cd frontend
npm ci
npm run dev -- --host 0.0.0.0
```

Open **http://localhost:5173**. For a phone on the same Wi-Fi network, use the `Network` URL printed by Vite. Flyway runs database migrations when Spring Boot starts.

To stop the local database later, run `docker compose down` from the project root. Avoid `docker compose down -v` unless you mean to erase the database volume.

## Tests

With the local backend and PostgreSQL running:

```bash
cd backend && ./mvnw test && cd ..
cd frontend && npm run build && cd ..

bash scripts/tests/test_m19_source.sh
bash scripts/tests/test_pattern_pairing.sh
bash scripts/tests/test_security.sh
bash scripts/tests/test_package_files_e2e.sh
```

Build the production Docker image with:

```bash
docker build -t sendix:local .
```

Additional frontend and upload regression checks live in [`scripts/tests/`](scripts/tests/).

## Security & privacy notes

Sendix uses short-lived, rate-limited pattern matching, a short hex confirmation step, and temporary files. Patterns are not returned by the API, and production pattern fingerprints use a server-side secret. **A pattern and two-character hex code help prevent mistakes, but they are not proof of someone's identity: a two-digit hex code has only 256 possibilities.** Device information is reported by browsers and may be inaccurate. Review it before accepting a connection.

Sendix uses HTTPS on the public site, but **it is not an end-to-end encrypted file-sharing service**. Files are processed by the backend and stored temporarily in Cloudflare R2. Avoid using it for highly sensitive files unless you have evaluated the implementation and threat model.

Production configuration uses environment variables for the Neon database, R2 credentials, and `SENDIX_PATTERN_SECRET`. **Never put secrets in Git, issues, or pull requests.**

## Contributing

**Contributions are welcome!** If you find a bug, have a design idea, or want to improve the transfer flow:

1. [Open an issue](https://github.com/feove/Sendix/issues) to discuss it.
2. [Fork Sendix](https://github.com/feove/Sendix/fork) and create a feature branch.
3. Make your changes, run the relevant tests, and open a [pull request](https://github.com/feove/Sendix/pulls) with a clear description and screenshots for UI changes.

Small fixes, testing improvements, documentation, accessibility, and translations are especially welcome. Check the repository's license before reusing or redistributing the code; this README does not grant a license.

---

<div align="center">
  <sub>By <a href="https://github.com/feove">Feove</a> · <a href="https://sendix-svif.onrender.com/">Try Sendix</a> · <a href="https://github.com/feove/Sendix">GitHub</a></sub>
</div>
