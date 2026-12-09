<!--
Part 8 · The AI-Driven Software Factory on Microsoft · Starter Kit
File: templates/autonomy-board-evidence-pack.md
Purpose: Evidence pack and decision record for one autonomy promotion (H7) - one task class, one scope, one level.
Guidelines: G-A8, G-A14, G-A5, G-L1-6
Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
Copy to docs/autonomy-board/decisions/ABD-<number>.md and link it from the envelope pull request.
Thresholds are illustrative (from Part 2) and must be calibrated in your pilot.
-->
# ABD-<number>: Promote "<task class>" for <service or scope> from <current level> to <requested level>

## 1 Request

| Field | Value |
|---|---|
| Decision point | H7 – envelope change and autonomy promotion |
| Task class and scope | <task class> · <service> · <environment> |
| Agent identity and human sponsor | <agent id> · sponsor: <name> |
| Envelope | <path to envelope file> <old version> → <new version>, pull request #<number> |
| Requested by | Envelope owner (<team>) · issue #<number> |
| Service owner (consulted) | <name> |

## 2 Evidence at the current level (compiled by the governance agent, validated by AI enablement)

| Evidence | Threshold (illustrative) | Value | Source |
|---|---|---|---|
| Runs at the current level | at least 50 | <n> | Decision records, OpenTelemetry spans |
| Approved without modification | at least 95 % | <n> % | Decision records |
| Severity 1 or 2 incidents attributed to the agent | 0 | <n> | Incident records |
| Telemetry complete | yes, no gaps | <yes/no; gaps> | Azure Monitor, Sentinel |
| Envelope violation attempts | trend stable or falling | <n> | Hook decisions, Sentinel |
| Rehearsal against historical cases (runbook or SOP replay) | passed | <date, result> | Replay report |
| Kill-switch drill | passed within the agreed time | <date, result> | Drill log |
| Evaluations for current model, prompt and tool versions | passed | <link> | Foundry evaluations |
| Budget and stop conditions in the envelope | set | <tokens, actions, cost> | Envelope pull request |

## 3 Decision

- Outcome: approved / approved with conditions / rejected
- Conditions: <for example: business hours only for 30 days>
- Demotion triggers confirmed (automatic, one level): violation attempt, agent-caused incident, exhausted error budget, telemetry gap, model or prompt or tool change without passed evaluations
- Irreversible actions in this task class: <none / listed - they stay with a human (H5)>
- Next review: <date or board session>

## 4 Participants

Chair (governance): <name> · Security: <name> · SRE: <name> · AI enablement: <name> · Platform engineering: <name> · Informed: agent sponsor <name>

---

## Example (DaedalusForge, fictional): ABD-M12-03

| Field | Value |
|---|---|
| Task class and scope | evidence-assembly · AssetOps releases · F-INT |
| Agent identity and human sponsor | evaluation-agent-fint · sponsor: Luca Rossi |
| Envelope | envelopes/evaluation-agent-fint.yaml 1.3.0 → 2.0.0 |
| Requested by | Envelope owner (security engineering) |
| Current → requested level | A2 → A3 |

Evidence (fictional example values): 74 runs at A2; 97 % approved without modification; no severity 1 or 2 incident; telemetry complete; 3 blocked attempts to write outside the evidence store; replay against releases 3.1–3.4 passed; kill-switch drill passed in 4 minutes; evaluations passed for the current model version.

Decision: approved with conditions – A3 for evidence assembly only; the trust-level draft stays at A1 and the release approval (H4) stays with Luca Rossi. Next review in three board sessions. Chair: Aylin Demir; quorum security and SRE present (Sofia Brunner).
