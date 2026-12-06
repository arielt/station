#!/bin/sh
set -eu

platform_path='@PLATFORM_PATH@'
app_vault_names='@APP_VAULT_NAMES@'

printf '%s' "${VAULT_DEV_ROOT_TOKEN_ID}" > /tmp/vault-token
chmod 600 /tmp/vault-token
token="${VAULT_DEV_ROOT_TOKEN_ID}"

# The vault may be shared with other projects and live outside this compose project.
echo "*** Waiting for ${VAULT_ADDR}"
until VAULT_TOKEN="$token" bao token lookup >/dev/null 2>&1; do
  sleep 1
done

bootstrap_app() {
  vault_name="$1"
  cat > /tmp/app-policy.hcl <<EOF
path "secret/data/${platform_path}" {
  capabilities = ["read"]
}
path "secret/metadata/${platform_path}" {
  capabilities = ["read"]
}
path "secret/data/${vault_name}" {
  capabilities = ["read"]
}
path "secret/metadata/${vault_name}" {
  capabilities = ["read"]
}
EOF
  VAULT_TOKEN="$token" bao policy write "$vault_name" /tmp/app-policy.hcl
  VAULT_TOKEN="$token" bao write "auth/approle/role/${vault_name}" \
    token_ttl=1h \
    token_max_ttl=24h \
    token_num_uses=0 \
    secret_id_ttl=0 \
    secret_id_num_uses=0 \
    token_policies="default,${vault_name}"

  role_id=$(VAULT_TOKEN="$token" bao read -field=role_id "auth/approle/role/${vault_name}/role-id")
  secret_id=$(VAULT_TOKEN="$token" bao write -f -field=secret_id "auth/approle/role/${vault_name}/secret-id")
  if ! VAULT_TOKEN="$token" bao kv patch "secret/${vault_name}" \
    approle_role_id="$role_id" \
    approle_secret_id="$secret_id"; then
    VAULT_TOKEN="$token" bao kv put "secret/${vault_name}" \
      approle_role_id="$role_id" \
      approle_secret_id="$secret_id"
  fi
}

if [ -n "$app_vault_names" ]; then
  if ! VAULT_TOKEN="$token" bao auth list -format=json 2>/dev/null | grep -q '"approle/"'; then
    # Another project's agent may enable it at the same time.
    VAULT_TOKEN="$token" bao auth enable approle || true
  fi
  for vault_name in $app_vault_names; do
    bootstrap_app "$vault_name"
  done
fi

# writeToFile opens the destination for rewrite; 0444 files from earlier
# renders cause "permission denied" on the next template cycle.
mkdir -p @DIRECTORIES@
chmod u+w @CHMOD_TARGETS@ 2>/dev/null || true

exec /usr/local/bin/docker-entrypoint.sh agent -config=/openbao/config/agent.hcl
