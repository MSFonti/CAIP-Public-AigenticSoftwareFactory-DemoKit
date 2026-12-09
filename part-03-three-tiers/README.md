# Starter Kit – Part 3: Three Tiers (development, integration and operations factories)

Part 3 of the blog series "The AI-Driven Software Factory on Microsoft". Article: `03_Three-Tier-Factory-Model_EN.md`; full walk-through: `03_Three-Tier-Factory-Model_Deep-Dive_EN.md`.

DaedalusForge and all partner and customer names in these files are fictional. All values (digests, IDs, dates) are illustrative.

## Purpose

These files help you decide when one factory with logical separation is enough and, where a trigger applies, how to run separate instances that hand over safely:

- a split-decision helper that turns five trigger questions into a recommendation;
- an application passport (JSON Schema, a complete example, a completeness checker) that travels with every release;
- a two-key transfer: the sender's exit gate (H8a) as a GitHub Actions workflow and the receiver's entry gate (H8b) as a script for an isolated intake runner, plus the transfer manifest that travels in the bundle;
- the Azure side of the separation: management groups per profile, an Azure Policy definition and a Resource Graph query that prove no development agent holds a role in operations, and Ratify values for deploy-time verification of the integration factory's countersignature;
- a feedback contract per instance pair.

## Prerequisites

- GitHub Enterprise Cloud (artifact attestations for private and internal repositories), GitHub CLI 2.97.0 or later on intake runners.
- Azure: rights to create management groups and policy definitions at the factory root; an Azure Container Registry per instance; AKS with OIDC issuer and the Azure Policy add-on for admission control; an Artifact Signing account and certificate profile (or Azure Key Vault certificates) for the integration factory's countersignature.
- Microsoft Entra Agent ID with Microsoft Agent 365 licensing, so that agent identities and their sponsors can be exported from the registry.
- Tools: Python 3.9+ with PyYAML (and jsonschema for full schema validation), jq, oras, trivy, Helm, Azure CLI, Bicep.
- Named owners: federation owner, transfer owner (H8a), acceptance owner (H8b), gateway owner per instance.
- Parts 1 and 2 in place: repository classification, signed changes with provenance and SBOM, a human merge decision.

## Files

| File | What it does | Guideline IDs | Used in example (deep dive) |
|---|---|---|---|
| `split/assetops-landscapes.yaml` | Trigger questions and landscape attributes for DaedalusForge AssetOps | G-F15, G-F17 | 1 |
| `tools/split_decision.py` | Evaluates the triggers per boundary, groups landscapes, recommends instances; `--ask` mode for one boundary | G-F15 | 1 |
| `passport/application-passport.schema.json` | JSON Schema (draft 2020-12) of the application passport v1 | G-F1 | 2 |
| `passport/assetops-3.2.0.passport.json` | Complete example passport for AssetOps release 3.2.0 after its first transfer | G-F1, G-F2 | 2 |
| `tools/passport_check.py` | Completeness per transfer point, minimum trust level, image binding; schema validation if jsonschema is installed | G-F1, G-F3 | 2, 3, 4 |
| `.github/workflows/exit-gate-h8a.yml` | Sender exit gate: automated checks, then the transfer owner's approval (H8a), bundle push and attestation, sender record | G-F2, G-F8, G-L7-3 | 3 |
| `transfer/transfer-manifest.yaml` | Manifest of one transfer, travels inside the bundle | G-F2, G-F3, G-F8 | 3, 4 |
| `scripts/entry-gate-h8b.sh` | Receiver entry gate: re-verification online or offline, verification report, receiver record after H8b | G-F3, G-F8, G-F18 | 4 |
| `infra/management-groups.bicep` | `mg-daedalusforge` with `mg-f-dev`, `mg-f-int`, `mg-f-ops` and one group per operations instance | G-L2-7 | 5 |
| `policies/deny-fdev-agent-roles-in-fops.json` | Azure Policy definition: no role assignments for development agent identities (Audit, then Deny) | G-F16 | 5 |
| `queries/fdev-agents-in-fops.kql` | Azure Resource Graph check, expected result zero rows | G-F16, G-L2-5 | 5 |
| `admission/ratify-values.yaml` | Ratify Helm values: admit only images countersigned by the integration factory; policy commands in the header | G-F18, G-L7-4 | 6 |
| `contracts/feedback-contract.yaml` | Feedback contract from an operations instance back to development and the PSIRT | G-F19 | 7 |

The JSON files carry no comments. The schema describes itself in `$comment`; the example passport is described in the table above.

## How to use

1. Copy `split/assetops-landscapes.yaml`, replace the landscapes with yours and run `python tools/split_decision.py split/<your-app>.yaml --json split-result.json`. Store the output with the decision record. For a quick check of one boundary, run `python tools/split_decision.py --ask`.
2. Deploy the management groups with a what-if first: `az deployment mg what-if --management-group-id <parent-management-group-id> --location switzerlandnorth --template-file infra/management-groups.bicep --parameters parentManagementGroupId=<parent-management-group-id>`, then `az deployment mg create` with the same arguments. Create only the operations groups the split decision names.
3. Create and assign the policy in Audit mode at `mg-f-ops`:
   `az policy definition create --name sf-no-fdev-agents-in-fops --management-group mg-daedalusforge --mode All --rules "$(jq .properties.policyRule policies/deny-fdev-agent-roles-in-fops.json)" --params "$(jq .properties.parameters policies/deny-fdev-agent-roles-in-fops.json)" --display-name "Factory G-F16: no development agent roles in operations"`
   `az policy assignment create --name sf-no-fdev-agents --policy /providers/Microsoft.Management/managementGroups/mg-daedalusforge/providers/Microsoft.Authorization/policyDefinitions/sf-no-fdev-agents-in-fops --scope /providers/Microsoft.Management/managementGroups/mg-f-ops --params '{"fDevAgentPrincipalIds": {"value": ["00000000-0000-0000-0000-000000000001"]}, "effect": {"value": "Audit"}}'`
4. Schedule the query daily: `az graph query -q "$(grep -v '^//' queries/fdev-agents-in-fops.kql)" --management-groups mg-daedalusforge -o json` and store the zero-row result in the evidence ledger.
5. Put `passport/`, `tools/passport_check.py` and `transfer/transfer-manifest.yaml` into each product repository through the `factory-baseline` sync. Have the integration assurance workflow upload `passport.json`, `sbom.cdx.json` and `vex.openvex.json` as the artefact `release-evidence-<version>`.
6. Add `.github/workflows/exit-gate-h8a.yml`, pin all actions to commit SHAs, and create one environment per target (`transfer-release-ops-ch-saas` and so on) with the transfer owner as required reviewer and "Prevent self-review" enabled.
7. On the receiver's isolated intake runner, run `scripts/entry-gate-h8b.sh verify --image <image@digest> --bundle <bundle@digest> --out intake/`. The acceptance owner decides H8b on the report; then run `scripts/entry-gate-h8b.sh record --report intake/verification-report.json --decision accepted --approver <upn> --sender-record <ledger-id>`.
8. Promote accepted images with their signatures into the operations registry (for example `oras cp -r`), install Ratify with `admission/ratify-values.yaml` and assign the Azure Policy in Audit mode (commands in the file header).
9. Agree `contracts/feedback-contract.yaml` per instance pair and test it in a tabletop exercise.

## Verify

- `python tools/split_decision.py split/assetops-landscapes.yaml` prints four instances: `daedalusforge-core [F-DEV, F-INT]`, `ops-ch-saas [ch-saas, eu-saas]`, `ops-atlantis`, `ops-ottalla`. Remove `decidedSplits` and SaaS stays a profile inside `daedalusforge-core` (three instances).
- `python tools/passport_check.py passport/assetops-3.2.0.passport.json --transfer T3 --min-trust-level TL2` prints `complete (trust level TL2)` and exits 0; with `--min-trust-level TL3` it exits 1.
- `az deployment mg what-if` shows the six management groups and no deletions.
- `az policy state list --management-group mg-f-ops --filter "policyDefinitionName eq 'sf-no-fdev-agents-in-fops'"` returns no non-compliant role assignments; the Resource Graph query returns zero rows.
- In the operations cluster, an unsigned test image or one signed only by the development build is reported non-compliant (Audit) or denied (Deny).
- The exit gate run shows a summary table with four passed checks before the environment asks for approval.

## Map into factory-baseline

| Kit file | Suggested path in `factory-baseline` |
|---|---|
| `split/assetops-landscapes.yaml` | `federation/split/<application>.yaml` |
| `tools/split_decision.py` | `tools/federation/split_decision.py` |
| `passport/application-passport.schema.json` | `schemas/passport/application-passport.schema.json` |
| `passport/assetops-3.2.0.passport.json` | `examples/passport/assetops-3.2.0.passport.json` |
| `tools/passport_check.py` | `tools/passport/passport_check.py` (synced into product repositories) |
| `.github/workflows/exit-gate-h8a.yml` | `.github/workflow-templates/exit-gate-h8a.yml` |
| `transfer/transfer-manifest.yaml` | `templates/transfer/transfer-manifest.yaml` |
| `scripts/entry-gate-h8b.sh` | `intake/scripts/entry-gate-h8b.sh` |
| `infra/management-groups.bicep` | `infra/bicep/topology/management-groups.bicep` |
| `policies/deny-fdev-agent-roles-in-fops.json` | `policies/azure/authorization/deny-fdev-agent-roles-in-fops.json` |
| `queries/fdev-agents-in-fops.kql` | `checks/resource-graph/fdev-agents-in-fops.kql` |
| `admission/ratify-values.yaml` | `gitops/ops/<instance>/ratify/values.yaml` |
| `contracts/feedback-contract.yaml` | `federation/contracts/<from>_to_<to>.feedback.yaml` |

## Disclaimer

Dates in the sample files are illustrative values around the status date. The DaedalusForge story in the articles counts in programme months instead (M0 = programme start), so the two are not meant to line up.

Illustrative samples, checked against public documentation on 9 December 2026. Product statuses, action inputs, CLI flags and API versions change; verify them against the current documentation before use. Pin versions, test in a non-production environment first and adapt names, IDs and time limits to your organisation. Provided as is, without warranty. Statements on law and regulation are technical orientation, not legal advice.
