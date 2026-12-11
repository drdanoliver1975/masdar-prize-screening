#!/usr/bin/env bash
# Deploys the prototype to Azure: infrastructure (Bicep), the Anthropic key (Key Vault) and the code.
# Needs: az CLI signed in to the target subscription, zip, python3.
#
# Required:  RESOURCE_GROUP, ENTRA_CLIENT_ID   (from scripts/setup-entra.sh)
# Optional:  LOCATION (default uaenorth), BASE_NAME (default zspproto), SUBSCRIPTION_ID,
#            ANTHROPIC_API_KEY (prompted for if not set; leave blank to keep the current secret or run simulated),
#            AI_MODEL, AI_EFFORT, AI_MODE, SKIP_INFRA=1, SKIP_CODE=1, UPDATE_REDIRECT=0
# Nothing secret is written to disk or to the repository.
set -euo pipefail
cd "$(dirname "$0")/.."

: "${RESOURCE_GROUP:?Set RESOURCE_GROUP}"
: "${ENTRA_CLIENT_ID:?Set ENTRA_CLIENT_ID (run scripts/setup-entra.sh first)}"
LOCATION="${LOCATION:-uaenorth}"
BASE_NAME="${BASE_NAME:-zspproto}"
[ -n "${SUBSCRIPTION_ID:-}" ] && az account set --subscription "$SUBSCRIPTION_ID"

if [[ "${ANTHROPIC_API_KEY:-}" == '$('* ]]; then ANTHROPIC_API_KEY=""; fi  # unset Azure DevOps variable
if [ -z "${ANTHROPIC_API_KEY+x}" ] && [ -t 0 ] && [ "${NO_KEY_PROMPT:-0}" != "1" ]; then
  read -r -s -p "Anthropic API key (blank = set it later in the app under Settings): " ANTHROPIC_API_KEY; echo
fi

if [ "${SKIP_INFRA:-0}" != "1" ]; then
  echo "==> Resource group $RESOURCE_GROUP ($LOCATION)"
  az group create -n "$RESOURCE_GROUP" -l "$LOCATION" -o none
  # Object ID and type of whoever runs this (person or pipeline identity), read from the ARM token: no Graph rights needed.
  read -r DEPLOYER_ID DEPLOYER_TYPE < <(az account get-access-token --query accessToken -o tsv | python3 -c '
import sys, json, base64
p = sys.stdin.read().strip().split(".")[1]; c = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
print(c["oid"], "ServicePrincipal" if c.get("idtyp") == "app" else "User")')
  echo "==> Infrastructure (infra/main.bicep)"
  az deployment group create -g "$RESOURCE_GROUP" -n zsp-infra -f infra/main.bicep -o none \
    -p baseName="$BASE_NAME" location="$LOCATION" entraClientId="$ENTRA_CLIENT_ID" \
       deployerPrincipalId="$DEPLOYER_ID" deployerPrincipalType="$DEPLOYER_TYPE" \
       aiModel="${AI_MODEL:-claude-opus-5-5}" aiEffort="${AI_EFFORT:-medium}" aiMode="${AI_MODE:-auto}"
fi

out() { az deployment group show -g "$RESOURCE_GROUP" -n zsp-infra --query "properties.outputs.$1.value" -o tsv; }
APP=$(out functionAppName); KV=$(out keyVaultName); URL=$(out appUrl)

if [ -n "${ANTHROPIC_API_KEY:-}" ]; then
  echo "==> Anthropic key -> Key Vault $KV"
  for i in 1 2 3 4 5 6; do # role assignments can take a minute to apply
    if printf '%s' "$ANTHROPIC_API_KEY" | az keyvault secret set --vault-name "$KV" -n anthropic-api-key --file /dev/stdin -o none 2>/dev/null; then break; fi
    [ "$i" = 6 ] && { echo "Could not write the secret. Check you have Key Vault Secrets Officer on $KV."; exit 1; }
    sleep 20
  done
fi

if [ "${SKIP_CODE:-0}" != "1" ]; then
  echo "==> Code -> $APP (remote build)"
  PKG=$(mktemp -d)/app.zip
  (cd api && zip -qr "$PKG" . -x 'local.settings.json' '.venv/*' '__pycache__/*' '*/__pycache__/*' '.python_packages/*')
  az functionapp deployment source config-zip -g "$RESOURCE_GROUP" -n "$APP" --src "$PKG" --build-remote true -o none
  rm -f "$PKG"
fi

az functionapp restart -g "$RESOURCE_GROUP" -n "$APP" -o none # picks up the Key Vault reference

if [ "${UPDATE_REDIRECT:-1}" = "1" ]; then
  echo "==> Sign-in redirect for $URL"
  OBJ=$(az ad app show --id "$ENTRA_CLIENT_ID" --query id -o tsv)
  CUR=$(az ad app show --id "$ENTRA_CLIENT_ID" --query "spa.redirectUris" -o json)
  NEW=$(python3 -c 'import sys,json; a=set(json.loads(sys.argv[1] or "[]")); a|={sys.argv[2]+"/redirect.html", sys.argv[2]+"/"}; print(json.dumps({"spa":{"redirectUris":sorted(a)}}))' "$CUR" "$URL")
  az rest --method PATCH --uri "https://graph.microsoft.com/v1.0/applications/$OBJ" --headers Content-Type=application/json --body "$NEW" -o none \
    || echo "Could not update the redirect URI (needs rights on the app registration). Add $URL/redirect.html as a SPA redirect URI."
fi

echo
echo "Deployed: $URL"
echo "Health:   $URL/api/config"
