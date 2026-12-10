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

## How it works

Open [Sendix](https://sendix-svif.onrender.com/) on both devices. Use a separate browser profile or private window if you are testing on one computer. Two tabs that share a session cannot pair.

### 1. Prepare a package

On the sending device, choose **Send**. Add text, code, files or a mix of all three. Hover over an image icon or filename to preview it. On a phone, tap it and tap outside to close.

Each code snippet starts with a title such as `script-1`. After five seconds without edits, Sendix uses local syntax hints to suggest a language and a title such as `java-script-1`. Check the suggestion before sending. You can edit the title or select a language yourself. Unrecognized snippets keep their numbered title.

Choose **Continue to verification**. The draft stays on the sender until the final upload. Use **Edit package** to go back before creating a pairing request.

### 2. Connect the devices

Choose **Receive** on the other device. Both devices must be using the same Sendix deployment.

| Method | Sender | Receiver |
| --- | --- | --- |
| QR code | Select **Display QR code**. Keep the code private. | Select **Scan QR code** in Sendix, allow camera access and center the code in the frame. A successful scan opens device review. |
| Pattern | Connect 6–9 distinct dots with at least two turns and press **OK**. | Select **Use pattern**, reproduce the dots in order, then enter the two hexadecimal characters shown on the sender. |

The QR code is single-use. The displayed code and scanner each have a 60-second timer. If either expires, reopen the scanner or generate a fresh code as needed. Pattern matching also lasts 60 seconds, with a fresh minute for the hexadecimal check.

Live scanning requires camera permission and HTTPS or localhost. On a phone using a laptop’s HTTP network address, take a QR photo or choose an existing image before time runs out. Sendix reads it locally. If the browser reloads, you may need to select the image again. **Use pattern** works without a camera.

### 3. Review and send

Check the other device using **Information**. Both devices automatically confirm after eight seconds unless paused. Use **Pause and review** for more time, then confirm manually. If the device is unexpected, leave the transfer and start again. Browser-reported details and the short code cannot establish identity.

Once both sides confirm, select **Finish & Send**. Keep both pages open through the upload. On the receiver, copy text or code, preview images, download individual files or download multiple attachments as a ZIP. Save what you need before leaving the page. Completed packages expire after 24 hours by default.

## Supported content

| Content | Limits |
| --- | --- |
| Files | Up to 10 PDF, PNG, JPEG, WebP or UTF-8 TXT files, 10 MiB each |
| Text | Up to 10 entries of 10,000 characters each |
| Code | Up to 10 snippets of 10,000 characters each |
| Whole package | 20 MiB including UTF-8 text and code |

Syntax highlighting supports Python, Java, Bash, JavaScript, TypeScript, JSON, HTML, CSS and SQL. Code is displayed as text. The interface supports English, French and Simplified Chinese, with light and dark themes.

## Architecture & hosting

| Component | Technology | Purpose |
| --- | --- | --- |
| Frontend | React, TypeScript, Vite | QR scanning, patterns, multilingual UI and previews |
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
export SESSION_COOKIE_SECURE=false  # Local HTTP only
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
node scripts/tests/test_m23.cjs
python3 scripts/tests/test_m22.py --api --expiry
bash scripts/tests/test_pattern_pairing.sh
bash scripts/tests/test_package_files_e2e.sh
bash scripts/tests/test_upload_rejections.sh
docker build -t sendix:local .
```

The QR expiry check takes just over a minute. The command-line checks use Python 3, curl and jq. Integration tests expect a running backend and PostgreSQL. Load your local environment with `source scripts/env.sh` first.

For a quick Java check without PostgreSQL, run `(cd backend && ./mvnw -Dtest=PairingPatternTests,TransferServiceJpegTests,ApiRequestGuardFilterTests,RequestThrottleTests test)`. The full suite also tests Spring startup and database sessions.

## Contributing

Sendix is a student-built open-source project and contributions are welcome. **Fork the repository**, try the app, report bugs through [GitHub Issues](https://github.com/feove/Sendix/issues), and open a [pull request](https://github.com/feove/Sendix/pulls) with a focused change.

For a PR, explain what changed, include steps to reproduce or test it, and run the frontend/backend checks relevant to your change. Please do not commit credentials, customer data or generated build directories.

---
<div align="center"><em>By Feove</em> · <a href="https://github.com/feove/Sendix">GitHub repository</a></div>
