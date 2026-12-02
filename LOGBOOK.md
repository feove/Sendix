# FileBridge — Development Logbook

A chronological record of decisions, implementation steps, tests, issues, and next actions.

## 2026-12-02 — PostgreSQL development database initialized

### Goal
Create an isolated PostgreSQL database for the web-first FileBridge application using Docker Compose.

### Completed
- Created `~/Documents/filebridge` and a `compose.yaml` file.
- Configured PostgreSQL 17 with a Compose service named `postgres` and a container named `filebridge-postgres`.
- Ran `docker compose up -d` successfully.
- Docker pulled `postgres:17` and created:
  - Network: `filebridge_default`
  - Volume: `filebridge_postgres_data`
  - Container: `filebridge-postgres`
- Confirmed the container was running and exposed PostgreSQL on `127.0.0.1:5432`.
- Connected to `filebridge_db` with `psql`.
- Listed databases using `\l` and verified `filebridge_db` exists.
- Verified there are no application tables yet with `\dt`.
- Confirmed the host's `postgresql.service` is inactive; Docker is providing the active PostgreSQL server.

### Commands used

```bash
docker compose up -d
docker compose ps
docker exec -it filebridge-postgres psql -U filebridge -d filebridge_db
# Inside psql:
\l
\conninfo
\dt
\q

docker ps -a
docker ps -a --filter ancestor=postgres:17
systemctl status postgresql
sudo ss -ltnp | grep ':5432'
```

### Problems encountered and explanations
- Running `postgres` directly reported no configuration/data directory: the host PostgreSQL server had not been initialized.
- Running `createdb` directly reported that `/run/postgresql/.s.PGSQL.5432` was missing: the host server was not listening on that socket.
- `\lt` is not a valid `psql` command. Use `\l` to list databases and `\dt` to list tables.
- `\dt` showed no relations because schema migrations have not been created yet.

### Architectural decisions
- Use **Java + Spring Boot** for the backend, not Zig or Next.js backend routes.
- Use **PostgreSQL in Docker Compose** for local development.
- Version-control `compose.yaml`, migrations, and safe example seed data.
- Keep persistent database files in a Docker-managed volume, outside Git.
- Use Flyway to build and evolve the schema so a fresh clone can initialize consistently.
- Start with small `.txt` files, authenticated browser clients, and device-specific inboxes; leave QR and native apps for later.

### Next steps
- [ ] Add `.env.example` and ignore local `.env`.
- [ ] Generate the Spring Boot project.
- [ ] Connect Spring Boot to PostgreSQL.
- [ ] Create the first Flyway migration.

---

## Entry template

Copy this section for each significant change:

```markdown
## YYYY-MM-DD — Short title

### Goal

### Changes made

### Commands / files modified

### Tests and results

### Problems / decisions

### Next steps
- [ ] ...
```
