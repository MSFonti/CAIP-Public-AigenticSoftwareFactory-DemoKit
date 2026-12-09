<!--
Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: templates/spec-template.md
Purpose: Feature spec template - the GitHub Spec Kit spec structure plus three factory conventions:
         acceptance-criterion IDs, a status line read by the ac-coverage check, and architecture inputs.
Guidelines: G-L4-1, G-L4-4, G-L4-5, G-L6-6
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
Use: copy to specs/<NNN-short-name>/spec.md (or register it as a Spec Kit preset). Delete the guidance comments.
-->
# Feature Specification: <feature name>

**Feature Branch**: `<NNN-short-name>`
**Repository**: `<owner>/<repository>`
**Created**: <yyyy-mm-dd>
**Status**: Draft
**Approved by (H1)**: <product owner role> – filled in when the spec pull request is approved

<!-- Status values: Draft -> Approved (H1 recorded) -> Implemented (all tasks done, every AC tested). -->

## Why

<Two to four sentences: the user problem, who has it, what changes for them. No solution design here.>

## User Scenarios & Testing *(mandatory)*

### User Story 1 – <title> (Priority: P1)

<One sentence: who wants what, and why.>

- **AC-1**: Given <context>, When <action>, Then <observable outcome>.
- **AC-2**: Given <context>, When <action>, Then <observable outcome>.

### User Story 2 – <title> (Priority: P2)

- **AC-3**: Given <context>, When <action>, Then <observable outcome>.

<!--
Rules for acceptance criteria
- Number them AC-1, AC-2, ... once per spec; never reuse or renumber an ID after H1. Retire an ID by striking it through.
- One observable outcome per criterion; use concrete values (7.1 mm/s, 30 minutes, 403).
- Every criterion will be named by at least one test ("covers: AC-n"); the ac-coverage check enforces it.
- Mark open questions as [NEEDS CLARIFICATION: question]. An Approved spec must not contain any.
-->

### Edge cases

- <Boundary or error case that is not a separate acceptance criterion.>

## Requirements *(mandatory)*

### Functional requirements

- **FR-001**: The system MUST <capability> (AC-1).
- **FR-002**: The system MUST <capability> (AC-2, AC-3).

### Architecture inputs (factory extension)

- ADRs: <ADR-nnnn title>, <ADR-nnnn title>
- Contracts: <api/openapi.yaml operation> (<new | changed, non-breaking | breaking>); <event schema>
- Non-functional: <nfr.yaml keys, for example latency.p95, data.class>

## Success Criteria *(mandatory)*

- **SC-001**: <measurable outcome after release, with target value and measurement point>

## Out of scope

- <What this feature deliberately does not do.>
