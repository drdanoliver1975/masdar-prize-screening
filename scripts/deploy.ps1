#Requires -Version 7
<#
.SYNOPSIS
  Deploys the Prize screening prototype to Azure: Bicep infrastructure, the Anthropic key (Key Vault) and the code.
.EXAMPLE
  ./scripts/deploy.ps1 -ResourceGroup rg-zsp-proto -EntraClientId <appId>
  (prompts for the Anthropic API key; nothing secret is written to disk or the repository)
#>
param(
  [Parameter(Mandatory)] [string]$ResourceGroup,
  [Parameter(Mandatory)] [string]$EntraClientId,
  [string]$Location = "uaenorth",
  [string]$BaseName = "zspproto",
  [string]$SubscriptionId = "",
  [string]$AiModel = "claude-opus-5-5",
  [ValidateSet("low","medium","high","xhigh","max")] [string]$AiEffort = "medium",
  [ValidateSet("auto","claude","simulated")] [string]$AiMode = "auto",
  [switch]$SkipInfra, [switch]$SkipCode, [switch]$NoRedirectUpdate,
  [switch]$NoKeyPrompt   # set the key later in the app (Criteria and AI settings)
)
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
if ($SubscriptionId) { az account set --subscription $SubscriptionId }

$key = $env:ANTHROPIC_API_KEY
if (-not $key -and -not $NoKeyPrompt) {
  $sec = Read-Host "Anthropic API key (blank = set it later in the app under Settings)" -AsSecureString
  $key = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec))
}

if (-not $SkipInfra) {
  Write-Host "==> Resource group $ResourceGroup ($Location)"
  az group create -n $ResourceGroup -l $Location -o none
  # Object ID and type of whoever runs this, read from the ARM token: no Graph rights needed.
  $tok = (az account get-access-token --query accessToken -o tsv).Split('.')[1].Replace('-', '+').Replace('_', '/')
  $tok += '=' * ((4 - $tok.Length % 4) % 4)
  $claims = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($tok)) | ConvertFrom-Json
  $deployer = $claims.oid; $dtype = if ($claims.idtyp -eq 'app') { 'ServicePrincipal' } else { 'User' }
  Write-Host "==> Infrastructure (infra/main.bicep)"
  az deployment group create -g $ResourceGroup -n zsp-infra -f "$root/infra/main.bicep" -o none `
    -p baseName=$BaseName location=$Location entraClientId=$EntraClientId deployerPrincipalId=$deployer deployerPrincipalType=$dtype `
       aiModel=$AiModel aiEffort=$AiEffort aiMode=$AiMode
  if ($LASTEXITCODE) { throw "Infrastructure deployment failed" }
}

function Out-Val($n) { az deployment group show -g $ResourceGroup -n zsp-infra --query "properties.outputs.$n.value" -o tsv }
$app = Out-Val functionAppName; $kv = Out-Val keyVaultName; $url = Out-Val appUrl

if ($key) {
  Write-Host "==> Anthropic key -> Key Vault $kv"
  $tmp = New-TemporaryFile
  try {
    [IO.File]::WriteAllText($tmp, $key)
    for ($i = 1; $i -le 6; $i++) {
      az keyvault secret set --vault-name $kv -n anthropic-api-key --file $tmp -o none 2>$null
      if (-not $LASTEXITCODE) { break }
      if ($i -eq 6) { throw "Could not write the secret. Check you have Key Vault Secrets Officer on $kv." }
      Start-Sleep 20
    }
  } finally { Remove-Item $tmp -Force }
}

if (-not $SkipCode) {
  Write-Host "==> Code -> $app (remote build)"
  $pkg = Join-Path ([IO.Path]::GetTempPath()) "zsp-app.zip"
  if (Test-Path $pkg) { Remove-Item $pkg }
  $stage = Join-Path ([IO.Path]::GetTempPath()) ("zsp-" + [guid]::NewGuid())
  robocopy "$root/api" $stage /E /XD __pycache__ .venv .python_packages /XF local.settings.json | Out-Null
  Compress-Archive -Path "$stage/*" -DestinationPath $pkg
  Remove-Item $stage -Recurse -Force
  az functionapp deployment source config-zip -g $ResourceGroup -n $app --src $pkg --build-remote true -o none
  Remove-Item $pkg
}

az functionapp restart -g $ResourceGroup -n $app -o none

if (-not $NoRedirectUpdate) {
  Write-Host "==> Sign-in redirect for $url"
  & "$PSScriptRoot/setup-entra.ps1" -AppName (az ad app show --id $EntraClientId --query displayName -o tsv) -RedirectOrigins @($url) | Out-Null
}

Write-Host ""
Write-Host "Deployed: $url"
Write-Host "Health:   $url/api/config"
