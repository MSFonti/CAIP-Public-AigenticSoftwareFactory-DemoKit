<!--
Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: AGENTS.md
Purpose: Working agreement for every coding agent in daedalusforge/assetops-scheduling (Copilot cloud agent, partner agents, local agents).
Guidelines: G-L4-2, G-L5-1, G-L5-3, G-A2
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
-->
# Working agreement for agents in assetops-scheduling

You work as a proposing agent (autonomy level A1): you change code only on your own branch and open a
draft pull request. A human code owner who did not request your work reviews and merges it (H2).

## Build and test

- Set up: `make setup` (packages come from the internal feed only)
- Build: `make build`
- Tests: `make test` (runs `python3 -m unittest discover -s tests`)
- Acceptance-criterion coverage: `python3 scripts/check_ac_coverage.py --specs specs --tests tests`

## Inputs you must read first

1. `.specify/memory/constitution.md` – non-negotiable principles.
2. `specs/<NNN-feature>/spec.md` – what to build; acceptance criteria AC-1, AC-2, ...
3. `specs/<NNN-feature>/plan.md` and `tasks.md` – how to build it; your task ID.
4. The ADRs in `docs/adr/` that the plan cites; `api/openapi.yaml`; `nfr.yaml`.

## Scope rules

- Exactly one task from `tasks.md` per pull request.
- Write the acceptance test first; name the feature (`# spec: <NNN-feature>`) and the criterion (`# covers: AC-n`).
- Do not modify `.github/workflows/`, `CODEOWNERS`, `rulesets/`, `.specify/memory/` or `docs/adr/`.
  If a change there seems necessary, stop and explain why in the pull request.
- Do not touch `src/optimizer/` unless the task names it.
- Do not add third-party dependencies; propose them for security review (H3).
- If the spec is ambiguous, ask in the pull request instead of guessing.
- Stop after three failed CI iterations and summarise what blocks you.

## Pull request description (required)

- Issue: #<number> · Spec: `specs/<NNN-feature>/spec.md` · Task: T<nnn> · Covers: AC-n, ...
- Summary of the change in three to five bullet points.
- Link to the agent session log.
- Anything the reviewer must decide (open questions, trade-offs).

## Definition of done

- All required checks are green: build and tests, CodeQL, `ac-coverage`.
- No new CodeQL or secret-scanning findings.
- Copilot code review comments are addressed or answered.
- The pull request is marked ready for review by a person, never by the agent.
