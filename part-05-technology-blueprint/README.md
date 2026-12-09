# Starter Kit – Part 5: The Technology Blueprint

Part 5 · The AI-Driven Software Factory on Microsoft · Starter Kit. Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.

## Purpose

This kit turns the Part 5 blueprint into files you can put into your own `factory-baseline` repository. It covers the three planes of the factory – one Microsoft Entra tenant, GitHub Enterprise Cloud with Enterprise Managed Users (EMU) and an Azure landing zone per factory profile – and the day-1 settings that carry most of the protection: phishing-resistant sign-in, secretless OIDC, rulesets, signed images, one AI gateway and weekly drift detection.

All values use the fictional company DaedalusForge (enterprise `daedalusforge`, management groups `mg-daedalusforge` → `mg-f-dev`, `mg-f-int`, `mg-f-ops`). Replace every `<angle-bracket-name>` with your own value.

## Prerequisites

- Microsoft Entra ID P2 (Conditional Access, Privileged Identity Management) and the Conditional Access Administrator role for the policy file.
- GitHub Enterprise Cloud with EMU; a GitHub App installed on the organisation with administration, members and organisation-settings permissions for Terraform.
- GitHub Copilot Business or Enterprise if you manage Copilot settings and Copilot code review rules.
- Azure: Management Group Contributor at the tenant root group and Resource Policy Contributor on `mg-daedalusforge`; an Azure Container Registry (Premium for private endpoints); an Artifact Signing account and certificate profile; API Management (classic or v2 tier) or Azure AI Gateway in front of Microsoft Foundry.
- Tools: Azure CLI 2.60 or later with Bicep, Terraform 1.9 or later, GitHub CLI 2.50 or later (`gh attestation`), Notation 1.3.2, `jq`.
- Earlier parts: the IP register and repository classification (Part 1), the agent envelopes (Part 4) for the token limits.

## Files

| File | What it does | Guideline IDs | Used in example |
|---|---|---|---|
| `templates/factory-baseline-README.md` | README template: repository layout, change flow, versioning, drift handling, owners | G-L1-1, G-L13-2 | 1 |
| `infra/bicep/management-groups.bicep` | Tenant-scope deployment of `mg-daedalusforge` with platform, factory-platform, F-DEV, F-INT, F-OPS (one child per operations instance) and sandbox groups; calls the guardrails module | G-L2-1, G-L2-7 | 2 |
| `infra/bicep/modules/profile-guardrails.bicep` | Custom policies (private by default, service-ID tag, allowed regions) and their assignments per profile, audit first | G-L2-7, G-L2-8, G-A7 | 2 |
| `infra/bicep/identities/gh-oidc-identity.bicep` | User-assigned managed identity with a federated credential for an immutable GitHub subject; optional role assignment | G-L2-4 | 4 |
| `github/terraform/main.tf` | Terraform settings, pinned `integrations/github` 6.13.0, GitHub App authentication, Azure state with OIDC, variables | G-L1-1, G-L6-1 | 3 |
| `github/terraform/org-baseline.tf` | Organisation settings, Actions policy, optional ID-based OIDC subject template, custom properties, default-branch and crown-jewel rulesets | G-L1-2, G-L6-1, G-L6-4, G-L8-1, G-IP2 | 3 |
| `.github/workflows/deploy-oidc.yml` | Reusable deployment: OIDC sign-in, digest-only check, `gh attestation verify`, `notation verify`, Container Apps update | G-L2-4, G-L7-4 | 4 |
| `.github/workflows/build-attest-sign.yml` | Reusable release build: push by digest, SPDX SBOM, provenance and SBOM attestations, Notation signature with Artifact Signing | G-L7-3, G-L7-4 | 5 |
| `notation/trustpolicy.json` | Notation trust policy (JSON): registry scopes for the AssetOps images, strict verification, CA and TSA trust stores, trusted certificate subject | G-L7-4 | 5 |
| `apim/policies/agents-llm-api.xml` | AI gateway policy: Entra token validation, `llm-token-limit` per agent identity, token metrics per agent and envelope, managed-identity backend call | G-L12-2, G-L9-3, G-A5 | 6 |
| `entra/conditional-access/ca-admins-phishing-resistant.json` | Conditional Access policy (Microsoft Graph JSON, report-only): privileged roles and owner groups need the built-in phishing-resistant MFA authentication strength; break-glass group excluded | G-L2-3, G-IP2 | 7 |
| `desired-state/day1-settings.yaml` | Register of the fifteen day-1 settings with plane, owner, control, evidence and status | all day-1 guidelines | 7 |
| `.github/workflows/drift-detection.yml` | Weekly drift detection: `terraform plan -detailed-exitcode` and tenant what-if; opens or updates one `drift` issue | G-L1-1, G-L2-7, G-L6-1 | 8 |

JSON files carry no comments. The Conditional Access file uses the Microsoft Graph `conditionalAccessPolicy` schema; `00000000-0000-0000-0000-000000000004` is the ID of the built-in "Phishing-resistant MFA" authentication strength. Replace the `<role-template-id-…>` placeholders with the role template IDs from the Microsoft Entra built-in roles reference and the `<group-object-id-…>` placeholders with your group object IDs.

## How to use

1. Create the repository `factory-baseline` in your platform organisation. Copy `templates/factory-baseline-README.md` as `README.md` and add CODEOWNERS for every folder.
2. Copy the kit files into the paths listed under "Map into factory-baseline".
3. Fill `desired-state/day1-settings.yaml` with your owners. Agree the register with your CISO before you change anything.
4. Deploy the management groups in audit mode: run `az deployment tenant what-if`, review, then `az deployment tenant create` with `enforcementMode=DoNotEnforce`.
5. Create the Conditional Access policy in report-only mode: `az rest --method POST --url https://graph.microsoft.com/v1.0/identity/conditionalAccess/policies --body @entra/conditional-access/ca-admins-phishing-resistant.json`. Switch `state` to `enabled` after two weeks of clean sign-in results.
6. Read the immutable IDs (`gh api orgs/<owner> --jq .id`, `gh api repos/<owner>/<repo> --jq .id`) and deploy one OIDC identity per repository and environment. Store the client ID as the variable `AZURE_CLIENT_ID`.
7. Apply the GitHub baseline with `ruleset_enforcement = "evaluate"`. Read the rule insights for two to three weeks, then switch to `active` as a MAJOR baseline release.
8. Download the Microsoft timestamping root certificate and your signing root into `.github/certs/`, copy `notation/trustpolicy.json` to `.github/notation/trustpolicy.json`, and call `build-attest-sign.yml` and `deploy-oidc.yml` from a product repository.
9. Import `agents-llm-api.xml` at API scope of the model API, create the named values `tenant-id` and `gateway-audience`, and set the limits from each agent envelope.
10. Schedule `drift-detection.yml` and label one issue template `drift`.

## Verify

- Bicep: `az bicep build --file infra/bicep/management-groups.bicep` and `az deployment tenant what-if ...` show only the expected groups and assignments.
- Policy: `az policy state summarize --management-group mg-f-ops` lists the three assignments; non-compliant resources name the guideline in the message.
- OIDC: a test run of `deploy-oidc.yml` signs in without any secret; the Entra sign-in log shows the federated credential and the subject `repo:<owner>@<owner_id>/<repo>@<repo_id>:environment:<env>`.
- Terraform: `terraform -chdir=github/terraform validate` and a plan without errors; `gh api orgs/<owner>/rulesets` lists both rulesets.
- Supply chain: `gh attestation verify oci://<image>@<digest> --owner <owner>` and `notation verify <image>@<digest>` succeed.
- AI gateway: a call with an agent token returns `x-daedalusforge-remaining-quota`; exceeding the rate returns 429, exceeding the quota 403; metrics appear per `agent-id`.
- Conditional Access: the report-only results show "success" for admins who used a passkey or Windows Hello for Business.
- Drift: change a ruleset manually in a test organisation; the next run opens an issue labelled `drift`.
- Kit syntax: `python3 tools/validate_kit.py kit/part-05-technology-blueprint` (series tooling) passes.

## Map into factory-baseline

| Kit file | Suggested path in `factory-baseline` |
|---|---|
| `templates/factory-baseline-README.md` | `README.md` |
| `infra/bicep/management-groups.bicep` | `infra/bicep/management-groups.bicep` |
| `infra/bicep/modules/profile-guardrails.bicep` | `infra/bicep/modules/profile-guardrails.bicep` |
| `infra/bicep/identities/gh-oidc-identity.bicep` | `infra/bicep/identities/gh-oidc-identity.bicep` |
| `github/terraform/main.tf` | `github/terraform/main.tf` |
| `github/terraform/org-baseline.tf` | `github/terraform/org-baseline.tf` |
| `.github/workflows/deploy-oidc.yml` | `.github/workflows/deploy-oidc.yml` (reusable, called by product repositories) |
| `.github/workflows/build-attest-sign.yml` | `.github/workflows/build-attest-sign.yml` (reusable, called by product repositories) |
| `.github/workflows/drift-detection.yml` | `.github/workflows/drift-detection.yml` |
| `notation/trustpolicy.json` | `notation/trustpolicy.json`, copied to `.github/notation/trustpolicy.json` in product repositories |
| `apim/policies/agents-llm-api.xml` | `apim/policies/agents-llm-api.xml` |
| `entra/conditional-access/ca-admins-phishing-resistant.json` | `entra/conditional-access/ca-admins-phishing-resistant.json` |
| `desired-state/day1-settings.yaml` | `desired-state/day1-settings.yaml` |

## Disclaimer

Dates in the sample files are illustrative values around the status date. The DaedalusForge story in the articles counts in programme months instead (M0 = programme start), so the two are not meant to line up.

Illustrative sample for the blog series "The AI-Driven Software Factory on Microsoft". DaedalusForge and all partner and customer names are fictional. Product names, API versions, policy aliases, Terraform attributes and action inputs were checked on 2026-12-09 where marked; verify them against current documentation before use. Replace every `<full-commit-sha>` with the SHA of the action release you reviewed. Provided as is, without warranty; not an official Microsoft publication.
