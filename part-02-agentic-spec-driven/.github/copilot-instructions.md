<!--
Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: .github/copilot-instructions.md
Purpose: Repository-wide instructions for GitHub Copilot (chat, cloud agent and Copilot code review) in daedalusforge/assetops-scheduling.
Guidelines: G-L4-2, G-L6-3, G-L4-4
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
Note: instructions guide the model; they are not a security boundary. Rulesets, CODEOWNERS, permissions and the agent firewall enforce what matters.
-->
# Repository instructions for assetops-scheduling

This repository contains the Scheduling engine of DaedalusForge AssetOps: it plans maintenance work for
industrial assets. The optimisation core in `src/optimizer/` is crown-jewel code.

## Before you change anything

- Read `.specify/memory/constitution.md`, the spec in `specs/<NNN-feature>/spec.md` and the ADRs that `plan.md` cites.
- Work only on the task named in the issue or pull request (`specs/<NNN-feature>/tasks.md`).
- If the spec is ambiguous or contradicts an ADR, stop and ask in the pull request. Do not guess.

## Coding standards

- Python 3.12; type hints on all public functions; format with the repository formatter (`make fmt`).
- Public API changes start in `api/openapi.yaml`; never change an existing operation incompatibly.
- Every repository query takes the tenant key as its first argument (ADR-0009). No cross-tenant joins.
- Errors: return `application/problem+json`; never expose stack traces or internal IDs.
- Logging: use `assetops.logging.get_logger`; never log readings, customer names or asset locations
  (data class "customer-confidential" in `nfr.yaml`).
- Emit an OpenTelemetry span for every external call (database, queue, HTTP).

## Tests

- Write the acceptance test first. Name the feature once per test file (`# spec: <NNN-feature>`) and the
  criterion in every test (`# covers: AC-n`).
- Run `make test` and `python3 scripts/check_ac_coverage.py --specs specs --tests tests` before you finish.
- Never weaken or delete an existing assertion to make a test pass; explain the conflict instead.

## Dependencies and security

- Install packages only from the internal feed configured in the environment.
- Do not add a third-party dependency; propose it in the pull request for security review (H3).
- No secrets, tokens or connection strings in code, tests, specs or comments.

## Review focus (also used by Copilot code review)

- Every acceptance criterion of the spec is covered by a test that names it.
- Contract compatibility with `api/openapi.yaml` and the event schemas.
- Tenant scoping on every query; data classification respected in logs and fixtures.
- No changes to `.github/workflows/`, `CODEOWNERS`, rulesets or the constitution.
