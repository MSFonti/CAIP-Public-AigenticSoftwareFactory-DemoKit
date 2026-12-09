<!--
Part 4 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: templates/operability-contract.md
Purpose: Operability contract that a product team (development factory) fills in per service and release
         and ships in the application passport. The readiness gate checks every referenced file;
         a ticked box without its file fails the gate. Includes the runbook (SOP) skeleton in section 4.
Guidelines: G-A9, G-A12, G-A13, G-L10-1, G-A6
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
-->

# Operability contract: <service-name> <version>

Filled in by the product team, reviewed by the tech lead at the specification decision, checked by the
readiness gate before the release goes to the integration factory. Example values show DaedalusForge's
scheduling service after the incident of release 3.4 (fictional).

| Field | Value |
|---|---|
| Service ID (tag `sf-service-id`) | `<service-id>` (example: `assetops-scheduling`) |
| Repository | `<org>/<repo>` (example: `daedalusforge/assetops-scheduling`) |
| Product team and tech lead | `<team>`, `<tech-lead>` (example: Scheduling, Jonas Weber) |
| Service owner (accountable for release and irreversible decisions) | `<service-owner>` |
| Operations factory instance | `<instance>` (example: `ops-ch-saas`) |
| Criticality | `<critical / standard>` |
| Contract version | `<semver>` |

## 1 Service level objectives (SLOs as code)

- [ ] `ops/slo.yaml` present and valid: availability, latency (p95), error-budget window
- [ ] Error-budget policy states what happens when the budget is spent (change freeze, agent demotion to Review)

## 2 Telemetry contract

- [ ] `ops/otel-contract.yaml`: signals, pinned OpenTelemetry semantic-convention version, mandatory resource attributes (`service.name`, `service.version`, `deployment.environment.name`, `factory.service.id`)
- [ ] Every scheduled batch and background job emits its own spans and a heartbeat metric
- [ ] No personal data in attributes; prompt and response content capture off, or data-protection approval attached
- [ ] Synthetic span test green in CI; health-model entities discovered

## 3 Evaluation sets for AI components

- [ ] `assurance/datasets/<component>-eval.yaml`: quality cases with ground truth
- [ ] Indirect prompt injection cases for every document, ticket or tool output the assistant reads
- [ ] Thresholds proposed (final values are set by the autonomy board)
- [ ] Cases added for every agent misbehaviour since the last release (linked issues)

## 4 Runbooks as code (SOPs)

One file per expected failure mode in `ops/sops/`. The operations agent loads them as skills.
Every step names its side-effect class and autonomy level; irreversible steps are explicit human decisions.

```yaml
sop: <sop-id>                       # example: sop-scheduling-replanning-overload
service: <service-id>
trigger: <alert or health-state condition>
preconditions: [<condition>, <condition>]
steps:
  - { id: 1, action: <diagnose>,  side_effect: none,         level: A3 }
  - { id: 2, action: <mitigate>,  side_effect: reversible,   level: A3, compensation: <undo> }
  - { id: 3, action: <escalate>,  side_effect: irreversible, level: A1, decision: H5, decider: <role> }
stop_conditions: [<condition>]
evidence: [timeline, queries, hook_decisions, health_state]
replayed_against: [<incident-id or synthetic case>]
last_reviewed_by: <service-owner>
```

- [ ] One SOP per expected failure mode, including every nightly or batch job
- [ ] Each SOP replayed read-only against a historical or synthetic incident (record attached)

## 5 Envelope proposal

- [ ] `ops/envelope-proposal.yaml`: task classes, proposed levels, never-list, budgets
- [ ] Marked as a proposal: the operations factory binds it to its own identities and roles (autonomy board decision)

## 6 Rollback path and reversibility

- [ ] Rollback tested (slot swap or previous release) in the last 30 days, record attached
- [ ] New behaviour behind feature flags; kill flag named
- [ ] Database changes follow expand-and-contract; no destructive migration in this release, or a human-decision plan attached
- [ ] Restore procedure for data written by batch jobs: side-by-side restore and targeted repair documented

## 7 Service-graph fragment

- [ ] `graph/<service-id>.json`: dependencies, owner, tier, data classes

## 8 Evidence by default

- [ ] Provenance attestation, SBOM, test results (JUnit, SARIF) produced by the build
- [ ] Incident-derived regression tests since the last release linked

## Sign-off

| Role | Name | Date |
|---|---|---|
| Tech lead (operability approved at the specification decision) | | |
| Service owner | | |
| Operations factory (envelope owner) | | |
| Readiness gate result (automatic) | green / amber / red | |
