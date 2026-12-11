#!/usr/bin/env bash
# Creates (or updates) the Entra ID app registration for the prototype.
#   - single-tenant SPA + API in one registration
#   - exposes api://<appId>/access_as_user (v2 tokens) and pre-authorises the SPA for it
#   - app roles Prize.Admin, Prize.Intake, Prize.Reviewer; only assigned users can sign in
#   - gives the signed-in user (or ADMIN_UPN) the Admin role
# Needs: az CLI signed in with rights to create app registrations (Application Developer or higher).
#
# Usage: APP_NAME="Zayed Prize AI Screening (prototype)" ./scripts/setup-entra.sh [redirect-origin ...]
#   e.g. ./scripts/setup-entra.sh http://localhost:7071 https://myapp.azurewebsites.net
# Prints ENTRA_CLIENT_ID and ENTRA_TENANT_ID. No secrets are created.
set -euo pipefail

APP_NAME="${APP_NAME:-Zayed Prize AI Screening (prototype)}"
ORIGINS=("$@"); [ ${#ORIGINS[@]} -eq 0 ] && ORIGINS=("http://localhost:7071")

# Fixed IDs so re-runs update rather than duplicate.
SCOPE_ID="6f2b7c1e-6a1d-4b55-9a0f-3c1d2e4f5a61"
ROLE_ADMIN_ID="b1f3a2c4-1d2e-4f5a-8b6c-7d8e9f0a1b21"
ROLE_INTAKE_ID="b1f3a2c4-1d2e-4f5a-8b6c-7d8e9f0a1b22"
ROLE_REVIEWER_ID="b1f3a2c4-1d2e-4f5a-8b6c-7d8e9f0a1b23"

TENANT_ID=$(az account show --query tenantId -o tsv)
APP_ID=$(az ad app list --display-name "$APP_NAME" --query "[0].appId" -o tsv)
if [ -z "$APP_ID" ]; then
  echo "Creating app registration '$APP_NAME'"
  APP_ID=$(az ad app create --display-name "$APP_NAME" --sign-in-audience AzureADMyOrg --query appId -o tsv)
else
  echo "Updating existing app registration '$APP_NAME' ($APP_ID)"
fi
OBJ_ID=$(az ad app show --id "$APP_ID" --query id -o tsv)

# Merge redirect URIs with any already registered.
EXISTING=$(az ad app show --id "$APP_ID" --query "spa.redirectUris" -o json)
NEW=$(printf '%s\n' "${ORIGINS[@]}" | sed 's:/*$::' | awk '{print $0"/redirect.html"; print $0"/"}' | python3 -c 'import sys,json; print(json.dumps(sys.stdin.read().split()))')
REDIRECTS=$(python3 -c 'import sys,json; a=json.loads(sys.argv[1] or "[]"); b=json.loads(sys.argv[2]); print(json.dumps(sorted(set(a)|set(b))))' "$EXISTING" "$NEW")

role() { # id value displayName description
  printf '{"id":"%s","value":"%s","displayName":"%s","description":"%s","allowedMemberTypes":["User"],"isEnabled":true}' "$1" "$2" "$3" "$4"
}

SCOPES=$(cat <<JSON
[{
  "id": "$SCOPE_ID", "value": "access_as_user", "type": "User", "isEnabled": true,
  "adminConsentDisplayName": "Use the Prize screening prototype",
  "adminConsentDescription": "Lets the web app call the Prize screening API as the signed-in user.",
  "userConsentDisplayName": "Use the Prize screening prototype",
  "userConsentDescription": "Lets the web app call the Prize screening API as you."
}]
JSON
)
BODY=$(cat <<JSON
{
  "identifierUris": ["api://$APP_ID"],
  "spa": {"redirectUris": $REDIRECTS},
  "api": {"requestedAccessTokenVersion": 2, "oauth2PermissionScopes": $SCOPES},
  "appRoles": [
    $(role "$ROLE_ADMIN_ID" Prize.Admin "Admin" "Manage users, settings and reopen decisions."),
    $(role "$ROLE_INTAKE_ID" Prize.Intake "Intake officer" "Submit applications and assign reviewers."),
    $(role "$ROLE_REVIEWER_ID" Prize.Reviewer "Reviewer" "Review AI findings, score and decide on assigned applications.")
  ]
}
JSON
)
az rest --method PATCH --uri "https://graph.microsoft.com/v1.0/applications/$OBJ_ID" --headers Content-Type=application/json --body "$BODY" >/dev/null
# Pre-authorise the SPA (same app) for its own scope, so users see no consent prompt.
# PATCH replaces the whole "api" object, so send the scopes again with it.
az rest --method PATCH --uri "https://graph.microsoft.com/v1.0/applications/$OBJ_ID" --headers Content-Type=application/json \
  --body "{\"api\":{\"requestedAccessTokenVersion\":2,\"oauth2PermissionScopes\":$SCOPES,\"preAuthorizedApplications\":[{\"appId\":\"$APP_ID\",\"delegatedPermissionIds\":[\"$SCOPE_ID\"]}]}}" >/dev/null

SP_ID=$(az ad sp list --filter "appId eq '$APP_ID'" --query "[0].id" -o tsv)
[ -z "$SP_ID" ] && SP_ID=$(az ad sp create --id "$APP_ID" --query id -o tsv)
az ad sp update --id "$SP_ID" --set appRoleAssignmentRequired=true

# Give the admin user the Admin, Intake and Reviewer roles.
if [ -n "${ADMIN_UPN:-}" ]; then USER_OID=$(az ad user show --id "$ADMIN_UPN" --query id -o tsv); else USER_OID=$(az ad signed-in-user show --query id -o tsv 2>/dev/null || true); fi
if [ -n "$USER_OID" ]; then
  for R in "$ROLE_ADMIN_ID" "$ROLE_INTAKE_ID" "$ROLE_REVIEWER_ID"; do
    az rest --method POST --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$SP_ID/appRoleAssignedTo" --headers Content-Type=application/json \
      --body "{\"principalId\":\"$USER_OID\",\"resourceId\":\"$SP_ID\",\"appRoleId\":\"$R\"}" >/dev/null 2>&1 || true
  done
  echo "Assigned Admin, Intake officer and Reviewer roles to $USER_OID"
fi

echo
echo "ENTRA_TENANT_ID=$TENANT_ID"
echo "ENTRA_CLIENT_ID=$APP_ID"
echo "Assign other people roles in Entra admin centre > Enterprise applications > $APP_NAME > Users and groups."
