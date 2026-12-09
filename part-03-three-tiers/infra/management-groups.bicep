// Part 3 · The AI-Driven Software Factory on Microsoft · Starter Kit
// File: infra/management-groups.bicep
// Purpose: One management group per factory profile and one per operations instance:
//          mg-daedalusforge -> mg-f-dev, mg-f-int, mg-f-ops -> mg-ops-ch-saas, mg-ops-atlantis, mg-ops-ottalla.
//          Optional placement of existing subscriptions. Deploy at the parent management group.
// Guidelines: G-L2-7, G-F15, G-F17
// Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
//
// Deploy (what-if first, in every pull request):
//   az deployment mg what-if --management-group-id <parent-management-group-id> \
//     --location switzerlandnorth --template-file infra/management-groups.bicep \
//     --parameters parentManagementGroupId=<parent-management-group-id>
//   az deployment mg create  (same arguments)
// Add an operations instance only where the split decision (tools/split_decision.py) names a trigger.

targetScope = 'managementGroup'

@description('Existing parent management group ID, for example the tenant root group or the ALZ intermediate root.')
param parentManagementGroupId string

@description('Prefix of the producer, used for the top-level factory group.')
param prefix string = 'daedalusforge'

@description('Operations instances. Each one exists because a split trigger applies (decision record per instance).')
param opsInstances array = [
  {
    name: 'mg-ops-ch-saas'
    displayName: 'F-OPS ops-ch-saas - SaaS production CH and EU (autonomy split by recorded decision)'
  }
  {
    name: 'mg-ops-atlantis'
    displayName: 'F-OPS ops-atlantis - DaedalusForge side of the Atlantis Healthcare PaaS instance (change of owner and regulatory role)'
  }
  {
    name: 'mg-ops-ottalla'
    displayName: 'F-OPS ops-ottalla - DaedalusForge side of the Ottalla Utilities edition (restricted trust zone)'
  }
]

@description('Subscription placement, for example [{ subscriptionId: "<subscription-id>", managementGroup: "mg-f-dev" }].')
param placements array = []

resource mgFactory 'Microsoft.Management/managementGroups@2023-04-01' = {
  scope: tenant()
  name: 'mg-${prefix}'
  properties: {
    displayName: 'DaedalusForge software factory (shared kernel baseline)'
    details: {
      parent: {
        id: tenantResourceId('Microsoft.Management/managementGroups', parentManagementGroupId)
      }
    }
  }
}

resource mgDev 'Microsoft.Management/managementGroups@2023-04-01' = {
  scope: tenant()
  name: 'mg-f-dev'
  properties: {
    displayName: 'F-DEV - runners, development and ephemeral environments, coding agents'
    details: {
      parent: {
        id: mgFactory.id
      }
    }
  }
}

resource mgInt 'Microsoft.Management/managementGroups@2023-04-01' = {
  scope: tenant()
  name: 'mg-f-int'
  properties: {
    displayName: 'F-INT - intake runners, trusted registry, release signing, validation environments'
    details: {
      parent: {
        id: mgFactory.id
      }
    }
  }
}

resource mgOps 'Microsoft.Management/managementGroups@2023-04-01' = {
  scope: tenant()
  name: 'mg-f-ops'
  properties: {
    displayName: 'F-OPS - all operations instances (strictest policies)'
    details: {
      parent: {
        id: mgFactory.id
      }
    }
  }
}

resource mgOpsInstances 'Microsoft.Management/managementGroups@2023-04-01' = [for ops in opsInstances: {
  scope: tenant()
  name: ops.name
  properties: {
    displayName: ops.displayName
    details: {
      parent: {
        id: mgOps.id
      }
    }
  }
}]

resource placement 'Microsoft.Management/managementGroups/subscriptions@2023-04-01' = [for p in placements: {
  scope: tenant()
  name: '${p.managementGroup}/${p.subscriptionId}'
  dependsOn: [
    mgDev
    mgInt
    mgOpsInstances
  ]
}]

output factoryGroupId string = mgFactory.id
output devGroupId string = mgDev.id
output intGroupId string = mgInt.id
output opsGroupId string = mgOps.id
output opsInstanceGroupIds array = [for (ops, i) in opsInstances: mgOpsInstances[i].id]
