<!--
Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: .specify/memory/constitution.md
Purpose: Non-negotiable principles for daedalusforge/assetops-scheduling; read by spec, coding and review agents before every task.
Guidelines: G-L4-4, G-L4-1, G-L6-6, G-L5-1
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
Location: GitHub Spec Kit creates the constitution under .specify/memory/ - verify the path for your Spec Kit version.
-->
# assetops-scheduling Constitution

## Core Principles

### I. Specification before code
No implementation task starts without a spec in `specs/<NNN-feature>/spec.md` that the product owner
has approved by pull request (H1). Every acceptance criterion has an ID (`AC-1`, `AC-2`, ...) and at
least one automated test that names it (`covers: AC-1`). The required check `ac-coverage` enforces this.

### II. Specs are deltas, not novels
A spec describes what changes for the user. Anything stable lives in this constitution, in ADRs,
in contracts or in `nfr.yaml`. A spec that takes longer to review than to implement is too long:
split it.

### III. Architecture decisions are binding
Every plan cites the ADRs in `docs/adr/` it relies on. A deviation needs a new or superseding ADR,
accepted by the architecture board before implementation starts.

### IV. Contracts first
Public interfaces change only through `api/openapi.yaml` and the event schemas in `events/`.
Breaking changes need a new major version and a migration note.

### V. Tenant isolation and data classification
Every query is scoped by tenant key (ADR-0009). Customer data is classified in `nfr.yaml`;
customer-confidential data never appears in logs, test fixtures or prompts.

### VI. Crown-jewel protection
The optimisation core under `src/optimizer/` is DaedalusForge's crown jewel. It stays in this repository,
is never copied into issues, prompts for external tools or other repositories, and changes to it
need two code-owner approvals.

### VII. Security and dependencies
No secrets in code, specs or instruction files. Dependencies come only from the internal feed.
A new third-party component needs security approval (H3) before it is added.

### VIII. Smallest sufficient change, human merge
Implement only what the approved spec and the task require. Agents propose (autonomy level A1):
they work on their own branch and open a draft pull request. A code owner who did not request the
change approves and merges it (H2). Agents never change workflows, rulesets, CODEOWNERS or this file.

## Quality bar

- Acceptance tests for every criterion; unit tests for non-trivial logic; no skipped tests on `main`.
- CodeQL: no new alerts of severity high or above; secret scanning with push protection stays on.
- Observability: every external call emits an OpenTelemetry span; alerts carry a correlation ID.

## Governance

Changes to this constitution go by pull request, reviewed by the tech lead of team Scheduling and the
architecture board. Agents may propose amendments in a pull request (A1); they never approve them.
Review this file at least once per quarter; keep it under ten principles.

**Version**: 1.0.0 | **Ratified**: programme month M1 (illustrative) | **Last amended**: programme month M2 (illustrative)
