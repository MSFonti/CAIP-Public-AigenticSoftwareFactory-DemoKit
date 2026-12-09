<!--
Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: specs/014-maintenance-threshold-alerts/spec.md
Purpose: Example feature spec for DaedalusForge AssetOps (Scheduling engine) with acceptance-criterion IDs; input contract for the coding agent; approved by pull request (H1).
Guidelines: G-L4-1, G-L4-4, G-L4-5, G-L6-6
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
-->
# Feature Specification: Maintenance threshold alerts

**Feature Branch**: `014-maintenance-threshold-alerts`
**Repository**: `daedalusforge/assetops-scheduling`
**Created**: programme month M2 (illustrative)
**Status**: Implemented
**Approved by (H1)**: product owner, team Scheduling – spec pull request merged with tech-lead review

## Why

Maintenance planners learn too late that an asset drifts out of its safe operating range.
Operators already send condition readings (vibration, temperature, operating hours) to AssetOps.
This feature turns a reading that crosses a configured threshold into an alert and, for critical
alerts, a proposed maintenance slot. Planners stay in charge: the engine proposes, it never books.

## User Scenarios & Testing *(mandatory)*

### User Story 1 – Alert on threshold breach (Priority: P1)

A maintenance planner wants to see an alert as soon as an asset reading crosses its threshold.

- **AC-1**: Given asset P-101 with a warning threshold of 7.1 mm/s vibration, When a reading of 7.4 mm/s arrives, Then one alert with severity "warning" is created for P-101 and metric "vibration".
- **AC-2**: Given an open alert for P-101 and metric "vibration", When further readings above the threshold arrive within the suppression window (default 30 minutes), Then no additional alert is created.

### User Story 2 – Propose a maintenance slot for critical alerts (Priority: P1)

A planner wants a proposal, not a booking, when an asset reaches a critical value.

- **AC-3**: Given asset P-101 with a critical threshold of 11.0 mm/s, When a reading of 11.2 mm/s arrives, Then the alert has severity "critical" and carries a proposed maintenance slot that starts within 72 hours; the slot has state "proposed" and is never booked automatically.

### User Story 3 – Keep tenants apart (Priority: P1)

A SaaS customer must never see another customer's alerts.

- **AC-4**: Given readings for assets of tenants "tenant-a" and "tenant-b", When tenant-a lists its alerts, Then only alerts of tenant-a are returned.

### Edge cases

- A reading without a configured threshold creates no alert and is logged at debug level.
- Readings older than 24 hours are ignored for alerting (late batch uploads).

## Requirements *(mandatory)*

### Functional requirements

- **FR-001**: The system MUST evaluate every incoming reading against the asset's thresholds (AC-1, AC-3).
- **FR-002**: The system MUST suppress duplicate alerts per asset and metric within the suppression window (AC-2).
- **FR-003**: The system MUST attach a proposed slot to critical alerts and MUST NOT book it (AC-3).
- **FR-004**: The system MUST scope alert queries to the caller's tenant (AC-4).

### Architecture inputs (factory extension)

- ADRs: ADR-0003 event ingestion through the readings queue; ADR-0009 tenant isolation by tenant key on every query
- Contract: `api/openapi.yaml`, new operation `listAlerts` (non-breaking); event schema `events/alert-raised.v1.json`
- Non-functional: `nfr.yaml` entries `alerts.latency.p95` (≤ 60 s from reading to alert) and `data.class` (customer-confidential)

## Success Criteria *(mandatory)*

- **SC-001**: 95 % of alerts appear within 60 seconds of the reading (measured in the pilot tenant).
- **SC-002**: Planners accept at least half of the proposed slots unchanged after four weeks (illustrative target).

## Out of scope

- Automatic booking of maintenance slots or work orders.
- Notifications by e-mail or SMS (separate feature).
