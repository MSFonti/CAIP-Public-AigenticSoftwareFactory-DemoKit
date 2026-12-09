# Starter Kit – Part 8: Introducing the Factory (operating model, roles, metrics, roadmap)

Part 8 · The AI-Driven Software Factory on Microsoft · Starter Kit. All files are illustrative samples, checked against current documentation on 2026-12-09. DaedalusForge and all names are fictional.

## Purpose

This kit lets you run the AI-driven software factory as an internal product. It contains the operating model as code (teams, one accountable team per layer, roles with holder and deputy, agent sponsors, decision rights), the four cadences, a metric catalogue with a counter-metric for every metric, a baseline collector for GitHub data, a KQL query for system-level flow metrics, an evidence pack and issue form for the autonomy board, the roadmap with phase exit criteria and a business-case worksheet.

Companion articles: Part 8 main article and deep dive "Introducing the Factory: Operating Model, Roles, Metrics and Roadmap".

## Prerequisites

- GitHub Enterprise Cloud with Copilot Business, Copilot Enterprise or Copilot access; a governance repository with CODEOWNERS for governance (GOV) and platform engineering (PET).
- The enterprise policy "Copilot usage metrics" enabled; a GitHub App token with the enterprise permission "Enterprise Copilot metrics" (read) and repository "Pull requests" (read) for the collector.
- Python 3.10 or later; `pip install pyyaml==6.0.2` for the two check scripts (the collector uses the standard library only).
- A Log Analytics workspace with one record per production deployment (custom table, mapped to `FactoryDeployments_CL`).
- Named people: executive sponsor, factory product owner, autonomy board chair, finance owner for AI credits; data protection and employee representatives consulted before any usage telemetry is collected.

## Files

| File | What it does | Guideline IDs | Used in example |
|---|---|---|---|
| `factory/operating-model.yaml` | DaedalusForge's operating model: teams, roles with holder and deputy, accountability per layer, decision rights, separations, machine-approval rule, agents with sponsors and task-class levels, cadences | G-L1-6, G-L1-7, G-L2-5, G-A8, G-A14, G-L13-2 | 1 |
| `factory/cadences.yaml` | Continuous demotion, weekly, monthly, quarterly and post-event cadences and phase gates with chair, inputs, decisions and evidence | G-L1-6, G-L1-5, G-L1-7, G-L13-1, G-L13-2, G-L13-3, G-A14 | 2 |
| `tools/check_operating_model.py` | Required check: one allowed accountable team per layer, named holders and deputies, decision owners H1–H9, sponsored agents, code stays at A1, cadence ids match | G-L1-6, G-L2-5, G-A8, G-A14 | 1 |
| `metrics/metrics-catalogue.yaml` | 25 metrics in six families with definition, formula, source, owner, review cadence, level and counter-metric | G-L13-1, G-L13-3, G-L13-4, G-L13-5 | 3 |
| `tools/check_catalogue.py` | Guardrail check: required fields, all six families, valid counter-metrics, team or system level only, known review cadences | G-L13-1, G-L13-4, G-L13-5 | 3 |
| `tools/baseline-collector.py` | Collects pull request lead time and agent share per repository and week, plus the enterprise Copilot usage metrics reports (API version 2026-03-10), into CSV | G-L13-1, G-L13-4, G-L13-5 | 4 |
| `queries/system-metrics.kql` | Flow metrics per product team and for the whole factory, baseline window versus current window | G-L13-1, G-L13-4, G-L13-5 | 5 |
| `templates/autonomy-board-evidence-pack.md` | Evidence pack and decision record for one promotion, with a filled fictional example | G-A8, G-A14, G-A5, G-L1-6 | 6 |
| `.github/ISSUE_TEMPLATE/autonomy-promotion.yml` | Issue form for promotion requests; cannot be filed without evidence | G-A8, G-A14, G-A5 | 6 |
| `roadmap/roadmap.yaml` | Phases in programme months, milestones (pilot M7, wave 1 M9.5), waves, autonomy per task class, DaedalusForge story beats | G-L1-7, G-L13-4, G-A8 | 7 |
| `roadmap/phase-exit-criteria.yaml` | Exit criteria per gate (P0 to P1, P1 to pilot, pilot to wave 1, wave to next wave) with evidence and owner | G-L1-7 and the guidelines named per criterion | 7 |
| `templates/business-case-worksheet.csv` | Cost, benefit and counter drivers with metric id, baseline, current value, volume, unit value and range (see note below) | G-L13-3, G-L13-4 | 8 |
| `.github/workflows/operating-model-checks.yml` | Runs both checks on pull requests and the collector every Monday; uploads CSV artefacts | G-L1-6, G-L13-4, G-L13-5 | 9 |

Note on the CSV file: CSV has no comment syntax, so its header lives here. Columns: `driver_type` (cost, benefit or counter), `driver`, `metric_id` (from the catalogue), `unit`, `baseline_value`, `current_value`, `volume_per_year`, `unit_value_chf` (from your finance team), `annual_effect_chf_low` and `annual_effect_chf_high` (a range, never a single number), `attribution` (factory or shared with other changes), `source`, `owner`, `notes`. Values 9.5/4, 14/11, 6/2, 9/0 and 5.5/7.0 are DaedalusForge's fictional example values; replace every `<value>` with your own.

## How to use

1. Copy `factory/`, `metrics/`, `tools/` and `.github/` into your governance repository (or into `factory-baseline`, see the mapping below).
2. Replace DaedalusForge's names in `factory/operating-model.yaml` with your holders and deputies; list your agents with sponsor, envelope owner and task-class levels.
3. Run `python tools/check_operating_model.py factory/operating-model.yaml --cadences factory/cadences.yaml` until it reports 0 findings; make the workflow job `check` a required status check.
4. Review `metrics/metrics-catalogue.yaml` with data protection and employee representatives; tag the version that serves as baseline (for example `baseline-m5-m6`).
5. Run `tools/baseline-collector.py` weekly (workflow job `collect`) and load the CSV files and `queries/system-metrics.kql` into the dashboard of the weekly flow review.
6. Book the cadences from `factory/cadences.yaml` in the calendars of the chairs.
7. File promotion requests with the issue form and decide them with the evidence pack template.
8. Decide each phase gate against `roadmap/phase-exit-criteria.yaml`; update `roadmap/roadmap.yaml` and the business-case worksheet after each wave.

## Verify

- `python tools/check_operating_model.py factory/operating-model.yaml --cadences factory/cadences.yaml` → `0 finding(s) in factory/operating-model.yaml (version 1.2.0)`.
- `python tools/check_catalogue.py metrics/metrics-catalogue.yaml --cadences factory/cadences.yaml` → `catalogue OK: 25 metrics, 0 finding(s)`.
- Negative test: set `taskClasses: {code-change: A2}` for an agent → the operating model check fails with "agent-written code stays at A1".
- `python tools/baseline-collector.py pulls --repos <owner>/<repo> --since <yyyy-mm-dd>` writes `out/pulls-<date>.csv` and `out/pulls-summary-<date>.csv`.
- The KQL query returns rows with `Level` = team and system and `Period` = baseline and current.
- The issue form appears under "New issue" in the governance repository.

## Map into factory-baseline

| Kit file | Suggested path in `factory-baseline` |
|---|---|
| `factory/operating-model.yaml` | `governance/operating-model.yaml` |
| `factory/cadences.yaml` | `governance/cadences.yaml` |
| `tools/check_operating_model.py` | `tools/governance/check_operating_model.py` |
| `metrics/metrics-catalogue.yaml` | `metrics/catalogue.yaml` |
| `tools/check_catalogue.py` | `tools/metrics/check_catalogue.py` |
| `tools/baseline-collector.py` | `tools/metrics/baseline-collector.py` |
| `queries/system-metrics.kql` | `queries/metrics/system-metrics.kql` |
| `templates/autonomy-board-evidence-pack.md` | `docs/autonomy-board/templates/evidence-pack.md` |
| `.github/ISSUE_TEMPLATE/autonomy-promotion.yml` | `.github/ISSUE_TEMPLATE/autonomy-promotion.yml` |
| `roadmap/roadmap.yaml` | `governance/roadmap.yaml` |
| `roadmap/phase-exit-criteria.yaml` | `governance/phase-exit-criteria.yaml` |
| `templates/business-case-worksheet.csv` | `docs/business-case/worksheet.csv` |
| `.github/workflows/operating-model-checks.yml` | `.github/workflows/operating-model-checks.yml` |

## Disclaimer

Dates in the sample files are illustrative values around the status date. The DaedalusForge story in the articles counts in programme months instead (M0 = programme start), so the two are not meant to line up.

Illustrative samples, provided as is, without warranty. Verify API versions, permissions, report fields and product statuses against current Microsoft and GitHub documentation before use (checked 2026-12-09). Thresholds, durations, weights and all DaedalusForge values are fictional and must be calibrated with your own baseline. Usage telemetry concerns people: report at team or system level only and clarify data-protection and co-determination requirements with your own counsel. Not legal advice.
