<!--
Part 5 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: templates/factory-baseline-README.md
Purpose: README template for the factory-baseline repository – layout, change process, owners and drift handling.
Guidelines: G-L1-1, G-L13-2, G-L2-7
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
-->

# factory-baseline

The single source of truth for every rule of the DaedalusForge software factory. Each guideline lives here with four parts in one pull request: guideline text, enforcing code, verification and evidence. Product teams never edit this repository; they see its effect as a blocked push, a failed check or a policy denial that names the guideline ID.

## Repository layout

```text
daedalusforge/factory-baseline
├── README.md                          # this file
├── CODEOWNERS                         # guideline owners per folder; GOV must approve MAJOR changes
├── CHANGELOG.md                       # one entry per baseline release (vX.Y.Z)
├── guidelines/                        # one Markdown file per guideline with YAML front matter
│   ├── L02/G-L2-4-secretless-pipelines.md
│   ├── L02/G-L2-7-management-groups-per-profile.md
│   ├── L06/G-L6-1-default-branch-ruleset.md
│   └── L12/G-L12-2-ai-gateway-front-door.md
├── github/terraform/                  # GitHub enterprise and organisation baseline (integrations/github)
│   ├── main.tf
│   └── org-baseline.tf
├── infra/bicep/                       # Azure: management groups, policies, identities, factory platform
│   ├── management-groups.bicep
│   ├── modules/profile-guardrails.bicep
│   └── identities/gh-oidc-identity.bicep
├── entra/conditional-access/          # Conditional Access policies as Microsoft Graph JSON
│   └── ca-admins-phishing-resistant.json
├── apim/policies/                     # AI gateway policies (API Management XML)
│   └── agents-llm-api.xml
├── desired-state/                     # settings without a Terraform or Bicep resource
│   ├── day1-settings.yaml
│   └── status-register.yaml
├── notation/trustpolicy.json          # trust policy copied into product repositories
└── .github/workflows/
    ├── baseline.yml                   # validate, plan, apply on pull request and merge
    ├── build-attest-sign.yml          # reusable release build for product repositories
    ├── deploy-oidc.yml                # reusable deployment with OIDC and verification
    └── drift-detection.yml            # weekly drift detection, opens an issue
```

## How a change flows

1. **Pull request.** The author changes guideline text and enforcing code together and bumps the guideline version.
2. **Validate.** The pipeline checks front matter, schemas and freshness (`last_validated` plus `review_cycle_days`).
3. **Plan.** The pipeline posts `terraform plan` and `az deployment ... what-if` output to the pull request.
4. **Review.** The guideline owners named in CODEOWNERS approve. MAJOR changes also need GOV.
5. **Apply.** After merge, the apply job runs in the environment `baseline-prod`, whose required reviewers are the guideline owners.
6. **Release.** The baseline is tagged `vX.Y.Z` and the changelog names the changed guideline IDs.

## Versioning rules

| Change | Version | Rollout |
|---|---|---|
| Wording only | PATCH | Immediate |
| New setting in evaluate or audit mode | MINOR | Pilot organisation or management group first |
| Switch to enforcement | MAJOR | Rings: pilot, wave 1, all; announced two weeks ahead |

## Drift

The workflow `drift-detection.yml` runs every Monday at 05:00 UTC. It compares the code with the live configuration of GitHub and Azure. Exit code 2 from `terraform plan`, or any change in the Azure what-if result, opens or updates one issue labelled `drift`. The guideline owner either reverts the manual change by pull request or accepts it and updates the code. Drift issues are closed within five working days (illustrative target).

## Gaps without an API

Some settings have no Terraform or Bicep resource, for example parts of the Copilot policies and the code security configuration. They are kept as desired state in `desired-state/`, compared by script where a REST API exists, and attested by the owner every quarter.

## Owners

| Folder | Accountable | Responsible |
|---|---|---|
| `infra/bicep/`, `entra/` | CFT (cloud foundation) | CFT, PET |
| `github/terraform/` | PET (platform engineering) | PET |
| `apim/policies/` | AIE (AI enablement) | AIE, PET |
| `notation/`, signing workflows | SEC (security engineering) | SEC, PET |
| `desired-state/status-register.yaml` | PET | AIE, SEC, CFT |
