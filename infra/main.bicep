// Zayed Sustainability Prize - AI screening prototype
// One resource group: storage (tables, blobs, queue), Key Vault (Anthropic key), App Insights and a
// Flex Consumption Function App that serves both the API and the UI. No secrets in this file:
// the Anthropic key lives only in Key Vault. An Admin saves it from the app's Settings screen (or the
// deploy script writes it), and the app reads it with its managed identity.

targetScope = 'resourceGroup'

@description('Short name used to build resource names, e.g. zspproto.')
@minLength(3)
@maxLength(12)
param baseName string = 'zspproto'

@description('Azure region. Flex Consumption is not offered in every region; check before choosing.')
param location string = resourceGroup().location

@description('Entra ID tenant that signs users in.')
param entraTenantId string = subscription().tenantId

@description('Application (client) ID of the app registration created by scripts/setup-entra.*')
param entraClientId string

@description('Claude model used for the analysis.')
param aiModel string = 'claude-opus-5-5'

@allowed(['low', 'medium', 'high', 'xhigh', 'max'])
param aiEffort string = 'medium'

@description('Planning budget per application analysis, in tokens (input + output).')
param aiTokenBudget int = 50000

@description('auto = Claude when the key is set, otherwise a labelled offline simulation. claude = fail if no key.')
@allowed(['auto', 'claude', 'simulated'])
param aiMode string = 'auto'

@description('Object ID of the person or pipeline identity that runs the deployment. It gets Key Vault Secrets Officer so it can set the Anthropic key. Leave empty to skip.')
param deployerPrincipalId string = ''

@allowed(['User', 'ServicePrincipal', 'Group'])
param deployerPrincipalType string = 'User'

@allowed([2048, 4096])
param instanceMemoryMB int = 2048

@minValue(40)
@maxValue(1000)
param maximumInstanceCount int = 40

param tags object = {
  workload: 'zayed-prize-ai-screening'
  environment: 'prototype'
}

var suffix = uniqueString(resourceGroup().id, baseName)
var storageName = toLower(take('${baseName}${suffix}', 24))
var kvName = take('${baseName}-kv-${suffix}', 24)
var appName = '${baseName}-func-${suffix}'
var planName = '${baseName}-plan-${suffix}'
var deployContainer = 'app-package'
var dataContainer = 'applications'
var queueName = 'analysis-jobs'
var tableNames = ['zspApplications', 'zspReviews', 'zspAudit', 'zspUsers', 'zspRuns']

// Built-in role definition IDs
var roles = {
  blobOwner: 'b7e6dc6d-f1e8-4753-8033-0f276bb0955b'
  queueContributor: '974c5e8b-45b9-4653-ba55-5f855dd0fb88'
  tableContributor: '0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3'
  kvSecretsOfficer: 'b86a8fe4-44ce-4948-aee5-eccb2c155cd7'
  metricsPublisher: '3913510d-42f4-4e42-8a64-420c390055eb'
}

// ---------------------------------------------------------------- monitoring
resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: '${baseName}-logs-${suffix}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: '${baseName}-ai-${suffix}'
  location: location
  kind: 'web'
  tags: tags
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logs.id
    DisableLocalAuth: true
  }
}

// ---------------------------------------------------------------- storage
resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  tags: tags
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: false // managed identity only
    supportsHttpsTrafficOnly: true
    defaultToOAuthAuthentication: true
  }
}

resource blobSvc 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
  properties: {
    deleteRetentionPolicy: { enabled: true, days: 7 }
  }
}

resource deployCt 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobSvc
  name: deployContainer
}

resource dataCt 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobSvc
  name: dataContainer
}

resource queueSvc 'Microsoft.Storage/storageAccounts/queueServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource queue 'Microsoft.Storage/storageAccounts/queueServices/queues@2023-05-01' = {
  parent: queueSvc
  name: queueName
}

resource tableSvc 'Microsoft.Storage/storageAccounts/tableServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource tables 'Microsoft.Storage/storageAccounts/tableServices/tables@2023-05-01' = [for t in tableNames: {
  parent: tableSvc
  name: t
}]

// ---------------------------------------------------------------- key vault
resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: kvName
  location: location
  tags: tags
  properties: {
    tenantId: subscription().tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
    publicNetworkAccess: 'Enabled'
  }
}

// ---------------------------------------------------------------- function app (Flex Consumption)
resource plan 'Microsoft.Web/serverfarms@2024-04-01' = {
  name: planName
  location: location
  kind: 'functionapp'
  tags: tags
  sku: { tier: 'FlexConsumption', name: 'FC1' }
  properties: { reserved: true }
}

resource app 'Microsoft.Web/sites@2024-04-01' = {
  name: appName
  location: location
  kind: 'functionapp,linux'
  tags: tags
  identity: { type: 'SystemAssigned' }
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    functionAppConfig: {
      deployment: {
        storage: {
          type: 'blobContainer'
          value: '${storage.properties.primaryEndpoints.blob}${deployContainer}'
          authentication: { type: 'SystemAssignedIdentity' }
        }
      }
      scaleAndConcurrency: {
        maximumInstanceCount: maximumInstanceCount
        instanceMemoryMB: instanceMemoryMB
      }
      runtime: { name: 'python', version: '3.11' }
    }
    siteConfig: {
      minTlsVersion: '1.2'
      ftpsState: 'Disabled'
      appSettings: [
        { name: 'AzureWebJobsStorage__accountName', value: storage.name }
        { name: 'AzureWebJobsStorage__credential', value: 'managedidentity' }
        { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: insights.properties.ConnectionString }
        { name: 'APPLICATIONINSIGHTS_AUTHENTICATION_STRING', value: 'Authorization=AAD' }
        { name: 'STORAGE_MODE', value: 'azure' }
        { name: 'STORAGE_ACCOUNT_NAME', value: storage.name }
        { name: 'BLOB_CONTAINER', value: dataContainer }
        { name: 'ANALYSIS_QUEUE', value: queueName }
        { name: 'TABLE_PREFIX', value: 'zsp' }
        { name: 'AUTH_MODE', value: 'entra' }
        { name: 'ENTRA_TENANT_ID', value: entraTenantId }
        { name: 'ENTRA_CLIENT_ID', value: entraClientId }
        { name: 'ENTRA_API_SCOPE', value: 'api://${entraClientId}/access_as_user' }
        { name: 'AI_MODE', value: aiMode }
        { name: 'AI_MODEL', value: aiModel }
        { name: 'AI_EFFORT', value: aiEffort }
        { name: 'AI_TOKEN_BUDGET', value: string(aiTokenBudget) }
        { name: 'KEY_VAULT_URL', value: kv.properties.vaultUri } // the app reads the Anthropic key here; Admins set it in Settings
      ]
    }
  }
}

// ---------------------------------------------------------------- role assignments
resource raBlob 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: storage
  name: guid(storage.id, app.id, roles.blobOwner)
  properties: { principalId: app.identity.principalId, principalType: 'ServicePrincipal', roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.blobOwner) }
}

resource raQueue 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: storage
  name: guid(storage.id, app.id, roles.queueContributor)
  properties: { principalId: app.identity.principalId, principalType: 'ServicePrincipal', roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.queueContributor) }
}

resource raTable 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: storage
  name: guid(storage.id, app.id, roles.tableContributor)
  properties: { principalId: app.identity.principalId, principalType: 'ServicePrincipal', roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.tableContributor) }
}

// Secrets Officer (not just User) so Admins can save, replace and remove the key from the Settings screen.
resource raKv 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: kv
  name: guid(kv.id, app.id, roles.kvSecretsOfficer)
  properties: { principalId: app.identity.principalId, principalType: 'ServicePrincipal', roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.kvSecretsOfficer) }
}

resource raMetrics 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: insights
  name: guid(insights.id, app.id, roles.metricsPublisher)
  properties: { principalId: app.identity.principalId, principalType: 'ServicePrincipal', roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.metricsPublisher) }
}

resource raDeployerKv 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(deployerPrincipalId)) {
  scope: kv
  name: guid(kv.id, deployerPrincipalId, roles.kvSecretsOfficer)
  properties: { principalId: deployerPrincipalId, principalType: deployerPrincipalType, roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roles.kvSecretsOfficer) }
}

output functionAppName string = app.name
output appUrl string = 'https://${app.properties.defaultHostName}'
output keyVaultName string = kv.name
output keyVaultUrl string = kv.properties.vaultUri
output storageAccountName string = storage.name
