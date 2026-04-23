#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

POSTGRES_DSN=${POSTGRES_DSN:-postgresql://asset_user:asset_pass@localhost:5432/asset_registry}
SQL_FILE="sql/asset_registry.sql"

if ! command -v psql >/dev/null 2>&1; then
  echo "psql not found; please install PostgreSQL client" >&2
  exit 1
fi

if [ ! -f "$SQL_FILE" ]; then
  echo "SQL file not found: $SQL_FILE" >&2
  exit 1
fi

echo "Applying schema to $POSTGRES_DSN"
psql "$POSTGRES_DSN" -f "$SQL_FILE"
echo "Schema applied"
