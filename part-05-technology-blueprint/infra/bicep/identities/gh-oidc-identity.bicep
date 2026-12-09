// Part 5 · The AI-Driven Software Factory on Microsoft · Starter Kit
// File: infra/bicep/identities/gh-oidc-identity.bicep
// Purpose: One user-assigned managed identity per repository and environment, trusted by GitHub Actions OIDC
//          with an immutable subject – no client secrets in any pipeline.
// Guidelines: G-L2-4
// Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
//
// Read the immutable IDs first:
//   gh api orgs/daedalusforge --jq .id
//   gh api repos/daedalusforge/assetops-scheduling --jq .id
// Deploy (resource group scope):
//   az deployment group create -g rg-daedalusforge-identities -f infra/bicep/identities/gh-oidc-identity.bicep \
//     -p githubOwnerId=<owner-id> githubRepoId=<repo-id> environmentName=prod
// Migration: add the new credential first, run the workflow, then remove the old name-based credential.

targetScope = 'resourceGroup'

param location string = resourceGroup().location

@description('GitHub organisation (owner) name.')
param githubOwner string = 'daedalusforge'

@description('Immutable numeric owner ID: gh api orgs/<owner> --jq .id')
param githubOwnerId string

@description('Repository name.')
param githubRepo string = 'assetops-scheduling'

@description('Immutable numeric repository ID: gh api repos/<owner>/<repo> --jq .id')
param githubRepoId string

@description('GitHub Actions environment that may use this identity.')
@allowed([
  'build'
  'int'
  'prod'
  'baseline-read'
  'baseline-prod'
])
param environmentName string = 'prod'

@description('immutable-default = GitHub default immutable subject; id-template = organisation subject template with ID claims (see github/terraform/org-baseline.tf).')
@allowed([
  'immutable-default'
  'id-template'
])
param subjectFormat string = 'immutable-default'

@description('Optional: role definition GUID to grant on this resource group (least privilege). Leave empty to assign elsewhere.')
param roleDefinitionId string = ''

var subjectImmutable = 'repo:${githubOwner}@${githubOwnerId}/${githubRepo}@${githubRepoId}:environment:${environmentName}'
var subjectIdTemplate = 'repository_owner_id:${githubOwnerId}:repository_id:${githubRepoId}:environment:${environmentName}'

resource uami 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-gh-${githubRepo}-${environmentName}'
  location: location
  tags: {
    'sf-service-id': githubRepo
    'sf-guideline': 'G-L2-4'
  }
}

// Immutable subject: repo:<owner>@<owner_id>/<repo>@<repo_id>:environment:<env>
resource fic 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = {
  parent: uami
  name: 'gh-${githubRepo}-${environmentName}-immutable'
  properties: {
    issuer: 'https://token.actions.githubusercontent.com'
    subject: subjectFormat == 'immutable-default' ? subjectImmutable : subjectIdTemplate
    audiences: [
      'api://AzureADTokenExchange'
    ]
  }
}

resource roleAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(roleDefinitionId)) {
  name: guid(resourceGroup().id, uami.id, roleDefinitionId)
  properties: {
    principalId: uami.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleDefinitionId)
  }
}

@description('Store as repository or environment variable AZURE_CLIENT_ID – an identifier, not a secret.')
output clientId string = uami.properties.clientId
output principalId string = uami.properties.principalId
output subject string = fic.properties.subject
