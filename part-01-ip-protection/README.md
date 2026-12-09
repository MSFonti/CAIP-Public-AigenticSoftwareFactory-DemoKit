# Starter Kit – Part 1: From IP to Deployment (IP protection)

Part 1 of the series "The AI-Driven Software Factory on Microsoft". Main article: `01_From-IP-to-Deployment_EN.md`; deep dive: `01_From-IP-to-Deployment_Deep-Dive_EN.md`.

## Purpose

This kit gives a software producer the first four IP controls of the factory, in the order DaedalusForge introduced them after its near miss (programme months M0–M1):

1. **IP register from repository custom properties** – five required, fail-closed properties on every repository (`ip_level`, `ip_class`, `crown_jewel`, `owner_team`, `shipping_form`) and a nightly register in Markdown, CSV and JSON.
2. **Stricter rules for crown jewels** – an organisation ruleset that targets `crown_jewel = yes` or `unclassified`.
3. **Same-day offboarding for leavers and suppliers** – a check script that lists what people and suppliers leave behind (deploy keys, GitHub App installations, fine-grained tokens, collaborators), a two-owner runbook and a Sentinel rule that watches crown-jewel reads by leaver and supplier identities.
4. **Shipping form per edition** – a decision record template, a shipping-content policy and an exit gate for PaaS and product bundles.

All names (DaedalusForge, Fabrikam, Atlantis, Ottalla) are fictional. All files are illustrative samples.

## Prerequisites

- GitHub Enterprise Cloud; Enterprise Managed Users recommended (offboarding through SCIM). Organisation owner for the one-off setup.
- A GitHub App installed on the organisation for automation (no personal access tokens): organisation permissions *Custom properties* (admin for setup, read for the register), *Administration* (read; write for rulesets), *Members* (read), *Personal access tokens* (read; write to revoke), *Personal access token requests* (read; write to deny); repository permissions *Administration* (read; write to delete deploy keys) and *Metadata* (read).
- `gh` CLI 2.60 or later and `jq` for `apply-custom-properties.sh`; Python 3.10 or later with `PyYAML` for the Python scripts.
- Microsoft Sentinel workspace with the GitHub enterprise audit log (including Git events) ingested, for the KQL rule.
- Azure Storage account with a container that has a time-based immutability policy, and a Microsoft Entra workload identity federated with the `ip-register` environment, for the workflow.
- Roles: an IP owner per product (decides IP levels and shipping forms), platform engineering (runs the scripts), security operations (owns the Sentinel rule), HR and supplier management (trigger offboarding).

## Files

| File | What it does | Guideline IDs | Used in deep-dive example |
|---|---|---|---|
| `github/custom-properties.json` | Request body for `PATCH /orgs/{org}/properties/schema`: five required properties with fail-closed defaults (`unclassified`, `unassigned`); only organisation actors may edit values | G-IP1, G-IP9 | 1 |
| `github/daedalusforge-repo-values.json` | DaedalusForge's property values for its four repositories, as batches for `PATCH /orgs/{org}/properties/values` (max. 30 repositories per call) | G-IP1 | 1 |
| `scripts/apply-custom-properties.sh` | Applies the schema, the values and the crown-jewel ruleset with `gh api`; `--dry-run` prints the calls | G-IP1, G-IP2, G-IP9 | 1, 2 |
| `github/rulesets/crown-jewel-ruleset.json` | Organisation ruleset (REST body) for default and release branches of repositories with `crown_jewel` = `yes` or `unclassified`: no deletion, no force push, signed commits, linear history, pull request with two approvals including a code owner; starts in `evaluate` | G-IP2, G-IP9 | 2 |
| `scripts/ip_register.py` | Reads `GET /orgs/{org}/properties/values`, writes `ip-register.md`, `ip-register.csv` (Sentinel watchlist), `ip-register.json` and `summary.json` with coverage, gaps and SHA-256 digest; `--fail-on-gaps` | G-IP1, G-IP7, G-IP9 | 3 |
| `.github/workflows/ip-register.yml` | Nightly workflow: GitHub App token, register build, OIDC sign-in to Azure, upload to immutable storage | G-IP1, G-IP7 | 3 |
| `scripts/offboarding_check.py` | Same-day offboarding check: organisation membership, outside and direct collaborators, deploy keys on crown-jewel repositories, App installations, fine-grained tokens and token requests; dry run by default, `--apply --confirm <org>` revokes | G-IP2, G-IP7, G-IP8 | 4 |
| `templates/offboarding-runbook.md` | Runbook for the last working day or contract end with two named owners and evidence checklist | G-IP2, G-IP7, G-IP8 | 4 |
| `queries/crown-jewel-access-by-leavers-and-suppliers.kql` | Sentinel scheduled rule: crown-jewel clones, fetches and downloads by watched leaver or supplier identities (High) and by credentials without a user actor (Medium) | G-IP7 | 5 |
| `queries/leavers-and-suppliers.csv` | Sample watchlist `leavers-and-suppliers` (SearchKey = `identity`) with watch window and case ID | G-IP7 | 5 |
| `templates/shipping-form-decision-record.md` | Decision record for the shipping form of one edition or deliverable (IP release decision) | G-IP6, G-IP8, G-IP10 | 6 |
| `release/ip-shipping.yaml` | Shipping-content policy: deny lists (source, symbols, tests, internal) and allowlists per IP level; DaedalusForge's editions | G-IP6, G-IP9 | 6 |
| `scripts/shipping_gate.py` | Exit gate: exit 0 pass, 1 blocked, 2 no rule for this level (IP owner decides) | G-IP6, G-IP9 | 6 |

## How to use

1. **Name the IP owners.** One per product; record them in the `owner_team` description or your team catalogue. Agree with legal who decides IP levels and shipping forms.
2. **Create the properties (week 1).** `ORG=<organisation> ./scripts/apply-custom-properties.sh --schema --dry-run`, review, then run without `--dry-run`. Every existing repository now shows `unclassified` and is handled as a crown jewel.
3. **Classify crown jewels first.** Edit `github/daedalusforge-repo-values.json` for your repositories and run `--values`. Start with the repositories whose loss would hurt most.
4. **Create the ruleset in evaluate mode.** `./scripts/apply-custom-properties.sh --ruleset`. Read rule insights for two weeks, then set `"enforcement": "active"` and run `--ruleset` again.
5. **Build the register.** Run `scripts/ip_register.py` once by hand, then copy `.github/workflows/ip-register.yml` into your `factory-baseline` repository and configure the variables `IP_REGISTER_APP_ID`, `AZ_CLIENT_ID`, `AZ_TENANT_ID`, `AZ_SUBSCRIPTION_ID`, `EVIDENCE_STORAGE_ACCOUNT` and the secret `IP_REGISTER_APP_KEY`.
6. **Load the watchlists.** Upload `ip-register.csv` as watchlist `ip-register` (SearchKey `repository`) and `leavers-and-suppliers.csv` as watchlist `leavers-and-suppliers` (SearchKey `identity`).
7. **Deploy the Sentinel rule.** Map the columns in `GitHubAudit()` to your table, test the query on two weeks of data, then create a scheduled rule (hourly, look back 1 hour, entity Account = `Actor`).
8. **Adopt the runbook.** Wire the HR leaver signal and supplier contract end to a case in your ticketing system; run `scripts/offboarding_check.py` on the last day; both owners sign.
9. **Decide shipping forms.** Fill one `templates/shipping-form-decision-record.md` per edition; add `scripts/shipping_gate.py` before signing in each release pipeline.

## Verify

- `gh api /orgs/<organisation>/properties/schema --jq '.[].property_name'` lists the five properties.
- `python3 scripts/ip_register.py --org <organisation> --out register` prints a JSON summary; `with_gaps` falls week by week and reaches 0.
- `gh api /orgs/<organisation>/rulesets --jq '.[] | [.name, .enforcement] | @tsv'` shows the crown-jewel ruleset; rule insights show evaluated pushes.
- A test deploy key titled `<supplier-text>-test` on a crown-jewel repository appears as `revoke` in `offboarding_check.py`; after `--apply --confirm <organisation>` it is gone.
- A clone of a crown-jewel repository by a test identity listed in `leavers-and-suppliers` creates a High alert within the next rule run.
- `python3 scripts/shipping_gate.py <bundle> IP-2` returns exit code 1 for a bundle that contains a `.py` or `.pdb` file.

## Map into factory-baseline

| Kit file | Suggested path in `factory-baseline` |
|---|---|
| `github/custom-properties.json` | `policies/github/custom-properties.json` |
| `github/daedalusforge-repo-values.json` | `policies/github/repo-properties/values.json` |
| `github/rulesets/crown-jewel-ruleset.json` | `policies/github/rulesets/crown-jewel-ruleset.json` |
| `scripts/apply-custom-properties.sh` | `scripts/github/apply-custom-properties.sh` |
| `scripts/ip_register.py` | `scripts/ip/ip_register.py` |
| `.github/workflows/ip-register.yml` | `.github/workflows/ip-register.yml` |
| `scripts/offboarding_check.py` | `scripts/ip/offboarding_check.py` |
| `templates/offboarding-runbook.md` | `runbooks/offboarding-leavers-and-suppliers.md` |
| `queries/crown-jewel-access-by-leavers-and-suppliers.kql` | `detections/sentinel/github/crown-jewel-access-by-leavers-and-suppliers.kql` |
| `queries/leavers-and-suppliers.csv` | `detections/sentinel/watchlists/leavers-and-suppliers.csv` (sample only; the live list comes from HR and supplier management) |
| `templates/shipping-form-decision-record.md` | `templates/ip/shipping-form-decision-record.md` |
| `release/ip-shipping.yaml` | `policies/release/ip-shipping.yaml` |
| `scripts/shipping_gate.py` | `scripts/release/shipping_gate.py` |

## Disclaimer

Dates in the sample files are illustrative values around the status date. The DaedalusForge story in the articles counts in programme months instead (M0 = programme start), so the two are not meant to line up.

Illustrative samples for the blog series "The AI-Driven Software Factory on Microsoft" by Patrick Fontana. They reflect the author's personal view as a practitioner and are not an official Microsoft publication. API names, parameters, audit-log event names and table columns were checked against public documentation on 9 Dec 2026 where possible; items that could not be confirmed are listed in the deep dive's editorial notes. Verify against current documentation and test in a non-production organisation before use. Provided as is, without warranty. Nothing here is legal advice.
