<div align="center">
  <a href="https://sendix-svif.onrender.com/">
    <img src=".github/sendix_logo_readme.png" alt="Sendix: blue S logo on a white circular badge with a thin dark border" width="350" />
  </a>

  # Sendix
  **A simpler way to share text, code and files between devices.**

  [**Open Sendix**](https://sendix-svif.onrender.com/) · [How it works](#how-it-works) · [Run locally](#run-locally) · [Contribute](#contributing)

  [![Stars](https://img.shields.io/github/stars/feove/Sendix?style=flat-square&logo=github)](https://github.com/feove/Sendix/stargazers)
  [![Forks](https://img.shields.io/github/forks/feove/Sendix?style=flat-square&logo=github)](https://github.com/feove/Sendix/forks)
  [![Issues](https://img.shields.io/github/issues/feove/Sendix?style=flat-square)](https://github.com/feove/Sendix/issues)
  [![PRs welcome](https://img.shields.io/badge/PRs-welcome-166534?style=flat-square)](https://github.com/feove/Sendix/pulls)

  ![React](https://img.shields.io/badge/React-TypeScript-3178C6?style=flat-square&logo=react&logoColor=white)
  ![Java](https://img.shields.io/badge/Java-Spring_Boot-6DB33F?style=flat-square&logo=springboot&logoColor=white)
  ![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?style=flat-square&logo=postgresql&logoColor=white)
  ![Docker](https://img.shields.io/badge/Docker-ready-2496ED?style=flat-square&logo=docker&logoColor=white)
</div>

**Live demo:** [sendix-svif.onrender.com](https://sendix-svif.onrender.com/).

## Screenshots

**Home** — choose to send or receive, no account required.

![Sendix homepage — Send and Receive buttons](docs/assets/sendix-home.png)

**Prepare your package** — add text, code snippets with syntax highlighting and line numbers, and attachments.

![Sendix package editor with a Python snippet and an attached PDF](docs/assets/sendix-editor.png)

**Verify the connection** — match the sender's dot pattern, then enter a sender-only two-character hex code.

![Sendix sender pattern and 60-second countdown](docs/assets/sendix-pattern.png)

> The screenshots illustrate the M19 components. M20 separates package preparation from the verification screen while keeping the same pattern and countdown design.

## Features

- **No accounts:** open the website on two devices.
- **Two-step sender flow:** prepare text, code and files first; verify the connection second.
- **Two-stage pairing:** a 6–9-dot pattern followed by a sender-only two-character hex code, both time-limited.
- **Device review:** inspect self-reported device information; pause the automatic confirmation countdown if you need longer.
- **Code sharing:** copy formatted Python, Java, Bash, JavaScript, TypeScript, SQL and other snippets, with line numbers.
- **File sharing:** PDF, PNG, JPG/JPEG, WebP and UTF-8 TXT; individual downloads or all files in a ZIP.
- **English, French and Simplified Chinese**, light/dark theme and mobile-friendly layout.
- **Temporary storage:** expired transfers and attachments are cleaned up automatically.

**Limits:** up to 10 attachments (10 MiB per file), 20 MiB total per package, 10 text entries and 10 code snippets (up to 10,000 characters each).

## How it works

1. **Prepare:** click **Send** and add text, snippets or attachments. Select **Continue to verification**.
2. **Pattern:** draw a 6–9-dot pattern. The receiver has 60 seconds to reproduce it.
3. **Hex check:** a random two-character code appears on the sender. The receiver enters it within the next 60 seconds.
4. **Review:** check sender/receiver details. After an eight-second review countdown, the devices confirm automatically unless paused.
5. **Send:** click **Finish & Send**. The receiver can download files or copy text and code when upload completes.

The two-character hex code is a convenient recipient cross-check, **not** a strong authentication factor by itself. The server limits pairing attempts. Device details are provided by browsers and may not independently establish someone's identity.

## Architecture & hosting

| Component | Technology | Purpose |
| --- | --- | --- |
| Frontend | React, TypeScript, Vite | Interface, patterns, multilingual UI, code preview |
| Backend | Java, Spring Boot | Session, pairing, transfer and upload APIs |
| Database | PostgreSQL, Flyway, Neon | Transfer metadata and migrations |
| Object storage | Cloudflare R2 | Temporary file attachments |
| Production hosting | Render | Hosts web app and API |
| Local development | Docker Compose | PostgreSQL 17 |


The free Render instance can take time to wake after inactivity. Transfers require the server to be online; this isn't a peer-to-peer service, and the app does not currently claim end-to-end encryption. Avoid transferring sensitive secrets until you have evaluated the trust and security properties yourself.

## Run locally

**Requirements:** Java 21+, Node.js 22+, npm, Docker/Compose, Git.

```bash
git clone https://github.com/feove/Sendix.git
cd Sendix
cp .env.example .env
```

Configure a local PostgreSQL username/password in `.env`, keeping the application and PostgreSQL settings consistent. Never commit `.env` or any R2/Neon credentials.

**Terminal 1 — database**

```bash
docker compose up -d
```

**Terminal 2 — backend**

```bash
source scripts/env.sh
cd backend
 ./mvnw spring-boot:run
```

**Terminal 3 — frontend**

```bash
cd frontend
npm ci
npm run dev -- --host 0.0.0.0
```

Open `http://localhost:5173` in a browser. To access it from a phone on the same Wi-Fi network, use the laptop's LAN address and check the session-cookie configuration suitable for local HTTP development.

### Run tests

```bash
cd backend && ./mvnw test && cd ..
cd frontend && npm run build && cd ..
bash scripts/tests/test_pattern_pairing.sh
bash scripts/tests/test_package_files_e2e.sh
bash scripts/tests/test_upload_rejections.sh
docker build -t sendix:local .
```

Integration tests expect a running backend and PostgreSQL. Load your local environment with `source scripts/env.sh` first.

## Contributing

Sendix is a student-built open-source project and contributions are welcome. **Fork the repository**, try the app, report bugs through [GitHub Issues](https://github.com/feove/Sendix/issues), and open a [pull request](https://github.com/feove/Sendix/pulls) with a focused change.

For a PR, explain what changed, include steps to reproduce or test it, and run the frontend/backend checks relevant to your change. Please do not commit credentials, customer data or generated build directories.

---
<div align="center"><em>By Feove</em> · <a href="https://github.com/feove/Sendix">GitHub repository</a></div>
