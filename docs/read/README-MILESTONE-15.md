# Sendix Milestone 15 — Render Docker preparation

Status: **build configuration prepared; public deployment NOT yet security-approved**.

## Files

- Root `Dockerfile`: Node 22 builds `frontend/`, Maven/JDK 21 packages `backend/`, Java 21 runs the full app as a non-root user.
- Root `.dockerignore`: excludes `.env`, other secrets, local generated files and storage data.
- Root `render.yaml`: single free web service in Frankfurt. Automatically deploy on commit is disabled. `sync: false` prompts for secrets when creating a Blueprint.

## Apply to your existing repository

From the repo root (after reviewing any existing files of the same names):

```bash
unzip -o ~/Downloads/sendix-render-m15.zip -d .
git diff --check
git status --short
```

Do not add `.env` to Git or the Docker image.

## Local build — first prove the Docker image works

Requires Docker daemon and internet access to Docker Hub and Maven Central.

```bash
cd ~/Documents/projects/java/sendix
docker build -t sendix:render-test .
```

To smoke test from Arch Linux, using the **local Docker PostgreSQL** reachable at 127.0.0.1,
start the postgres container, load `.env`, and run the app with host networking:

```bash
cd ~/Documents/projects/java/sendix
docker compose up -d
set -a; source .env; set +a

docker run --rm --network host --env-file .env \
  -e PORT=10000 -e SENDIX_STORAGE_MODE=local \
  -e SESSION_COOKIE_SECURE=false \
  sendix:render-test
```

The site should be served on http://localhost:10000/ .
Check `curl -I http://localhost:10000/` and open the browser. Note that the existing test shell scripts may default to port 8080; adjust their base URL if they support a parameter, or test transfers in the browser.

`docker run --network host` is specifically for Linux local testing. Render uses its own network, and its runtime gets the `PORT` from the environment.

## Cloud environments — do NOT paste credentials into chat

The `render.yaml` defines **DB_URL**, **DB_USER**, **DB_PASSWORD**, **SESSION_COOKIE_SECURE**, **SENDIX_STORAGE_MODE**, **SENDIX_CODE_LENGTH**, **R2_BUCKET**, **R2_ENDPOINT**, **R2_ACCESS_KEY_ID** and **R2_SECRET_ACCESS_KEY**.

- `DB_URL`: JDBC connection string for Neon's **direct** (non-pooler) host; SSL is required, ideal for Flyway migrations.
- `DB_USER`: `neondb_owner`.
- `DB_PASSWORD`: the *current Neon password*, **not** the local Docker `POSTGRES_PASSWORD`.
- `SESSION_COOKIE_SECURE`: `true` for Render HTTPS.
- `SENDIX_STORAGE_MODE`: `r2`, because Render's local disk is ephemeral.
- `R2_ACCESS_KEY_ID` and `R2_SECRET_ACCESS_KEY`: newly rotated token, restricted to bucket `sendix-uploads`.
- `SENDIX_CODE_LENGTH=8`: the maximum the current backend and frontend support; this alone is not adequate public anti-abuse protection.

No need to pass `POSTGRES_USER`, `POSTGRES_PASSWORD`, or `POSTGRES_DB` to Render.

## After security is addressed

```bash
cd ~/Documents/projects/java/sendix
git add Dockerfile .dockerignore render.yaml README-MILESTONE-15.md
git diff --cached --check
git diff --cached --stat
git commit -m "build(deploy): prepare Render Docker web service"
git push origin main
```

Then in https://dashboard.render.com/, choose **New > Blueprint**, select `feove/Sendix`, review `render.yaml`, and supply only the three secret values requested: Neon role password, R2 access key, R2 secret access key. Render uses the name `sendix`, if available; the resulting `onrender.com` hostname isn't guaranteed until Render creates the service.

## PUBLIC LAUNCH BLOCKERS — fix first

1. Current backend defaults to 2 hex-digit pairing codes (only 256 guesses), frontend supports max 8 digits. The Blueprint requests 8, but **you still need server-side rate limiting** on pairing attempts and request creation, abuse quotas, and testing. A longer code and matching database migration can further reduce risk.
2. Audit cookie-session authentication and CSRF exposure for all write methods, including anonymous-session initiation.
3. Rotate all Neon and R2 credentials previously posted in chat (and any other exposed credentials); never paste them into Git or logs.
4. Test code allocation under parallel requests and ensure guesses can't steal sessions.
5. Free Render web services sleep after about 15 minutes of no inbound traffic, and the container may be restarted; periodic cleanup won't run while the service sleeps. Ensure the read-side TTL and orphan cleanup still enforce lifecycle on wake.
6. `SPRING_DATASOURCE_HIKARI_MAXIMUM_POOL_SIZE=3` could be useful to limit Neon connections, but test resource limits first; free 512MB memory may need tuning.

Even though this setup prepares a real production image, do **not** interpret a successful Docker build as a public security audit.
