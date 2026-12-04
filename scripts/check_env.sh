
#!/usr/bin/env bash

# Sendix environment checker
set -e

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Load environment variables
source "$ROOT/scripts/env.sh"

echo "Checking Sendix environment..."

# Required variables
for var in POSTGRES_USER POSTGRES_PASSWORD POSTGRES_DB DB_PASSWORD; do
    if [[ -z "${!var:-}" ]]; then
        echo "[ERROR] $var is missing"
        exit 1
    fi
    echo "[OK] $var is defined"
done

# Verify password consistency
if [[ "$POSTGRES_PASSWORD" != "$DB_PASSWORD" ]]; then
    echo "[ERROR] PostgreSQL and Spring Boot passwords differ"
    exit 1
fi

echo "[OK] Password variables match"

# Verify PostgreSQL connectivity
if ! command -v psql >/dev/null 2>&1; then
    echo "[ERROR] psql is not installed"
    exit 1
fi

if PGPASSWORD="$DB_PASSWORD" psql \
    -h 127.0.0.1 \
    -p 5432 \
    -U "$POSTGRES_USER" \
    -d "$POSTGRES_DB" \
    -tAc "SELECT 1" >/dev/null 2>&1; then
    echo "[OK] PostgreSQL connection successful"
else
    echo "[ERROR] Cannot connect to PostgreSQL"
    exit 1
fi

echo "Sendix environment is ready!"
