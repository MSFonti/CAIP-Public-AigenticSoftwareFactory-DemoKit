<!--
Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: templates/tasks-template.md
Purpose: Task list template - small, independently reviewable tasks, each tagged with the acceptance
         criteria it serves, so that one agent session produces one reviewable pull request.
Guidelines: G-L4-1, G-L5-3, G-A5
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
Use: copy to specs/<NNN-short-name>/tasks.md after the plan is reviewed.
-->
# Tasks: <feature name>

**Spec**: `specs/<NNN-short-name>/spec.md`  **Plan**: `specs/<NNN-short-name>/plan.md`

## Format

`- [ ] T<nnn> [P] [AC-n, ...] <action> in <file or module> – <done when>`

- `T<nnn>`: task ID, unique within the feature (T001, T002, ...).
- `[P]`: may run in parallel with other `[P]` tasks (different files, no shared state).
- `[AC-n, ...]`: acceptance criteria this task serves; tests written in the task name them (`covers: AC-n`).
- One task = one agent session = one pull request. A task that touches more than about 400 changed lines is too big.

## Phase 1 – Contracts and scaffolding

- [ ] T001 [AC-1] Add operation <name> to api/openapi.yaml (non-breaking) – contract check green
- [ ] T002 [P] Add configuration keys to nfr.yaml and settings module – unit tests green

## Phase 2 – Behaviour, test first

- [ ] T003 [AC-1, AC-2] Write acceptance tests in tests/<module>.py, then implement <behaviour> – tests green
- [ ] T004 [P] [AC-3] Write acceptance tests, then implement <behaviour> – tests green

## Phase 3 – Completion

- [ ] T005 Update documentation and runbook entries for <feature> – docs build green
- [ ] T006 Set the spec status to Implemented – ac-coverage reports every AC covered

## Rules for agents working on these tasks

- Work on exactly one task per pull request; name the task ID and AC IDs in the pull request description.
- Link the issue, the spec, the task and the session log in the pull request (pull request evidence, G-L5-3).
- Stop and ask in the pull request if the spec or plan is ambiguous; never guess.
- Never change .github/workflows/, CODEOWNERS, rulesets or the constitution.
