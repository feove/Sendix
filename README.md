# Sendix

Sendix is a web application for transferring text and small files between two devices over the Internet, without creating an account.

A sender prepares a package, receives a temporary pairing code, and shares it with the receiver. Both devices confirm the connection before the package is uploaded and made available for download. Transfers expire automatically.

## Stack

- Java / Spring Boot
- PostgreSQL / Spring Data JPA / Flyway
- Docker Compose
- Web frontend (planned)

## Local development

Requires Docker and a compatible Java JDK.

```bash
cp .env.example .env
# Edit .env for your local PostgreSQL credentials.
source scripts/env.sh
docker compose up -d
cd backend
./mvnw spring-boot:run
```

The backend listens on `http://localhost:8080` by default. The current application is an early backend prototype; the SEND/RECEIVE flow is not yet implemented.

See [PLAN.md](PLAN.md) for the roadmap and [LOGBOOK.md](LOGBOOK.md) for development notes.
