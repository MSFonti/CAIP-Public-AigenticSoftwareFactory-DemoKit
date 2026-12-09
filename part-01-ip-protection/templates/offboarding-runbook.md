<!--
Part 1 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: templates/offboarding-runbook.md
Purpose: Same-day offboarding runbook for leavers and suppliers with two named owners.
Guidelines: G-IP2, G-IP7, G-IP8
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
-->

# Runbook: same-day offboarding for leavers and suppliers

| Field | Value |
|---|---|
| Case ID | `<case-id>` (for example OFF-2026-041) |
| Type | Leaver / Supplier contract end / Supplier staff change |
| Person or supplier | `<name>` · GitHub login(s): `<login>` · supplier text: `<supplier-text>` |
| Last working day or contract end | `<yyyy-mm-dd>` |
| Owner 1 – identity | People manager (leaver) or supplier manager (supplier): `<name>` |
| Owner 2 – credentials | Platform security on duty: `<name>` |
| Crown-jewel repositories in scope | From the latest IP register (`crown_jewel` = yes or unclassified) |

**Target:** every step below is complete on the last working day or contract end, before 18:00 local time.
Neither owner may sign off for the other.

## 1. Trigger (T-0, morning)

- [ ] HR leaver signal or supplier contract-end notice received; case ID created.
- [ ] Risk flag set if the person moves to a competitor or had crown-jewel access (Owner 1).
- [ ] Leaver or supplier identities added to the Sentinel watchlist `leavers-and-suppliers` for 30 days (supplier: 90 days).

## 2. Identity (Owner 1)

- [ ] Entra account disabled at end of day; sessions revoked (`Revoke-MgUserSignInSession` or Entra admin center).
- [ ] GitHub access ends through SCIM: user shows as suspended in the enterprise; IdP group memberships removed.
- [ ] Supplier: guest accounts and B2B access packages for this supplier expired; sponsor confirmed.
- [ ] Devices returned or wiped; no local clones of crown-jewel repositories remain (asset management record).

## 3. Credentials left behind (Owner 2)

Run the check in dry-run mode and attach the output:

```
GH_TOKEN=<app-installation-token> python3 scripts/offboarding_check.py --org daedalusforge \
  --leaver <login> --supplier <supplier-text> --register register/ip-register.csv --out offboarding/<case-id>
```

- [ ] Deploy keys added by the leaver or titled for the supplier: removed (or re-issued to a named owner).
- [ ] GitHub App installations of the supplier: removed or scoped to the repositories still needed.
- [ ] Fine-grained personal access tokens of the leaver: revoked; pending token requests: denied.
- [ ] Direct and outside collaborators: removed from crown-jewel repositories.
- [ ] Actions secrets, environments and service connections the person created: rotated.
- [ ] Azure: role assignments, PIM eligibility and workload identity federation subjects owned by the person: removed or reassigned.
- [ ] Re-run the check; it reports no `revoke`, `deny` or `decide` items.

## 4. Supplier specifics (Owner 1 with legal)

- [ ] Written confirmation from the supplier that copies, clones and build caches were deleted (date, signatory).
- [ ] Return or deletion clause of the contract invoked; escrow and licence-back status checked.
- [ ] Open exchange records for this supplier closed.

## 5. Evidence and close (both owners)

- [ ] `findings.json`, `findings.md`, the supplier confirmation and this runbook stored under `<evidence-store>/offboarding/<case-id>/`.
- [ ] Time from trigger to last revocation recorded (KPI "time to revoke").
- [ ] Owner 1 sign-off: `<name, date, time>`
- [ ] Owner 2 sign-off: `<name, date, time>`

## Escalation

If a crown-jewel repository was read by a watched identity after the trigger, Owner 2 opens a
security incident, the SOC triages the Sentinel alert and the IP owner decides on legal follow-up.
