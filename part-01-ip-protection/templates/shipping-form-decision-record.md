<!--
Part 1 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: templates/shipping-form-decision-record.md
Purpose: Decision record for the shipping form of one edition or deliverable (IP release, H9).
Guidelines: G-IP6, G-IP8, G-IP10
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
-->

# Shipping-form decision record

| Field | Value |
|---|---|
| Record ID | `SF-<yyyy>-<nnn>` |
| Product and edition | `<product>` · `<edition>` (SaaS / PaaS in customer tenant / customer-hosted product) |
| Deliverable | `<component or package>` · repositories: `<owner/repo>` |
| Receiving party | `<customer or partner>` · CRA role of the receiver: `<operator / distributor / manufacturer>` |
| IP level of the source repositories | `<IP-0 … IP-5>` (from the IP register) |
| Proposed by | Release owner `<name>` |
| Decided by | IP owner `<name>` (accountable), legal consulted `<name>` |
| Date | `<yyyy-mm-dd>` |

## 1. Options considered

| Form | Customer receives | Stays with the producer | Residual risk | Fit for this deal |
|---|---|---|---|---|
| SaaS – API boundary | API access and outputs | Everything | Scraping, prompt extraction | `<yes/no + reason>` |
| IP-1 Licensed source | Source under licence or assignment | Rights only | High | `<yes/no + reason>` |
| IP-2 Binary with attestation | Signed binaries or images; source in escrow | Source, tests, symbols, specs | Medium: reverse engineering | `<yes/no + reason>` |
| IP-3 Managed application | Running solution in a locked managed resource group | Code access, operations know-how | Low to medium | `<yes/no + reason>` |
| IP-4 Delegated management | An operated service | Automation, runbooks, queries | Low for operational IP | `<yes/no + reason>` |
| IP-5 Sealed package | Encrypted package; key only for an attested trusted execution environment | Key, algorithm in clear text | Low; performance cost | `<yes/no + reason>` |

## 2. Decision

- Chosen form: `<form>`
- Reason (two to four sentences): `<reason>`
- Conditions: shipping gate passes at `<level>`; per-customer pull token expiring after `<days>` days;
  escrow events `<insolvency, end of support, …>`; modification rights `<none / configuration only / …>`.

## 3. What the customer may and may not receive

| Item | Allowed | Note |
|---|---|---|
| Source code, tests, symbols | `<yes/no>` | Only at IP-1 |
| Specifications and agent instructions | `<yes/no>` | Interfaces and acceptance criteria only, unless IP-1 |
| SBOM | `<yes/no>` | Under access control, not public |
| Runbooks and detection content | `<yes/no>` | Generic version only, unless IP-4 is operated by the producer |
| CRA evidence tier | `<public / customer / authority>` | Released per tier by this record |

## 4. Review

- Next review: `<date>` or on a change of edition, receiver or CRA role.
- Linked records: licence letter `<id>`, escrow agreement `<id>`, exchange record `<id>`.

Signed: IP owner `<name, date>` · Legal (consulted) `<name, date>`
