# FileBridge — Development Plan

## Project goal

Build a web-first, self-hostable service that lets an authenticated user send small text files between their registered browser clients over the Internet. Each registered client has a private inbox. Native mobile/desktop applications and QR-based features may come later.

## Technology choices

- **Backend:** Java + Spring Boot
- **Frontend:** React + TypeScript (planned)
- **Database:** PostgreSQL 17 in Docker Compose
- **Persistence:** Spring Data JPA / Hibernate (planned)
- **Schema migrations:** Flyway (planned)
- **Authentication:** Spring Security with a maintained authentication solution (planned)
- **Storage:** Private local file storage for MVP; object storage later if needed
- **Development environment:** Arch Linux / Hyprland, Docker Compose

## MVP scope

- User registration/login and secure sessions
- Register and name a browser client (e.g. "Laptop Firefox", "Phone Chrome")
- List and revoke registered clients
- Upload small `.txt` files subject to configured limits
- Select a destination client belonging to the same account
- List and download files only from the destination client's authorized inbox
- Delete/expire transfers and their stored file data
- Basic responsive UI for desktop and mobile browsers

**Identity rule:** A registered browser installation is not necessarily a physical device. Each client gets a server-side record and a revocable credential. Never authorize inbox access solely from a client-supplied device ID.

## Milestones

### 1. Database setup
- [x] Create the `filebridge` project directory
- [x] Create `compose.yaml` for PostgreSQL 17
- [x] Run `docker compose up -d`
- [x] Connect to `filebridge_db` using `psql`
- [x] Confirm no application tables exist yet (`\dt`)
- [ ] Add `.env.example`, move local credentials out of Compose, and ignore `.env`
- [ ] Add a suitable `.gitignore`

### 2. Spring Boot backend
- [ ] Generate a Java Spring Boot project
- [ ] Add Spring Web, Spring Data JPA, PostgreSQL Driver, Flyway, Validation, and Security dependencies
- [ ] Configure local database connectivity
- [ ] Add a health endpoint and verify startup

### 3. Database schema and migrations
- [ ] Create first Flyway migration for users and authentication-related tables
- [ ] Add `devices` and `transfers` schema with appropriate ownership constraints
- [ ] Map entities and write Spring Data JPA repositories
- [ ] Add optional development-only seed data (no real credentials)

### 4. Authentication and client registration
- [ ] Implement account registration and login
- [ ] Add secure sessions, logout, and basic request protection
- [ ] Register browser clients with server-backed credentials
- [ ] Name, list, and revoke clients
- [ ] Enforce user ownership for all client operations

### 5. File transfer API
- [ ] Implement small `.txt` uploads with file-size and content validation
- [ ] Store uploaded files outside the public web directory
- [ ] Record sender, receiver, filename, storage key, status, and timestamps
- [ ] Implement inbox listing and authorized download
- [ ] Implement deletion and expiration cleanup
- [ ] Test cross-device authorization and access denial

### 6. Web interface
- [ ] Login/register pages
- [ ] Device registration and device selection
- [ ] Upload form and transfer progress
- [ ] Inbox with download and delete actions
- [ ] Responsive layout for phone and desktop browsers

### 7. Deployment and future features
- [ ] Configure HTTPS and production secrets
- [ ] Backups, upload limits, and operational monitoring
- [ ] QR-based browser-client pairing
- [ ] QR transfer for very short text messages
- [ ] Native mobile clients and optional object storage

## Development conventions

- Commit infrastructure definitions, migrations, and **fake** development seed data.
- Never commit `.env`, passwords, access tokens, real files, PostgreSQL data directories, or production dumps.
- Use database migrations as the versioned source of truth for the schema.
- Record meaningful changes and commands in `LOGBOOK.md`.

## Next action

Externalize the development database credentials into `.env` / `.env.example`, add `.gitignore`, then generate the Spring Boot backend and configure its PostgreSQL connection.
