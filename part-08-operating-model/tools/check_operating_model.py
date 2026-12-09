# Part 8 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: tools/check_operating_model.py
# Purpose: Validate factory/operating-model.yaml (and optionally factory/cadences.yaml) as a required
#          status check: one accountable team per layer, named holders and deputies, decision owners,
#          sponsored agents, separations of duty and the rule that agent-written code stays at A1.
# Guidelines: G-L1-6, G-L2-5, G-A8, G-A14
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage:  python tools/check_operating_model.py factory/operating-model.yaml [--cadences factory/cadences.yaml]
# Requires: Python 3.10+, pyyaml (pip install pyyaml==6.0.2)
# Exit code 0 = no findings, 1 = findings (printed as GitHub Actions ::error:: annotations).
import argparse
import sys

import yaml

LAYERS = [f"L{i}" for i in range(1, 14)]
ACCOUNTABLE_TEAMS = {"GOV", "CFT", "PET", "AIE", "SEC", "SOC", "SRE", "PRD"}  # never EXT, AGT or MSGH
DECISION_POINTS = ["H1", "H2", "H3", "H4", "H5", "H6", "H7", "H8a", "H8b", "H9"]
LEVELS = ["A0", "A1", "A2", "A3", "A4"]
CODE_TASK_CLASSES = {"code-change"}  # agent-written code stays at A1 (human merge decides)


def named(value) -> bool:
    """A holder or deputy counts as named if it is a non-empty string without <placeholder> brackets."""
    return isinstance(value, str) and value.strip() != "" and "<" not in value


def check_model(model: dict) -> list[str]:
    findings: list[str] = []
    teams = model.get("teams", {})

    accountability = model.get("accountability", {})
    for layer in LAYERS:
        team = accountability.get(layer)
        if team not in ACCOUNTABLE_TEAMS:
            findings.append(f"{layer}: accountable team missing or not allowed ({team})")
    extra = sorted(set(accountability) - set(LAYERS))
    if extra:
        findings.append(f"accountability: unknown layers {extra}")

    for team_id in sorted(set(accountability.values()) & ACCOUNTABLE_TEAMS):
        team = teams.get(team_id, {})
        if not (named(team.get("lead")) and named(team.get("deputy"))):
            findings.append(f"team {team_id}: accountable team needs a named lead and deputy")

    roles = model.get("roles", {})
    for name, role in roles.items():
        if isinstance(role, dict) and "holder" in role:
            if not named(role.get("holder")):
                findings.append(f"role {name}: holder is vacant")
            if not named(role.get("deputy")):
                findings.append(f"role {name}: deputy is vacant")
            if role.get("holder") == role.get("deputy"):
                findings.append(f"role {name}: holder and deputy must be different people")

    board = roles.get("autonomyBoard", {})
    for required in ("SEC", "SRE"):
        if required not in board.get("quorum", []):
            findings.append(f"autonomyBoard: quorum must include {required}")

    rights = model.get("decisionRights", {})
    findings += [f"{h}: no decision owner" for h in DECISION_POINTS if not rights.get(h)]

    separations = model.get("separations", {})
    if separations.get("agentPullRequestRequesterNeverApproves") is not True:
        findings.append("separations: the requester of an agent pull request must never approve it")
    kill_switch = separations.get("killSwitchHolder")
    if kill_switch not in ACCOUNTABLE_TEAMS:
        findings.append("separations: killSwitchHolder must be an accountable team (usually SOC)")

    approvals = model.get("machineApprovals", {}).get("copilotCodeReviewApprovals", {})
    if approvals.get("enabled") and approvals.get("countsAsSecondHumanReview"):
        findings.append("machineApprovals: a Copilot approval must not replace the second human review (H2)")

    kill_switch_holders = {
        (teams.get(kill_switch) or {}).get("lead"),
        (teams.get(kill_switch) or {}).get("deputy"),
    }
    for agent in model.get("agents", []):
        agent_id = agent.get("id", "<unnamed agent>")
        sponsor = agent.get("sponsor")
        if not named(sponsor):
            findings.append(f"agent {agent_id}: no named human sponsor")
        elif sponsor in kill_switch_holders:
            findings.append(f"agent {agent_id}: sponsor must not hold the kill switch")
        if agent.get("envelopeOwner") not in ACCOUNTABLE_TEAMS:
            findings.append(f"agent {agent_id}: envelope owner must be an accountable team")
        for task_class, level in (agent.get("taskClasses") or {}).items():
            if level not in LEVELS:
                findings.append(f"agent {agent_id}/{task_class}: unknown autonomy level {level}")
            elif task_class in CODE_TASK_CLASSES and LEVELS.index(level) > 1:
                findings.append(f"agent {agent_id}/{task_class}: agent-written code stays at A1")
            elif level == "A4" and not agent.get("policyException"):
                findings.append(f"agent {agent_id}/{task_class}: A4 needs a recorded policy exception")
        if not agent.get("taskClasses"):
            findings.append(f"agent {agent_id}: no task classes with autonomy levels")

    for cadence in model.get("cadences", []):
        if not cadence.get("chair"):
            findings.append(f"cadence {cadence.get('id')}: no chair")
        if not (cadence.get("every") or cadence.get("after")):
            findings.append(f"cadence {cadence.get('id')}: needs 'every' or 'after'")
    return findings


def check_cadences(model: dict, cadences: dict) -> list[str]:
    in_model = {c.get("id") for c in model.get("cadences", [])}
    in_file = {c.get("id") for c in cadences.get("cadences", [])}
    findings = [f"cadence {c}: in operating model but not in cadences file" for c in sorted(in_model - in_file)]
    findings += [f"cadence {c}: in cadences file but not in operating model" for c in sorted(in_file - in_model)]
    groups = {c.get("group") for c in cadences.get("cadences", [])}
    for required in ("weekly", "monthly", "quarterly", "post-event"):
        if required not in groups:
            findings.append(f"cadences: no {required} cadence defined")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the factory operating model (G-L1-6).")
    parser.add_argument("model", nargs="?", default="factory/operating-model.yaml")
    parser.add_argument("--cadences", help="optional path to factory/cadences.yaml")
    args = parser.parse_args()

    with open(args.model, encoding="utf-8") as f:
        model = yaml.safe_load(f)
    findings = check_model(model)
    if args.cadences:
        with open(args.cadences, encoding="utf-8") as f:
            findings += check_cadences(model, yaml.safe_load(f))

    for finding in findings:
        print(f"::error file={args.model}::{finding}")
    version = model.get("metadata", {}).get("version", "?")
    print(f"{len(findings)} finding(s) in {args.model} (version {version})")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
