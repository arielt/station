#!/bin/sh
set -eu

printf '%s' "${VAULT_DEV_ROOT_TOKEN_ID}" > /tmp/vault-token
chmod 600 /tmp/vault-token
token="${VAULT_DEV_ROOT_TOKEN_ID}"

# The vault may be shared with other projects and live outside this compose project.
echo "*** Waiting for ${VAULT_ADDR}"
until VAULT_TOKEN="$token" bao token lookup >/dev/null 2>&1; do
  sleep 1
done

# writeToFile opens the destination for rewrite; 0444 files from earlier
# renders cause "permission denied" on the next template cycle.
mkdir -p @DIRECTORIES@
chmod u+w @CHMOD_TARGETS@ 2>/dev/null || true

exec /usr/local/bin/docker-entrypoint.sh agent -config=/openbao/config/agent.hcl
