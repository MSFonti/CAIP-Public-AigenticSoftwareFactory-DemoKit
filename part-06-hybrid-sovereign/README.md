# Starter Kit – Part 6: The Hybrid Software Factory

Part 6 · The AI-Driven Software Factory on Microsoft · Starter Kit. Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.

## Purpose

This kit helps a software producer deliver into a customer site that runs disconnected on Azure Local. It covers the hosting-profile decision per workload, the signed transfer bundle, two-person export and import, offline verification with a fresh trusted root, revocation without online status, local inference with Foundry Local, and the readiness checks before go-live.

The examples follow the fictional company DaedalusForge AG, which ships the AssetOps product edition to Ottalla Utilities (also fictional). Ottalla runs it in its OT network on Azure Local with disconnected operations (hosting profile HP4).

## Prerequisites

- Low side: GitHub Enterprise Cloud with artifact attestations in GitHub Actions; an Azure container registry; Notation with a signing key in Azure Key Vault Managed HSM (or Artifact Signing); GitHub CLI with `gh attestation`; ORAS 1.2 or later; yq v4 (mikefarah); OpenSSH 8.2 or later.
- High side: Azure Local with disconnected operations (GA since release 2602) and AKS on Azure Local (GA in disconnected operations since 2609); a local OCI registry; Gatekeeper and Ratify; Foundry Local on Azure Local (GA since Microsoft Ignite 2026) with a GPU node pool; an intake runner with the same CLI tools, installed and trusted before the first import.
- Roles: governance, platform engineering, security engineering, SRE and AI enablement on the producer side; operations lead and OT security officer on the customer side.
- Earlier parts: two-key transfer and application passport (Part 3), trust levels and evaluations in the integration factory (Part 4), signed images and the `factory-baseline` repository (Part 5).

## Files

| File | What it does | Guidelines | Used in example |
|---|---|---|---|
| `profiles/hosting-profile-decision.yaml` | Four questions decide HP1 to HP5 per workload; factory placement, feature gaps and update calendar | G-S1, G-S2, G-S8 | Deep dive Example 1 |
| `transfer/bundle-manifest.yaml` | One bundle: items by digest, signers per part, trust material, approvals on both sides | G-F2, G-S3, G-S4, G-S5 | Example 2 |
| `scripts/build-transfer-bundle.sh` | Low side: OCI layout with referrers, attestation bundles, repository IDs, fresh trusted root, checksums; seals after two signatures | G-F2, G-S3, G-S4 | Example 2 |
| `scripts/offline-verify.sh` | High side gate: out-of-band digests, safe extraction, two signatures, checksums, trusted-root age, revocation, Notation, attestations, SBOM | G-F3, G-S3, G-S4, G-S6 | Example 3 |
| `trust/trustpolicy.oci.json` | Notation trust policy for Ottalla's registry: which DaedalusForge identity may sign which repository | G-S4, G-L7-4 | Example 3 |
| `runbooks/two-person-import.md` | Roles, export, transport, import, acceptance, promotion, rejection, revocation fast path, key ceremony | G-S3, G-S4, G-S7 | Example 4 |
| `revocation/revocation-list.yaml` | Format of the signed, complete, sequence-numbered revocation list | G-S4, G-S7 | Example 5 |
| `scripts/apply-revocation.sh` | Verifies and applies a revocation list; gate-only or full mode with registry clean-up and admission update | G-S4, G-L7-4, G-S6 | Example 5 |
| `platform/deny-revoked-digests.yaml` | Gatekeeper template and constraint that deny revoked digests | G-L7-4 | Example 5 |
| `ai/foundry-local/assetops-copilot-modeldeployment.yaml` | Serves the imported AssetOps Copilot model from the trusted registry with Foundry Local | G-S5, G-L4-3 | Example 6 |
| `ai/foundry-local/smoke_test.py` | Checks authentication, model allow-list and the offline evaluation set | G-S5 | Example 6 |
| `checklists/azure-local-disconnected-readiness.md` | Go-live readiness with owner and evidence per item | G-S1 to G-S8 | Example 7 |
| `evidence/ledger-sync-record.yaml` | Outbound, digest-only sync record anchored in Azure confidential ledger | G-S6, G-F4 | Example 7 |

`trust/trustpolicy.oci.json` is plain JSON without comments. It holds four policies: DaedalusForge release signing (images, model, charts, passport), platform policy signing, PSIRT signing (revocation lists), and a catch-all for Ottalla's own countersigned images. Revocation checking is set to `log` because OCSP and CRL endpoints are unreachable offline; that relaxation is a documented risk acceptance and is compensated by the signed revocation list. Install it, with the trust store, only by key ceremony.

## How to use

1. Decide the hosting profile for each workload with `profiles/hosting-profile-decision.yaml` and merge the result through a reviewed pull request.
2. Work through `checklists/azure-local-disconnected-readiness.md` with the customer's operator team; close sections A to C before the first transfer.
3. Install the trust anchors on the intake runner by key ceremony: `allowed_signers`, Notation trust store and `trust/trustpolicy.oci.json` under `$INTAKE_CONF/xdg/notation/`.
4. Fill `transfer/bundle-manifest.yaml` with the digests of the release and run `scripts/build-transfer-bundle.sh build`; two people sign `SHA256SUMS`; run `scripts/build-transfer-bundle.sh seal`.
5. Transport and import as in `runbooks/two-person-import.md`; on the high side run `scripts/offline-verify.sh` with the digests from the out-of-band call.
6. After the acceptance decision, promote items to trusted/ and deploy; apply `ai/foundry-local/assetops-copilot-modeldeployment.yaml` and run `ai/foundry-local/smoke_test.py`.
7. Apply `platform/deny-revoked-digests.yaml` once; afterwards every revocation list runs through `scripts/apply-revocation.sh --full`.
8. Return `evidence/ledger-sync-record.yaml` with each outbound package and anchor it on the low side.

## Verify

- `python3 tools/validate_kit.py kit/part-06-hybrid-sovereign` parses YAML and JSON, compiles Python and runs `bash -n` on the scripts.
- Drill 1: change one byte in a bundle file; `offline-verify.sh` must fail at the checksum step.
- Drill 2: set `MAX_TRUST_AGE_DAYS=0` or use an old bundle; the gate must fail on the trusted-root age.
- Drill 3: apply a revocation list that lists a running digest; the trusted/ entry disappears and a redeploy is denied.
- Drill 4: call the Foundry Local endpoint without the `api-key` header; `smoke_test.py` must report the rejection as PASS.
- Every run appends a hash-chained line to `/var/lib/daedalusforge-intake/evidence-log.jsonl`; recompute the chain to check it.

## Map into factory-baseline

| Kit file | Suggested path in `factory-baseline` |
|---|---|
| `profiles/hosting-profile-decision.yaml` | `policies/sovereignty/hosting-profile-decision.yaml` |
| `transfer/bundle-manifest.yaml` | `transfer/templates/bundle-manifest.yaml` |
| `scripts/build-transfer-bundle.sh` | `transfer/scripts/build-transfer-bundle.sh` |
| `scripts/offline-verify.sh` | `transfer/intake/offline-verify.sh` (ship to the site by key ceremony, not in a bundle) |
| `scripts/apply-revocation.sh` | `transfer/intake/apply-revocation.sh` (same rule) |
| `trust/trustpolicy.oci.json` | `policies/notation/ottalla/trustpolicy.oci.json` |
| `revocation/revocation-list.yaml` | `psirt/revocation/templates/revocation-list.yaml` |
| `platform/deny-revoked-digests.yaml` | `policies/kubernetes/gatekeeper/deny-revoked-digests.yaml` |
| `ai/foundry-local/assetops-copilot-modeldeployment.yaml` | `deploy/foundry-local/assetops-copilot-modeldeployment.yaml` |
| `ai/foundry-local/smoke_test.py` | `tests/foundry-local/smoke_test.py` |
| `runbooks/two-person-import.md` | `runbooks/transfer/two-person-import.md` |
| `checklists/azure-local-disconnected-readiness.md` | `checklists/sovereignty/azure-local-disconnected-readiness.md` |
| `evidence/ledger-sync-record.yaml` | `evidence/templates/ledger-sync-record.yaml` |

## Disclaimer

Dates in the sample files are illustrative values around the status date. The DaedalusForge story in the articles counts in programme months instead (M0 = programme start), so the two are not meant to line up.

All files are illustrative samples for the blog series "The AI-Driven Software Factory on Microsoft". DaedalusForge, Ottalla and all other names are fictional. Commands, parameters and product statuses were checked on 2026-12-09 and can change; verify them against current Microsoft, GitHub, Notary Project, ORAS and Gatekeeper documentation before use. The files are provided as is, without warranty. Nothing here is legal advice. Never place real secrets, tenant IDs or customer data in these files.
