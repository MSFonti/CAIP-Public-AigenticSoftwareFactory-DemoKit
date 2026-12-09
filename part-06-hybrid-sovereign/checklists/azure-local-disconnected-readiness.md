<!--
Part 6 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: checklists/azure-local-disconnected-readiness.md
Purpose: Readiness checklist before a product edition goes live on Azure Local with disconnected operations:
         eligibility, platform, identity and certificates, registry and admission, transfer path, local AI,
         operations and the reporting channel. Each item names an owner and the evidence that closes it.
Guidelines: G-S1, G-S2, G-S3, G-S4, G-S5, G-S7, G-S8, G-L7-4
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
-->

# Readiness checklist: Azure Local with disconnected operations

Owners use the role codes of the series: GOV governance, CFT cloud foundation, PET platform engineering,
AIE AI enablement, SEC security engineering, SOC security operations, SRE site reliability, PRD product team.
In a customer-hosted edition, the customer's operator team owns the platform items; the producer supplies
runbooks and evidence. Product statuses: see the Microsoft Learn pages for disconnected operations (2602 GA,
AKS on Azure Local GA with 2609; checked 2026-12-09).

## A. Decision and eligibility

- [ ] Hosting profile decided with `profiles/hosting-profile-decision.yaml`; result HP4 or HP5 recorded (GOV; evidence: merged pull request).
- [ ] Documented requirement for disconnected operation and an eligible agreement confirmed with Microsoft (CFT; evidence: written confirmation).
- [ ] Sizing done before procurement; hardware from the Azure Local catalogue (Integrated System or Premier Solution) (CFT; evidence: bill of materials).
- [ ] Dedicated management cluster planned for the local control plane (CFT; evidence: design document).
- [ ] Feature-gap register complete; every cloud-only feature has a tested fallback (PET; evidence: test record per gap).

## B. Platform, identity and certificates

- [ ] Local identity integration configured as documented for disconnected operations (CFT; evidence: sign-in test).
- [ ] Certificates for control-plane endpoints issued from the operator's PKI; renewal dates in the calendar (CFT; evidence: certificate inventory).
- [ ] Scheduled backups of the control plane enabled and a restore rehearsed (SRE; evidence: restore record).
- [ ] Update plan for control plane, data plane and workloads follows the disconnected update guidance; platform expansion packs imported through the transfer station (PET; evidence: update calendar entry).
- [ ] AKS on Azure Local cluster deployed for the product edition; GPU node pool if local AI is used (PET; evidence: cluster inventory).

## C. Registry, signatures and admission

- [ ] Local OCI registry with quarantine/ and trusted/ repositories; trusted/ tag-immutable (PET; evidence: configuration export).
- [ ] Notation trust store and `trust/trustpolicy.oci.json` installed by key ceremony on intake runner and cluster (SEC; evidence: ceremony record).
- [ ] Signature admission (Ratify with Gatekeeper) in deny mode; unsigned test image rejected (SEC; evidence: denied deployment log).
- [ ] `platform/deny-revoked-digests.yaml` applied; revoked test digest rejected (SEC; evidence: denied deployment log).

## D. Transfer path

- [ ] Transfer station that executes nothing, scanning kiosk and write-once media in place (SEC; evidence: station inventory).
- [ ] Two-person export and import rehearsed with `runbooks/two-person-import.md` (SEC; evidence: drill record).
- [ ] Offline verification rehearsed, including a stale trusted root and a tampered file that must fail (SEC; evidence: two rejection records).
- [ ] Revocation fast path rehearsed end to end, acknowledgement within the agreed time (SEC; evidence: drill record).

## E. Local AI

- [ ] Foundry Local installed on the cluster with disconnected dependencies from expansion packs (AIE; evidence: extension status).
- [ ] Model imported as a signed package, evaluated offline, deployed from trusted/ only (AIE; evidence: `ai/foundry-local/smoke_test.py` output).
- [ ] Endpoints authenticated and TLS-protected with the operator's CA; unauthenticated call fails (AIE; evidence: smoke test).
- [ ] Assistant stays at A1 (propose only); no tool can change plant or production systems (AIE; evidence: agent envelope file).

## F. Operations and reporting

- [ ] Local observability and SIEM in place; outbound telemetry limited to aggregated reports (SRE; evidence: export sample).
- [ ] Out-of-band PSIRT channel agreed with notification well below 24 hours; quarterly drill scheduled (SOC; evidence: contract annex, drill plan).
- [ ] Evidence chain and ledger sync rehearsed (`evidence/ledger-sync-record.yaml`) (GOV; evidence: anchored receipt).
- [ ] On-call staffing with trained operators and partner support confirmed for all hours of operation (SRE; evidence: rota).
