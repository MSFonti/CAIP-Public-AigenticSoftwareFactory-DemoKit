// Part 5 · The AI-Driven Software Factory on Microsoft · Starter Kit
// File: infra/bicep/management-groups.bicep
// Purpose: Management-group tree with one landing zone per factory profile (mg-daedalusforge -> mg-f-dev, mg-f-int, mg-f-ops)
//          and guardrail policies per profile, audit first.
// Guidelines: G-L2-1, G-L2-7, G-L2-8, G-A7
// Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
//
// Deploy (tenant scope, needs Management Group Contributor at the tenant root group):
//   az deployment tenant what-if --location switzerlandnorth \
//     --template-file infra/bicep/management-groups.bicep --parameters tenantRootGroupId=<tenant-id>
//   az deployment tenant create  --location switzerlandnorth \
//     --template-file infra/bicep/management-groups.bicep --parameters tenantRootGroupId=<tenant-id>

targetScope = 'tenant'

@description('Name of the intermediate root management group for the factory.')
param rootName string = 'mg-daedalusforge'

@description('Display name of the intermediate root management group.')
param rootDisplayName string = 'DaedalusForge'

@description('ID of the tenant root group (equals the Microsoft Entra tenant ID).')
param tenantRootGroupId string

@description('One child group under mg-f-ops per operations factory instance.')
param opsInstances array = [
  'ch-saas'
  'atlantis'
  'ottalla'
]

@description('DoNotEnforce = audit only. Switch to Default with a MAJOR baseline version.')
@allowed([
  'DoNotEnforce'
  'Default'
])
param enforcementMode string = 'DoNotEnforce'

@description('Azure regions allowed for factory resources.')
param allowedLocations array = [
  'switzerlandnorth'
  'switzerlandwest'
  'westeurope'
]

var childGroups = [
  {
    name: 'mg-platform'
    displayName: 'Platform (identity, management, connectivity, security)'
  }
  {
    name: 'mg-factory-platform'
    displayName: 'Factory platform (registry, vaults, signing, AI gateway, evidence)'
  }
  {
    name: 'mg-f-dev'
    displayName: 'F-DEV development factory'
  }
  {
    name: 'mg-f-int'
    displayName: 'F-INT integration and assurance factory'
  }
  {
    name: 'mg-f-ops'
    displayName: 'F-OPS operations factories'
  }
  {
    name: 'mg-sandbox'
    displayName: 'Sandbox (no production data, no connectivity to factory)'
  }
]

// Private-by-default effect per profile: development may audit, everything else denies.
var profiles = [
  {
    mg: 'mg-factory-platform'
    profile: 'factory-platform'
    privateNetworkEffect: 'Deny'
    tagEffect: 'Deny'
  }
  {
    mg: 'mg-f-dev'
    profile: 'f-dev'
    privateNetworkEffect: 'Audit'
    tagEffect: 'Audit'
  }
  {
    mg: 'mg-f-int'
    profile: 'f-int'
    privateNetworkEffect: 'Deny'
    tagEffect: 'Deny'
  }
  {
    mg: 'mg-f-ops'
    profile: 'f-ops'
    privateNetworkEffect: 'Deny'
    tagEffect: 'Deny'
  }
]

resource root 'Microsoft.Management/managementGroups@2023-04-01' = {
  name: rootName
  properties: {
    displayName: rootDisplayName
    details: {
      parent: {
        id: tenantResourceId('Microsoft.Management/managementGroups', tenantRootGroupId)
      }
    }
  }
}

resource groups 'Microsoft.Management/managementGroups@2023-04-01' = [for g in childGroups: {
  name: g.name
  properties: {
    displayName: g.displayName
    details: {
      parent: {
        id: root.id
      }
    }
  }
}]

resource opsGroups 'Microsoft.Management/managementGroups@2023-04-01' = [for instance in opsInstances: {
  name: 'mg-f-ops-${instance}'
  properties: {
    displayName: 'F-OPS instance ${instance}'
    details: {
      parent: {
        id: tenantResourceId('Microsoft.Management/managementGroups', 'mg-f-ops')
      }
    }
  }
  dependsOn: [
    groups
  ]
}]

// Policy definitions live at the intermediate root so every child group can assign them.
module definitions 'modules/profile-guardrails.bicep' = {
  name: 'daedalusforge-policy-definitions'
  scope: managementGroup(rootName)
  params: {
    mode: 'definitions'
    rootManagementGroupName: rootName
    profileName: 'root'
    allowedLocations: allowedLocations
  }
  dependsOn: [
    root
  ]
}

module guardrails 'modules/profile-guardrails.bicep' = [for p in profiles: {
  name: 'daedalusforge-guardrails-${p.profile}'
  scope: managementGroup(p.mg)
  params: {
    mode: 'assignments'
    rootManagementGroupName: rootName
    profileName: p.profile
    enforcementMode: enforcementMode
    privateNetworkEffect: p.privateNetworkEffect
    tagEffect: p.tagEffect
    allowedLocations: allowedLocations
  }
  dependsOn: [
    definitions
    groups
  ]
}]

output rootManagementGroupId string = root.id
output operationsInstanceGroups array = [for (instance, i) in opsInstances: opsGroups[i].name]
