#!/usr/bin/env bash

SENDIX_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ ! -f "$SENDIX_ROOT/.env" ]]; then
    echo "Error: .env file not found."
    return 1
fi

source "$SENDIX_ROOT/.env"

export POSTGRES_USER
export POSTGRES_PASSWORD
export POSTGRES_DB
export DB_PASSWORD

echo " > Sendix environment variables loaded"
