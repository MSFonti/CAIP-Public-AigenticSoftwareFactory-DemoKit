<!--
Part 6 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: runbooks/two-person-import.md
Purpose: Runbook for moving a signed transfer bundle from DaedalusForge's integration factory (low side) into
         Ottalla's disconnected OT network (high side) with a two-person rule on both sides, offline
         verification, human acceptance, promotion and the revocation fast path.
Guidelines: G-S3, G-S4, G-S6, G-S7, G-F2, G-F3
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
-->

# Runbook: two-person export and import of a transfer bundle

Fictional example for DaedalusForge AG and Ottalla Utilities. Adapt names, roles and values.

## 1. Roles

| Role | Who (example) | Does | Never does |
|---|---|---|---|
| Process owner (accountable) | DaedalusForge CISO | Approves this runbook, decides revocations, reviews monthly samples | Carries media |
| Process lead (responsible) | DaedalusForge SRE lead | Schedules imports, runs drills, owns the update calendar | Signs alone |
| Transfer owner (sender release, H8a) | DaedalusForge Head of Integration and Assurance or delegate | Releases the bundle after the release approval (H4) | Imports at the site |
| Export officer | DaedalusForge F-INT engineer | Builds the bundle, first export signature | Second signature |
| Transfer officer | DaedalusForge SRE engineer assigned to Ottalla | Second export signature, travels with or receives the media, first import signature | Accepts the release |
| OT security officer | Ottalla | Scans media, second import signature | Builds bundles |
| Acceptance owner (receiver acceptance, H8b) | Ottalla operations lead | Accepts or rejects after the gate | Bypasses the gate |

Two signatures always come from two different people. One of the two import signatures always comes from Ottalla.

## 2. Preconditions

- [ ] Release approved in F-INT (H4) and released by the transfer owner (H8a); the application passport is attached.
- [ ] `transfer/bundle-manifest.yaml` lists every item by digest; no placeholder left.
- [ ] Intake runner at Ottalla has the current trust store, trust policy and `allowed_signers` from the last key ceremony.
- [ ] Ottalla's quarantine and trusted repositories exist; trusted/ is tag-immutable.
- [ ] Out-of-band call slot agreed (phone numbers from the contract, not from e-mail).

## 3. Export on the low side

1. Export officer runs `scripts/build-transfer-bundle.sh build transfer/bundle-manifest.yaml ./out`.
2. Export officer and transfer officer review the console output together: one line per item, no warnings.
3. Each signs `SHA256SUMS` with a personal hardware-backed key:
   `ssh-keygen -Y sign -f <key> -n daedalusforge-transfer -I <identity> ./out/<bundle-id>/SHA256SUMS`,
   then renames the result to `SHA256SUMS.<identity>.sig`.
4. Export officer runs `scripts/build-transfer-bundle.sh seal ./out/<bundle-id> ./allowed_signers`.
5. Both write the tarball and its `.sha256` file to two write-once media, bag each in a tamper-evident bag and
   record the seal IDs in the manifest record. Copy 2 stays sealed in DaedalusForge's safe until the import record returns.
6. Transfer officer notes the tarball digest and the trusted-root digest on the paper chain-of-custody form.

## 4. Transport

- Hand-over only between named people; each hand-over is signed on the chain-of-custody form.
- Broken seal or wrong seal ID: stop, report to the process owner, use copy 2 after a new out-of-band call.
- A one-way diode replaces the media and the courier, never the two-person rule or the out-of-band call.

## 5. Import on the high side

1. Transfer officer and OT security officer open the bag together and check the seal ID.
2. OT security officer scans the media on the scanning kiosk. The transfer station reads and copies files only;
   it executes nothing from the media.
3. Out-of-band call: the export officer reads the tarball digest and the trusted-root digest; the OT security
   officer types them, the transfer officer checks the typing.
4. Both run on the intake runner:
   `EXPECTED_TAR_DIGEST=<...> EXPECTED_ROOT_DIGEST=<...> scripts/offline-verify.sh /media/import/<bundle-id>.tar`
5. Gate failed: go to section 6. Gate passed: both countersign `SHA256SUMS` on the intake runner
   (`SHA256SUMS.<identity>.import.sig`).
6. Acceptance owner reads the intake record, the application passport and the release notes and decides (H8b).
   The decision is recorded with name, time and bundle id.
7. Promotion after acceptance, per item, digest-pinned (example for one image):
   `oras cp -r registry.ot.ottalla.local/quarantine/assetops/platform-api@sha256:<digest> registry.ot.ottalla.local/trusted/assetops/platform-api:3.6.0`
8. Ottalla's GitOps repository is updated with the new digests; admission control admits only trusted/
   images with a valid DaedalusForge signature and no revoked digest.
9. Within one working day, the transfer officer returns the import record (O0 level, digests only) through the
   next outbound package; copy 2 of the media is then destroyed under two-person control.

## 6. Rejection

- Never retry by hand-editing files. A rejected bundle is deleted from the intake runner after the record is written.
- The rejection reason goes to DaedalusForge through the out-of-band PSIRT channel the same day.
- A stale trusted root (older than the agreed maximum, 30 days in this example) is a rejection, not a warning.

## 7. Revocation fast path and key ceremony

1. DaedalusForge's CISO decides a revocation; PSIRT signs a complete revocation list with a higher sequence number.
2. The SRE lead calls Ottalla's operations lead through the out-of-band channel. The call itself does not
   revoke anything; it announces the list and the digests.
3. The list travels alone as a minimal bundle (same export and import steps, no other items).
4. Ottalla runs `scripts/apply-revocation.sh --full <reference@digest>`: revoked digests leave trusted/ and
   admission denies them. Exit code 3 means certificate entries need a key ceremony.
5. Key ceremony: two DaedalusForge and two Ottalla people, new root or certificate on write-once media, fingerprints
   compared by phone, trust store and `trustpolicy.oci.json` replaced on the intake runner and the cluster, old
   material archived. The ceremony record is signed by all four.
6. Acknowledgement (`ACK ... sequence N applied`) returns through the out-of-band channel within the agreed time
   (24 hours in this example).

## 8. Records kept

| Record | Where | Retention (example) |
|---|---|---|
| Manifest, SHA256SUMS and all signatures | Low side archive and intake runner | 10 years |
| Chain-of-custody form | DaedalusForge and Ottalla, paper and scan | 10 years |
| Intake and revocation records (hash-chained) | `/var/lib/daedalusforge-intake/evidence-log.jsonl` | 10 years |
| Ledger sync record (digests only) | Outbound package, anchored on the low side | 10 years |
