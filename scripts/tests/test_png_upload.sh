#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FIXTURE="${1:-/tmp/sendix-fixtures/sample.png}"
[[ -f "$FIXTURE" ]] || { echo "Missing PNG fixture: $FIXTURE" >&2; exit 2; }
exec bash "$ROOT/scripts/tests/test_package_files_e2e.sh" "$FIXTURE"
