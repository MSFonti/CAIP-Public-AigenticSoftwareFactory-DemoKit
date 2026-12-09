# Starter Kit – Part 7: The Federated Software Factory

Part 7 · The AI-Driven Software Factory on Microsoft · Starter Kit. Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.

## Purpose

This kit helps you connect your factory to the factories of partners, suppliers and customers without sharing identities. It contains what DaedalusForge uses in wave 2 of its programme (fictional company):

- a machine-readable **relationship contract** per partner or customer, with CRA roles, transfer points, required evidence, reporting clock and exit, plus a JSON Schema to validate it;
- a **federation register** with all relationships, cross-boundary credentials and notification chains;
- an **entry gate** that verifies a partner's GitHub artifact attestations offline (Fabrikam, transfer point T2);
- an **Azure Lighthouse delegation** for PaaS in the customer's tenant (Atlantis, service model SM2a) with just-in-time access for humans and no agent identities;
- **customer policies as requirements**: export the customer's Azure Policy assignments, map them to requirement IDs, generate PSRule rules and run them in every pull request;
- a **supplier intake** for SBOM, model card and licence (Litware);
- a **notification-clock tracker** for chains such as Atlantis → DaedalusForge → Litware.

All names are fictional. Statements on the Cyber Resilience Act (CRA), NIS2 and the Swiss Information Security Act (ISG) are technical orientation, not legal advice.

## Prerequisites

- GitHub Enterprise Cloud (DaedalusForge uses Enterprise Managed Users) with GitHub Actions; GitHub CLI 2.50 or later with `gh attestation`.
- Partner builds that create GitHub artifact attestations in a reusable workflow (for `--signer-repo`).
- Azure subscriptions in the customer tenant; Azure CLI; for eligible authorizations a Microsoft Entra ID Governance licence in the managing tenant (not supported in national clouds).
- Python 3.11 or later with PyYAML; `jq`, `oras`; optionally `notation` for signing; optionally `check-jsonschema` for contract validation.
- Earlier parts: the application passport and two-key transfer (Part 3), the platform and `factory-baseline` repository (Part 5), the disconnected import for Ottalla (Part 6).
- Legal review of contract templates, CRA roles and notification times before productive use.

## Files

| File | What it does | Guideline IDs | Used in deep-dive example |
|---|---|---|---|
| `contracts/relationship-contract.schema.json` | JSON Schema (draft 2020-12) for relationship contracts: parties, relationship type, service model, CRA roles, transfer points, evidence, access, reporting clock, exit. JSON file, therefore no header comment; the `$comment` field carries the kit header. | G-F20, G-F12 | 1 |
| `contracts/xc-fab-mobile-inspection.yaml` | Contract DaedalusForge ↔ Fabrikam (development partner, transfer points T1 and T2) | G-F20, G-F12, G-F21 | 1 |
| `contracts/xc-atl-assetops-paas.yaml` | Contract DaedalusForge ↔ Atlantis (PaaS in Atlantis's tenant, SM2a; transfer points T1, T3, T4) | G-F20, G-F12, G-F13, G-F21, G-F22 | 1 |
| `federation/federation-register.yaml` | Register of all relationships, credentials with expiry and notification chains with budgets | G-F20, G-F21, G-F22, G-F10 | 7 |
| `.github/workflows/verify-partner-attestations.yml` | Entry gate for Fabrikam's T2 hand-over: digests, offline attestation verification, receiver-side exchange record | G-F3, G-F2, G-F8 | 2 |
| `infra/lighthouse/atlantis-delegation.bicep` | Azure Lighthouse delegation (pipeline permanent, engineers just in time, no agents); deployed by the customer | G-F21, G-F10 | 3 |
| `infra/lighthouse/atlantis-delegation.bicepparam` | Parameter values with placeholder GUIDs; built-in role IDs for Contributor and Reader | G-F21 | 3 |
| `scripts/export-customer-policies.sh` | Run by the customer: exports Azure Policy assignments and definitions, writes SHA256SUMS, optionally pushes and signs the bundle | G-F13, G-F5 | 4 |
| `customer-profile/atlantis-policy-profile.yaml` | Atlantis's policies as requirement IDs with check type (pull request or customer twin) | G-F13, G-F14 | 4 |
| `scripts/policy_to_psrule.py` | Coverage check, PSRule rule generation, `ps-rule.yaml` options, conformity-matrix skeleton | G-F13, G-F14 | 4, 5 |
| `.github/workflows/customer-policy-check.yml` | Required pull-request check with PSRule for Azure and SARIF upload | G-F13, G-F14 | 5 |
| `scripts/supplier_intake.py` | Intake of a supplier component: digests, CycloneDX SBOM, model card, licence allowlist, intake record | G-F3, G-F7, G-F8 | 6 |
| `scripts/notification_clock.py` | Design check of all chains and live tracking of hop, manufacturer and operator deadlines | G-F22, G-F9 | 7 |

The register refers to two further contracts (`xc-lit-docmodel.yaml`, `xc-otu-product-edition.yaml`) that are not part of the kit; they follow the same schema.

## How to use

1. Copy the schema and one contract example. Fill in parties, products, CRA roles and transfer points for your most important partner; have legal review it. Validate: `check-jsonschema --schemafile contracts/relationship-contract.schema.json contracts/xc-*.yaml`.
2. Create `federation/federation-register.yaml` with every relationship, every cross-boundary credential (with expiry) and your notification chains. Run `python3 scripts/notification_clock.py --register federation/federation-register.yaml --check-design`.
3. Agree the transfer bundle layout with your development partner (see the header of `verify-partner-attestations.yml`). Store the read-only registry token in a GitHub environment `inbound-fabrikam` and run the workflow for the first release.
4. For PaaS in a customer tenant: send `atlantis-delegation.bicep` and the filled `.bicepparam` to the customer, who deploys it at subscription scope. Check that the `agentIdentityFindings` output is empty.
5. Ask the customer to run `export-customer-policies.sh` and send the signed bundle (T1). Map each assignment to a requirement in `customer-profile/<customer>-policy-profile.yaml`; approve the requirement IDs jointly in the specification.
6. Add `customer-policy-check.yml` and make it a required status check through a ruleset. Deploy every merged version into a customer twin (test subscription with the customer's initiative in deny mode) before release.
7. For every supplier component, run `supplier_intake.py` before the human acceptance.
8. Exercise one notification chain per quarter with `notification_clock.py` and the real timestamps of a tabletop.

## Verify

- A YAML and JSON linter (for example `yamllint` and `python3 -m json.tool`) parses all files; `bash -n scripts/export-customer-policies.sh` and `python3 -m py_compile scripts/*.py` succeed.
- `python3 scripts/notification_clock.py --register federation/federation-register.yaml --check-design` prints `OK` for every chain and exits 0.
- `python3 scripts/policy_to_psrule.py --profile customer-profile/atlantis-policy-profile.yaml --assignments <export>/assignments.json --out-dir .` exits 0 and writes `.ps-rule/Atlantis.Rule.yaml`; an unmapped customer policy makes it exit 2.
- The entry-gate workflow fails if a digest, the signer repository, the source tag or the SBOM attestation does not match.
- After the customer deploys the delegation, the managing tenant sees the subscription under **My customers**; the customer sees every action in its activity log.

## Map into factory-baseline

| Kit file | Suggested path in `factory-baseline` |
|---|---|
| `contracts/relationship-contract.schema.json` | `schemas/federation/relationship-contract.schema.json` |
| `contracts/xc-*.yaml` | `federation/contracts/xc-*.yaml` (private repository, legal owns changes) |
| `federation/federation-register.yaml` | `federation/federation-register.yaml` |
| `.github/workflows/verify-partner-attestations.yml` | `.github/workflows/verify-partner-attestations.yml` (reusable workflow, called per partner) |
| `infra/lighthouse/atlantis-delegation.bicep` / `.bicepparam` | `infra/bicep/federation/lighthouse/` |
| `scripts/export-customer-policies.sh` | `tools/federation/export-customer-policies.sh` (handed to customers) |
| `customer-profile/atlantis-policy-profile.yaml` | product repository, `customer-profile/` |
| `scripts/policy_to_psrule.py` | `tools/federation/policy_to_psrule.py` |
| `.github/workflows/customer-policy-check.yml` | `.github/workflows/customer-policy-check.yml` (reusable workflow) |
| `scripts/supplier_intake.py` | `tools/federation/supplier_intake.py` |
| `scripts/notification_clock.py` | `tools/psirt/notification_clock.py` |

## Disclaimer

Dates in the sample files are illustrative values around the status date. The DaedalusForge story in the articles counts in programme months instead (M0 = programme start), so the two are not meant to line up.

Illustrative sample for the blog series "The AI-Driven Software Factory on Microsoft" by Patrick Fontana. Not an official Microsoft publication. Provided as is, without warranty. Command options, API versions and product capabilities change; verify them against current documentation (checked 2026-12-09). All company and person names are fictional. Durations such as four hours per hop are illustrative contract values that you must calibrate and agree with legal counsel. Nothing in this kit is legal advice.
