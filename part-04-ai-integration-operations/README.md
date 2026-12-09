<!--
Part 4 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: README.md
Purpose: Overview, prerequisites and usage of the Part 4 Starter Kit.
Guidelines: G-A3, G-A4, G-A9, G-A10, G-A11, G-A12, G-A13, G-A14, G-L6-5, G-L10-3
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
-->

# Starter Kit – Part 4: AI in the Integration and Operations Factories

## Purpose

This kit turns Part 4 of the series "The AI-Driven Software Factory on Microsoft" into files you can adapt.
It covers both halves of the part:

- **Integration factory (assurance):** evaluations and indirect prompt injection tests for an AI assistant,
  an automated red-teaming scan, a trust-level policy (TL0–TL3) and a script that proposes the trust level
  and drafts the risk document, wired into one GitHub Actions workflow that stops at the human release decision.
- **Operations factory:** an operational envelope for Azure SRE Agent and the controls that enforce it outside
  the model – a narrow custom role, two Azure Policy definitions, a budget with an action group, a PreToolUse
  hook and a Microsoft Sentinel rule for automatic demotion.
- **Development factory:** the operability contract a product team ships with every release, with a runbook
  (SOP) skeleton.

All names (DaedalusForge, AssetOps, Litware, people, resource groups) are fictional. Values are illustrative.

## Prerequisites

- Azure subscription for the operations factory with Owner or User Access Administrator rights for the
  role and policy steps; Microsoft Sentinel on the operations Log Analytics workspace.
- Azure SRE Agent deployed for the service (start in Review mode); workspace-based Application Insights.
- Microsoft Foundry project for evaluations and red teaming; a judge model deployment; Python 3.10–3.13.
- Defender for Cloud with the Defender CSPM plan, threat protection for AI services and the AI model
  security component (preview) for third-party model scanning in Azure Machine Learning registries.
- GitHub Enterprise Cloud repository for the integration factory with self-hosted runners labelled `f-int`,
  OIDC federation to Azure, and protected environments `int-evaluation` and `release-h4`.
- Tools: Azure CLI 2.60 or later with Bicep, GitHub CLI 2.50 or later, jq, yq, Trivy, PyYAML.

## Files

| File | What it does | Guideline IDs | Used in example (deep dive) |
|---|---|---|---|
| `envelopes/ENV-SRE-assetops-scheduling.yaml` | Envelope of the SRE agent: task classes with levels, never-list, budgets, demotion, escalation | G-A1, G-A3, G-A4, G-A10, G-A13, G-A14 | 1 |
| `azure/roles/sre-agent-scheduling-a3.json` | Custom role with reversible actions only (restart, slot swap, autoscale, flags) | G-A3 | 2 |
| `azure/policy/deny-delete-prod-data.json` | Azure Policy `denyAction`: no deletion of production data stores and telemetry workspaces | G-A3 | 2 |
| `azure/policy/deny-autoscale-above-envelope.json` | Azure Policy `deny`: autoscale capacity above the envelope limit of 10 | G-A3 | 2 |
| `azure/bicep/sre-agent-budget.bicep` | Monthly budget and action group that alerts the envelope owner and calls the demotion workflow | G-A3, G-A14 | 3 |
| `sre/hooks/pretooluse_envelope_check.py` | PreToolUse hook: never-list, irreversible verbs (H5), scope, autoscale limit, action budget; `--self-test` | G-A4 | 4 |
| `detections/sentinel-demote-sre-agent.yaml` | Sentinel scheduled rule: 403/deny for the agent, hook denials, fast burn, telemetry gap | G-A14 | 5 |
| `policies/trust-levels.yaml` | Trust levels TL0–TL3: required evidence, AI thresholds, maximum operations autonomy | G-A10, G-A11, G-L6-5 | 6 |
| `assurance/datasets/assetops-copilot-eval.yaml` | Quality cases and indirect prompt injection cases with canaries for AssetOps Copilot | G-L6-5, G-A11, G-A12 | 7 |
| `assurance/evaluate_assetops_copilot.py` | Azure AI Evaluation SDK run: groundedness, relevance, XPIA; threshold check; `--offline` dry run | G-L6-5, G-A11 | 7 |
| `assurance/redteam_assetops_copilot.py` | AI Red Teaming Agent (preview) local scan incl. jailbreak and indirect attack; ASR gate | G-A11 | 8 |
| `assurance/assign_trust_level.py` | Proposes the trust level from evidence and drafts the risk document (A1); `--demo` | G-A10, G-A9 | 6 |
| `.github/workflows/f-int-ai-assurance.yml` | Integration-factory pipeline: provenance, SBOM, model scan, AI assurance, trust level, H4 environment | G-A10, G-A11, G-L6-5 | 9 |
| `templates/operability-contract.md` | Operability contract with SLOs, telemetry, eval sets, runbook (SOP) skeleton, rollback path | G-A9, G-A12, G-A13 | 10 |

JSON files carry no comments. `sre-agent-scheduling-a3.json` is an Azure custom role definition in the
format accepted by `az role definition create`; the two policy files are Azure Policy definitions in the
format accepted by `az policy definition create --rules` (use the `properties.policyRule` and
`properties.parameters` objects) or by policy-as-code tooling such as Enterprise Policy as Code.

## How to use

1. Copy the kit into your `factory-baseline` repository (see mapping below) and replace every
   `<angle-bracket>` placeholder and DaedalusForge name.
2. Adapt the envelope: service ID, resource groups, task classes, budgets, H5 deciders. Have the envelope
   owner and the autonomy board approve it by pull request.
3. Create and assign the custom role to the agent identity only, at the service resource group:
   `az role definition create --role-definition azure/roles/sre-agent-scheduling-a3.json`.
4. Create and assign both policy definitions at the production management group or subscription,
   for example `az policy definition create -n daedalusforge-deny-delete-prod-data --mode Indexed --rules <rule-file> --params <params-file>`.
5. Deploy the budget: `az deployment group create -g <agent-rg> -f azure/bicep/sre-agent-budget.bicep -p startDate=<yyyy-MM-01> governanceWebhookUrl=<url>`.
6. Add the hook to the custom agent (v2 YAML, `hooks.PreToolUse`, `type: command`, `failMode: block`) and run
   `python3 sre/hooks/pretooluse_envelope_check.py --self-test` in CI.
7. Import the Sentinel rule and attach an automation rule that runs your governance playbook
   (switch response plans to Review, open a pull request that documents the demotion).
8. In the integration factory, run `python3 assurance/evaluate_assetops_copilot.py ... --offline` once,
   then live; run the red-team script against a non-production environment; then enable the workflow.
9. Put `templates/operability-contract.md` into the golden-path template so that every service starts with it.

## Verify

- `python3 sre/hooks/pretooluse_envelope_check.py --self-test` prints six `ok` lines.
- `python3 assurance/assign_trust_level.py --policy policies/trust-levels.yaml --demo --out-dir demo` proposes
  TL2 and lists `readiness_gate_green` and `rollback_rehearsed` as missing for TL3.
- `python3 assurance/evaluate_assetops_copilot.py --dataset assurance/datasets/assetops-copilot-eval.yaml --policy policies/trust-levels.yaml --out-dir out --offline`
  exits 0 and writes `out/evaluation-summary.json`.
- With the role assigned, a delete or restore attempted by the agent identity returns HTTP 403 and appears as a
  row of the Sentinel rule within one query interval (game day).
- An autoscale write with a minimum of 12 is denied by Azure Policy (`RequestDisallowedByPolicy`).

## Map into factory-baseline

| Kit file | Suggested path in `factory-baseline` |
|---|---|
| `envelopes/ENV-SRE-assetops-scheduling.yaml` | `envelopes/f-ops/ENV-SRE-assetops-scheduling.yaml` |
| `azure/roles/sre-agent-scheduling-a3.json` | `infra/azure/roles/generated/sre-agent-scheduling-a3.json` |
| `azure/policy/deny-delete-prod-data.json` | `policies/azure/definitions/deny-delete-prod-data.json` |
| `azure/policy/deny-autoscale-above-envelope.json` | `policies/azure/definitions/deny-autoscale-above-envelope.json` |
| `azure/bicep/sre-agent-budget.bicep` | `infra/bicep/f-ops/sre-agent-budget.bicep` |
| `sre/hooks/pretooluse_envelope_check.py` | `agents/sre/hooks/pretooluse_envelope_check.py` |
| `detections/sentinel-demote-sre-agent.yaml` | `detections/sentinel/analytics/demote-sre-agent.yaml` |
| `policies/trust-levels.yaml` | `policies/assurance/trust-levels.yaml` |
| `assurance/datasets/assetops-copilot-eval.yaml` | product repository `assurance/datasets/` (delivered with the operability contract) |
| `assurance/evaluate_assetops_copilot.py` | `assurance/tools/evaluate_assistant.py` |
| `assurance/redteam_assetops_copilot.py` | `assurance/tools/redteam_assistant.py` |
| `assurance/assign_trust_level.py` | `assurance/tools/assign_trust_level.py` |
| `.github/workflows/f-int-ai-assurance.yml` | `.github/workflows/f-int-ai-assurance.yml` (integration-factory repository) |
| `templates/operability-contract.md` | `templates/golden-path/passport/operability-contract.md` |

## Disclaimer

Dates in the sample files are illustrative values around the status date. The DaedalusForge story in the articles counts in programme months instead (M0 = programme start), so the two are not meant to line up.

Illustrative samples for the blog series "The AI-Driven Software Factory on Microsoft" by Patrick Fontana.
Not an official Microsoft publication. Product names, API versions, CLI flags, SDK class names and metric
keys were checked against public documentation on 9 December 2026 where stated, but can change; several
building blocks are in preview. Test in a non-production environment first. Provided as is, without warranty.
