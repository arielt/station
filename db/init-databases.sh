#!/bin/sh
set -eu

# Without arguments: postgres docker-entrypoint-initdb.d hook (first start only).
# With --wait: one-shot run against a shared instance on every deploy.
if [ "${1:-}" = "--wait" ]; then
  until [ -s /run/secrets/db_password ]; do sleep 1; done
  PGPASSWORD=$(cat /run/secrets/db_password)
  export PGPASSWORD
  until pg_isready --quiet; do sleep 1; done
fi

psql -v ON_ERROR_STOP=1 --username "${POSTGRES_USER:-postgres}" --dbname postgres <<'SQL'
@STATEMENTS@
SQL
