// Part 7 · The AI-Driven Software Factory on Microsoft · Starter Kit
// File: infra/lighthouse/atlantis-delegation.bicep
// Purpose: Azure Lighthouse delegation of Atlantis's AssetOps subscription to DaedalusForge for PaaS deployment (SM2a):
//          a narrow permanent authorization for DaedalusForge's deterministic release pipeline, Reader for support,
//          and an eligible (just-in-time, PIM) Contributor authorization for support engineers. No agent identities.
//          Deployed by the CUSTOMER (Atlantis) at subscription scope; Atlantis can remove the delegation at any time.
// Guidelines: G-F21, G-F10, G-F20
// Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
//
// API version: Microsoft.ManagedServices/registrationDefinitions@2022-10-01 is the latest version in the
// template reference and includes eligibleAuthorizations (checked 2026-12-09). The Learn sample for eligible
// authorizations still uses 2020-02-01-preview. Verify the registrationAssignments version before use.
// Eligible authorizations need a Microsoft Entra ID Governance licence in the managing tenant (DaedalusForge),
// are not supported in national clouds, and cannot be used by service principals.
//
// Deploy (by Atlantis, in Atlantis's tenant):
//   az deployment sub create --location switzerlandnorth \
//     --template-file atlantis-delegation.bicep --parameters atlantis-delegation.bicepparam
targetScope = 'subscription'

@description('Offer name shown to Atlantis in Service providers')
param mspOfferName string

@description('Description shown to Atlantis')
param mspOfferDescription string

@description('Tenant ID of the managing tenant (DaedalusForge)')
param managedByTenantId string

@description('Permanent authorizations: principalId, principalIdDisplayName, roleDefinitionId')
param authorizations array

@description('Just-in-time authorizations: principalId, principalIdDisplayName, roleDefinitionId, justInTimeAccessPolicy')
param eligibleAuthorizations array

// Cheap guard against agent identities: DaedalusForge names agent identities "agent-..." (house rule). The quarterly
// review still compares every principalId against the inventory of agent identities in Microsoft Entra.
var allNames = concat(map(authorizations, a => toLower(a.principalIdDisplayName)), map(eligibleAuthorizations, e => toLower(e.principalIdDisplayName)))
var agentHits = filter(allNames, n => contains(n, 'agent-') || contains(n, 'copilot') || contains(n, 'sre agent'))

resource definition 'Microsoft.ManagedServices/registrationDefinitions@2022-10-01' = {
  name: guid(mspOfferName)
  properties: {
    registrationDefinitionName: mspOfferName
    description: mspOfferDescription
    managedByTenantId: managedByTenantId
    authorizations: authorizations
    eligibleAuthorizations: eligibleAuthorizations
  }
}

resource assignment 'Microsoft.ManagedServices/registrationAssignments@2022-10-01' = {
  name: guid(mspOfferName)
  properties: {
    registrationDefinitionId: definition.id
  }
}

@description('Must be empty; a non-empty list means an agent identity slipped into the delegation')
output agentIdentityFindings array = agentHits

output registrationDefinitionId string = definition.id
output delegatedSubscription string = subscription().subscriptionId
