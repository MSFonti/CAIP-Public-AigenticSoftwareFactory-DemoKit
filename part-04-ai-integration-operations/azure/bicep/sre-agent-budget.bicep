// Part 4 · The AI-Driven Software Factory on Microsoft · Starter Kit
// File: azure/bicep/sre-agent-budget.bicep
// Purpose: Cost budget for the resource group that hosts the SaaS SRE agent, with an action group
//          that alerts the envelope owner and calls the governance workflow, which demotes the
//          agent to Review mode (A2) when actual spend reaches 100 %. Token budgets per agent live
//          in the AI gateway; this file is the monetary backstop named in the envelope.
// Guidelines: G-A3, G-A14, G-L10-3
// Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
// Deploy: az deployment group create -g rg-sre-agent-saas -f sre-agent-budget.bicep -p startDate=2026-12-01

targetScope = 'resourceGroup'

@description('Monthly budget in the billing currency (CHF for DaedalusForge). Mirrors budgets.monthly_cost_chf in the envelope.')
param monthlyBudget int = 1500

@description('First day of the budget period, format yyyy-MM-dd. Must be the first of a month.')
param startDate string

@description('Envelope owner who receives budget alerts.')
param envelopeOwnerEmail string = 'sofia.brunner@daedalusforge.example'

@description('HTTPS endpoint of the governance workflow that switches response plans to Review (demotion only).')
@secure()
param governanceWebhookUrl string

@description('Envelope ID used in names and tags.')
param envelopeId string = 'ENV-SRE-assetops-scheduling'

var tags = {
  'sf-envelope': envelopeId
  'sf-factory-profile': 'F-OPS'
  'sf-guideline': 'G-A3'
}

resource ag 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: 'ag-${toLower(envelopeId)}-budget'
  location: 'global'
  tags: tags
  properties: {
    groupShortName: 'sreBudget'
    enabled: true
    emailReceivers: [
      {
        name: 'envelope-owner'
        emailAddress: envelopeOwnerEmail
        useCommonAlertSchema: true
      }
    ]
    webhookReceivers: [
      {
        name: 'governance-demotion'
        serviceUri: governanceWebhookUrl
        useCommonAlertSchema: true
      }
    ]
  }
}

resource budget 'Microsoft.Consumption/budgets@2023-11-01' = {
  name: 'budget-${toLower(envelopeId)}'
  properties: {
    category: 'Cost'
    amount: monthlyBudget
    timeGrain: 'Monthly'
    timePeriod: {
      startDate: startDate
    }
    notifications: {
      forecast90: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 90
        thresholdType: 'Forecasted'
        contactEmails: [
          envelopeOwnerEmail
        ]
        contactGroups: []
      }
      actual100: {
        enabled: true
        operator: 'GreaterThanOrEqualTo'
        threshold: 100
        thresholdType: 'Actual'
        contactEmails: [
          envelopeOwnerEmail
        ]
        contactGroups: [
          ag.id
        ]
      }
    }
  }
}

output actionGroupId string = ag.id
output budgetName string = budget.name
