// Part 7 · The AI-Driven Software Factory on Microsoft · Starter Kit
// File: infra/lighthouse/atlantis-delegation.bicepparam
// Purpose: Parameter values for the Atlantis delegation. Replace every placeholder GUID with the real object IDs
//          from DaedalusForge's tenant before Atlantis deploys. Role definition IDs are the public IDs of Azure built-in roles.
// Guidelines: G-F21, G-F10
// Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
using './atlantis-delegation.bicep'

param mspOfferName = 'DaedalusForge AssetOps - Atlantis PaaS (SM2a)'
param mspOfferDescription = 'Deployment by the DaedalusForge release pipeline after Atlantis change approval (H4); just-in-time support by DaedalusForge engineers'
param managedByTenantId = '00000000-0000-0000-0000-000000000001'

param authorizations = [
  {
    // Deterministic release pipeline (service principal in DaedalusForge's tenant); never an agent identity
    principalId: '00000000-0000-0000-0000-000000000002'
    principalIdDisplayName: 'DaedalusForge AssetOps release pipeline'
    roleDefinitionId: 'b24988ac-6180-42a0-ab88-20f7382dd24c' // Contributor (built-in) - dedicated subscription only
  }
  {
    // Permanent Reader is required so that engineers can elevate in the portal
    principalId: '00000000-0000-0000-0000-000000000003'
    principalIdDisplayName: 'DaedalusForge AssetOps support engineers (read)'
    roleDefinitionId: 'acdd72a7-3385-48ef-bd42-f606fba81ae7' // Reader (built-in)
  }
]

param eligibleAuthorizations = [
  {
    principalId: '00000000-0000-0000-0000-000000000003'
    principalIdDisplayName: 'DaedalusForge AssetOps support engineers (just in time)'
    roleDefinitionId: 'b24988ac-6180-42a0-ab88-20f7382dd24c' // Contributor (built-in), eligible only
    justInTimeAccessPolicy: {
      multiFactorAuthProvider: 'Azure'
      maximumActivationDuration: 'PT4H' // allowed range PT30M to PT8H
      managedByTenantApprovers: [
        {
          principalId: '00000000-0000-0000-0000-000000000004'
          principalIdDisplayName: 'DaedalusForge F-OPS duty managers (approvers)'
        }
      ]
    }
  }
]
