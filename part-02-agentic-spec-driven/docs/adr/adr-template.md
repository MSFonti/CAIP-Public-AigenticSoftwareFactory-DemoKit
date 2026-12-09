<!--
Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: docs/adr/adr-template.md
Purpose: Architecture decision record template - a short, machine-readable decision that agents read
         (via AGENTS.md and plan.md) and that reviewers and checks can cite by ID.
Guidelines: G-L4-4
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
Use: copy to docs/adr/<nnnn>-<short-title>.md. Keep it to one page. Status changes go by pull request,
     approved by the architecture board (CODEOWNERS). Delete this comment so that the front matter comes first.
-->
---
id: ADR-<nnnn>
title: <short decision title>
status: proposed            # proposed | accepted | superseded | deprecated
date: <yyyy-mm-dd>
deciders: [architecture-board, <team tech lead>]
supersedes: []              # for example [ADR-0004]
superseded_by: []
applies_to: [<repository or path glob, for example daedalusforge/assetops-scheduling:src/alerts/**>]
checks: [<optional: name of a check that enforces this decision, for example tenant-key-lint>]
---

# ADR-<nnnn>: <short decision title>

## Context

<What forces are at play: requirements, constraints, risks. Two to five sentences.>

## Decision

<The decision in one or two sentences, in active voice: "We will ...".>

## Rules for implementers and agents

- <Concrete, checkable rule 1, for example: every repository query takes tenant_key as its first parameter.>
- <Concrete, checkable rule 2.>

## Consequences

- Positive: <what becomes easier or safer>
- Negative: <what becomes harder; what it costs>
- Follow-up: <tasks, checks or migrations this decision requires>

## Alternatives considered

- <Alternative A> – rejected because <reason>
- <Alternative B> – rejected because <reason>
