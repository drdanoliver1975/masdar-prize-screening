#Requires -Version 7
<#
.SYNOPSIS
  Creates (or updates) the Entra ID app registration for the Prize screening prototype.
.DESCRIPTION
  Single-tenant SPA + API registration: exposes api://<appId>/access_as_user (v2 tokens), pre-authorises
  the SPA, defines app roles Prize.Admin / Prize.Intake / Prize.Reviewer, requires role assignment, and
  gives the signed-in user (or -AdminUpn) all three roles. Creates no secrets.
.EXAMPLE
  ./scripts/setup-entra.ps1 -RedirectOrigins http://localhost:7071
#>
param(
  [string]$AppName = "Zayed Prize AI Screening (prototype)",
  [string[]]$RedirectOrigins = @("http://localhost:7071"),
  [string]$AdminUpn = ""
)
$ErrorActionPreference = "Stop"

$ScopeId = "6f2b7c1e-6a1d-4b55-9a0f-3c1d2e4f5a61"
$Roles = @(
  @{ id = "b1f3a2c4-1d2e-4f5a-8b6c-7d8e9f0a1b21"; value = "Prize.Admin";    displayName = "Admin";          description = "Manage users, settings and reopen decisions." },
  @{ id = "b1f3a2c4-1d2e-4f5a-8b6c-7d8e9f0a1b22"; value = "Prize.Intake";   displayName = "Intake officer"; description = "Submit applications and assign reviewers." },
  @{ id = "b1f3a2c4-1d2e-4f5a-8b6c-7d8e9f0a1b23"; value = "Prize.Reviewer"; displayName = "Reviewer";       description = "Review AI findings, score and decide on assigned applications." }
) | ForEach-Object { $_ + @{ allowedMemberTypes = @("User"); isEnabled = $true } }

function Patch-App($objId, $body) {
  $tmp = New-TemporaryFile
  ($body | ConvertTo-Json -Depth 10) | Set-Content -Path $tmp -Encoding utf8
  az rest --method PATCH --uri "https://graph.microsoft.com/v1.0/applications/$objId" --headers Content-Type=application/json --body "@$tmp" | Out-Null
  Remove-Item $tmp
}

$tenantId = az account show --query tenantId -o tsv
$appId = az ad app list --display-name $AppName --query "[0].appId" -o tsv
if (-not $appId) {
  Write-Host "Creating app registration '$AppName'"
  $appId = az ad app create --display-name $AppName --sign-in-audience AzureADMyOrg --query appId -o tsv
} else { Write-Host "Updating existing app registration '$AppName' ($appId)" }
$objId = az ad app show --id $appId --query id -o tsv

$existing = @(az ad app show --id $appId --query "spa.redirectUris" -o json | ConvertFrom-Json)
$redirects = @($existing) + ($RedirectOrigins | ForEach-Object { $o = $_.TrimEnd('/'); "$o/redirect.html"; "$o/" }) | Where-Object { $_ } | Sort-Object -Unique

$scopes = @(@{
  id = $ScopeId; value = "access_as_user"; type = "User"; isEnabled = $true
  adminConsentDisplayName = "Use the Prize screening prototype"
  adminConsentDescription = "Lets the web app call the Prize screening API as the signed-in user."
  userConsentDisplayName  = "Use the Prize screening prototype"
  userConsentDescription  = "Lets the web app call the Prize screening API as you."
})
Patch-App $objId @{
  identifierUris = @("api://$appId")
  spa = @{ redirectUris = @($redirects) }
  api = @{ requestedAccessTokenVersion = 2; oauth2PermissionScopes = $scopes }
  appRoles = $Roles
}
# PATCH replaces the whole "api" object, so send the scopes again with the pre-authorisation.
Patch-App $objId @{ api = @{ requestedAccessTokenVersion = 2; oauth2PermissionScopes = $scopes
  preAuthorizedApplications = @(@{ appId = $appId; delegatedPermissionIds = @($ScopeId) }) } }

$spId = az ad sp list --filter "appId eq '$appId'" --query "[0].id" -o tsv
if (-not $spId) { $spId = az ad sp create --id $appId --query id -o tsv }
az ad sp update --id $spId --set appRoleAssignmentRequired=true | Out-Null

$userOid = if ($AdminUpn) { az ad user show --id $AdminUpn --query id -o tsv } else { az ad signed-in-user show --query id -o tsv 2>$null }
if ($userOid) {
  foreach ($r in $Roles) {
    $tmp = New-TemporaryFile
    (@{ principalId = $userOid; resourceId = $spId; appRoleId = $r.id } | ConvertTo-Json) | Set-Content $tmp -Encoding utf8
    az rest --method POST --uri "https://graph.microsoft.com/v1.0/servicePrincipals/$spId/appRoleAssignedTo" --headers Content-Type=application/json --body "@$tmp" 2>$null | Out-Null
    Remove-Item $tmp
  }
  Write-Host "Assigned Admin, Intake officer and Reviewer roles to $userOid"
}

Write-Host ""
Write-Host "ENTRA_TENANT_ID=$tenantId"
Write-Host "ENTRA_CLIENT_ID=$appId"
Write-Host "Assign other people roles in Entra admin centre > Enterprise applications > $AppName > Users and groups."
