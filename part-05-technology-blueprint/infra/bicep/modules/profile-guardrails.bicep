// Part 5 · The AI-Driven Software Factory on Microsoft · Starter Kit
// File: infra/bicep/modules/profile-guardrails.bicep
// Purpose: Custom policy definitions (mode 'definitions', deployed once at mg-daedalusforge) and their assignments per
//          factory profile (mode 'assignments', deployed at mg-factory-platform, mg-f-dev, mg-f-int, mg-f-ops).
// Guidelines: G-L1-1, G-L2-7, G-L2-8, G-A7
// Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
//
// Notes: verify the policy aliases with `az provider show --namespace <namespace> --expand "resourceTypes/aliases"`.
// Assignment names at management-group scope are limited to 24 characters.

targetScope = 'managementGroup'

@description('definitions = create the custom policy definitions here; assignments = assign them at this scope.')
@allowed([
  'definitions'
  'assignments'
])
param mode string

@description('Management group that holds the custom policy definitions.')
param rootManagementGroupName string = 'mg-daedalusforge'

@description('Short profile name used in assignment names, for example f-ops.')
@maxLength(16)
param profileName string

@allowed([
  'DoNotEnforce'
  'Default'
])
param enforcementMode string = 'DoNotEnforce'

@allowed([
  'Audit'
  'Deny'
  'Disabled'
])
param privateNetworkEffect string = 'Deny'

@allowed([
  'Audit'
  'Deny'
  'Disabled'
])
param tagEffect string = 'Deny'

param allowedLocations array = [
  'switzerlandnorth'
  'switzerlandwest'
  'westeurope'
]

@description('Tag that links every resource to a service in the IP register (Part 1) and to its spec (Part 2).')
param serviceIdTagName string = 'sf-service-id'

var defPrivateName = 'daedalusforge-deny-public-network-access'
var defTagName = 'daedalusforge-require-service-id-tag'
var defLocationName = 'daedalusforge-allowed-locations'
var rootId = tenantResourceId('Microsoft.Management/managementGroups', rootManagementGroupName)

// ---------- definitions (G-L2-8, G-A7, G-L2-7) ----------

resource defPrivate 'Microsoft.Authorization/policyDefinitions@2023-04-01' = if (mode == 'definitions') {
  name: defPrivateName
  properties: {
    displayName: 'DaedalusForge baseline: no public network access on factory PaaS (G-L2-8)'
    policyType: 'Custom'
    mode: 'Indexed'
    metadata: {
      category: 'Factory baseline'
      guideline: 'G-L2-8'
      version: '1.0.0'
    }
    parameters: {
      effect: {
        type: 'String'
        allowedValues: [
          'Audit'
          'Deny'
          'Disabled'
        ]
        defaultValue: 'Deny'
      }
    }
    policyRule: {
      if: {
        anyOf: [
          {
            allOf: [
              { field: 'type', equals: 'Microsoft.ContainerRegistry/registries' }
              { field: 'Microsoft.ContainerRegistry/registries/publicNetworkAccess', notEquals: 'Disabled' }
            ]
          }
          {
            allOf: [
              { field: 'type', equals: 'Microsoft.KeyVault/vaults' }
              { field: 'Microsoft.KeyVault/vaults/publicNetworkAccess', notEquals: 'Disabled' }
            ]
          }
          {
            allOf: [
              { field: 'type', equals: 'Microsoft.CognitiveServices/accounts' }
              { field: 'Microsoft.CognitiveServices/accounts/publicNetworkAccess', notEquals: 'Disabled' }
            ]
          }
          {
            allOf: [
              { field: 'type', equals: 'Microsoft.Storage/storageAccounts' }
              { field: 'Microsoft.Storage/storageAccounts/publicNetworkAccess', notEquals: 'Disabled' }
            ]
          }
        ]
      }
      then: {
        effect: '[parameters(\'effect\')]'
      }
    }
  }
}

resource defTag 'Microsoft.Authorization/policyDefinitions@2023-04-01' = if (mode == 'definitions') {
  name: defTagName
  properties: {
    displayName: 'DaedalusForge baseline: require the service ID tag (G-A7)'
    policyType: 'Custom'
    mode: 'Indexed'
    metadata: {
      category: 'Factory baseline'
      guideline: 'G-A7'
      version: '1.0.0'
    }
    parameters: {
      tagName: {
        type: 'String'
        defaultValue: 'sf-service-id'
      }
      effect: {
        type: 'String'
        allowedValues: [
          'Audit'
          'Deny'
          'Disabled'
        ]
        defaultValue: 'Deny'
      }
    }
    policyRule: {
      if: {
        field: '[concat(\'tags[\', parameters(\'tagName\'), \']\')]'
        exists: 'false'
      }
      then: {
        effect: '[parameters(\'effect\')]'
      }
    }
  }
}

resource defLocation 'Microsoft.Authorization/policyDefinitions@2023-04-01' = if (mode == 'definitions') {
  name: defLocationName
  properties: {
    displayName: 'DaedalusForge baseline: allowed regions for factory resources (G-L2-7)'
    policyType: 'Custom'
    mode: 'Indexed'
    metadata: {
      category: 'Factory baseline'
      guideline: 'G-L2-7'
      version: '1.0.0'
    }
    parameters: {
      allowedLocations: {
        type: 'Array'
        defaultValue: allowedLocations
      }
    }
    policyRule: {
      if: {
        allOf: [
          { field: 'location', notIn: '[parameters(\'allowedLocations\')]' }
          { field: 'location', notEquals: 'global' }
        ]
      }
      then: {
        effect: 'deny'
      }
    }
  }
}

// ---------- assignments per profile ----------

resource assignPrivate 'Microsoft.Authorization/policyAssignments@2023-04-01' = if (mode == 'assignments') {
  name: 'pna-${profileName}'
  properties: {
    displayName: 'Private by default (G-L2-8) – ${profileName}'
    policyDefinitionId: extensionResourceId(rootId, 'Microsoft.Authorization/policyDefinitions', defPrivateName)
    enforcementMode: enforcementMode
    parameters: {
      effect: {
        value: privateNetworkEffect
      }
    }
    nonComplianceMessages: [
      {
        message: 'Public network access is not allowed for factory resources. See guideline G-L2-8 in factory-baseline.'
      }
    ]
  }
}

resource assignTag 'Microsoft.Authorization/policyAssignments@2023-04-01' = if (mode == 'assignments') {
  name: 'tag-${profileName}'
  properties: {
    displayName: 'Require ${serviceIdTagName} (G-A7) – ${profileName}'
    policyDefinitionId: extensionResourceId(rootId, 'Microsoft.Authorization/policyDefinitions', defTagName)
    enforcementMode: enforcementMode
    parameters: {
      tagName: {
        value: serviceIdTagName
      }
      effect: {
        value: tagEffect
      }
    }
    nonComplianceMessages: [
      {
        message: 'Missing tag ${serviceIdTagName}. See guideline G-A7 in factory-baseline.'
      }
    ]
  }
}

resource assignLocation 'Microsoft.Authorization/policyAssignments@2023-04-01' = if (mode == 'assignments') {
  name: 'loc-${profileName}'
  properties: {
    displayName: 'Allowed regions (G-L2-7) – ${profileName}'
    policyDefinitionId: extensionResourceId(rootId, 'Microsoft.Authorization/policyDefinitions', defLocationName)
    enforcementMode: enforcementMode
    parameters: {
      allowedLocations: {
        value: allowedLocations
      }
    }
    nonComplianceMessages: [
      {
        message: 'Region not allowed for factory resources. See guideline G-L2-7 in factory-baseline.'
      }
    ]
  }
}

output assignmentNames array = mode == 'assignments' ? [
  'pna-${profileName}'
  'tag-${profileName}'
  'loc-${profileName}'
] : []
