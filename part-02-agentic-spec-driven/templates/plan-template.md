<!--
Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: templates/plan-template.md
Purpose: Implementation plan template - turns an approved spec into a technical approach that cites
         the constitution, ADRs, contracts and non-functional requirements the agents must respect.
Guidelines: G-L4-4, G-L4-1, G-L5-3
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
Use: copy to specs/<NNN-short-name>/plan.md after H1. The spec agent may draft it (A1); the tech lead reviews it.
-->
# Implementation Plan: <feature name>

**Spec**: `specs/<NNN-short-name>/spec.md` (Status: Approved)
**Branch**: `<NNN-short-name>`
**Plan author**: <spec agent session link | person>  **Reviewed by**: <tech lead>

## Summary

<Three sentences: what will be built, where in the code base, and the main technical choice.>

## Technical context

| Item | Value |
|---|---|
| Language and runtime | <for example Python 3.12> |
| Main dependencies | <frameworks already approved; no new third-party component without H3> |
| Storage and messaging | <databases, queues, topics touched> |
| Test approach | <acceptance tests per AC ID, unit tests, contract tests> |
| Target environments | <pr-preview, test; production only via release approval> |

## Constitution check

| Principle | How this plan complies | Deviation (needs ADR) |
|---|---|---|
| I. Specification before code | <spec approved in PR #nnn> | <none> |
| III. Architecture decisions are binding | <ADRs cited below> | <none> |
| IV. Contracts first | <contract changes listed below> | <none> |
| V. Tenant isolation | <how queries are scoped> | <none> |

## Architecture inputs used

- ADRs: <ADR-nnnn – title – how it constrains this plan>
- Contracts: <file and operation; compatibility statement>
- Non-functional requirements: <nfr.yaml key – target – how it will be tested>

## Design

<Components, data flow and error handling in a few paragraphs or a short list. Name the files and
modules that change. Keep crown-jewel code (for example src/optimizer/) out of scope unless the spec
requires it; changes there need two code-owner approvals.>

## Acceptance criteria to tests

| AC ID | Test module | Test type |
|---|---|---|
| AC-1 | <tests/test_x.py> | <acceptance> |
| AC-2 | <tests/test_x.py> | <acceptance> |

## Risks and open points

- <risk> – <mitigation>
- No open point may remain when tasks are generated.

## Rollback

<How to revert the change safely: feature flag, migration down-path, or revert of the merge commit.>
