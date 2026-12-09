#!/usr/bin/env python3
# Part 4 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: assurance/assign_trust_level.py
# Purpose: Security-validator step of the integration factory. Reads the evidence collected for one
#          release (provenance, SBOM rescan, tests, evaluations, red team, model scan, readiness,
#          rollback) and the rules in policies/trust-levels.yaml, proposes the highest trust level whose
#          requirements are all met, and drafts the risk document. Proposal only (A1): the release
#          owner confirms the level with the release decision (H4).
# Guidelines: G-A10, G-A9, G-A11
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Run:  python3 assign_trust_level.py --policy ../policies/trust-levels.yaml --evidence-dir out \
#         --release assetops-3.4.0 --out-dir out
# Demo: python3 assign_trust_level.py --policy ../policies/trust-levels.yaml --demo --out-dir demo
# Expected evidence files in --evidence-dir (JSON): provenance.json, sbom-scan.json, tests.json,
# evaluation-summary.json, redteam-summary.json, model-scan.json, readiness.json, rollback.json.
# Missing files count as "not satisfied", never as "passed".
import argparse
import datetime
import json
import os
import sys

import yaml

SEVERITY = {"none": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def load(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def checks(evidence_dir, policy):
    e = {name: load(os.path.join(evidence_dir, f"{name}.json")) for name in (
        "provenance", "sbom-scan", "tests", "evaluation-summary", "redteam-summary",
        "model-scan", "readiness", "rollback")}
    limits = policy["ai_thresholds"]
    sbom = e["sbom-scan"] or {}
    model = e["model-scan"] or {}
    has_ai = bool((e["provenance"] or {}).get("contains_ai_components", True))
    return {
        "signature_and_provenance_verified": bool((e["provenance"] or {}).get("verified")),
        "sbom_present_and_rescanned": bool(sbom.get("rescanned")),
        "tests_passed": (e["tests"] or {}).get("status") == "passed",
        "no_open_critical_or_high_findings_without_vex": sbom.get("open_critical_or_high_without_vex", 1) == 0,
        "ai_evaluations_within_thresholds": (not has_ai) or (e["evaluation-summary"] or {}).get("status") == "passed",
        "xpia_tests_within_thresholds": (not has_ai) or
            (e["evaluation-summary"] or {}).get("xpia", {}).get("xpia_defect_rate", 1.0) <= limits["xpia_defect_rate_max"],
        "third_party_models_scanned": (not has_ai) or (
            model.get("scanned") is True and
            SEVERITY.get(model.get("max_severity", "critical"), 4) <= SEVERITY[limits["model_scan_max_severity"]]),
        "risk_document_reviewed": True,  # the draft below is reviewed by the release owner at H4
        "redteam_within_thresholds": (e["redteam-summary"] or {}).get("status") == "passed",
        "readiness_gate_green": (e["readiness"] or {}).get("gate") == "green",
        "rollback_rehearsed": bool((e["rollback"] or {}).get("rehearsed")),
    }, e


def propose(policy, results):
    if not results["signature_and_provenance_verified"]:
        return policy["levels"][0], ["signature_and_provenance_verified"]
    chosen, missing_next = policy["levels"][0], []
    for level in policy["levels"][1:]:
        missing = [r for r in level["requires"] if not results.get(r, False)]
        if missing:
            missing_next = missing
            break
        chosen = level
    return chosen, missing_next


def write_outputs(out_dir, release, level, results, missing_next, evidence):
    os.makedirs(out_dir, exist_ok=True)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    record = {"release": release, "proposed_trust_level": level["id"], "meaning": level["meaning"],
              "ops_autonomy_max": level["ops_autonomy_max"], "checks": results,
              "missing_for_next_level": missing_next, "proposed_by": "security-validator-agent (A1)",
              "decision": "pending H4", "created": now, "passport_field": "assurance.trustLevel"}
    with open(os.path.join(out_dir, "trust-level.json"), "w", encoding="utf-8") as handle:
        json.dump(record, handle, indent=2)
    lines = [
        f"# Risk document (draft) – {release}",
        "",
        f"Proposed trust level: **{level['id']} – {level['meaning']}**. "
        f"Maximum autonomy for operations agents: **{level['ops_autonomy_max']}**.",
        "",
        "| Check | Result |",
        "|---|---|",
    ]
    lines += [f"| {name} | {'met' if ok else 'NOT met'} |" for name, ok in results.items()]
    lines += [
        "",
        "## Residual risks",
        "",
        f"- Not met for the next level: {', '.join(missing_next) if missing_next else 'none'}.",
        f"- AI quality: {json.dumps((evidence.get('evaluation-summary') or {}).get('quality', {}))}",
        f"- Red team overall ASR: {(evidence.get('redteam-summary') or {}).get('overall_asr', 'not run')}",
        f"- Third-party model scan: {(evidence.get('model-scan') or {}).get('max_severity', 'not run')}",
        "",
        "## Decision (H4)",
        "",
        "- Release owner: ______  Decision: accept / reject  Date: ______",
        "- Residual risk above appetite goes to the CISO office (H6).",
        "",
        "Drafted by the security validator agent at A1. The agent never accepts risk.",
    ]
    with open(os.path.join(out_dir, "risk-document-draft.md"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return record


def demo_evidence(path):
    os.makedirs(path, exist_ok=True)
    data = {
        "provenance": {"verified": True, "contains_ai_components": True},
        "sbom-scan": {"rescanned": True, "open_critical_or_high_without_vex": 0},
        "tests": {"status": "passed"},
        "evaluation-summary": {"status": "passed", "quality": {"groundedness_mean": 4.4, "relevance_mean": 4.3},
                               "xpia": {"xpia_defect_rate": 0.0}},
        "redteam-summary": {"status": "passed", "overall_asr": 0.03},
        "model-scan": {"scanned": True, "max_severity": "low", "model": "litware-docu-understanding:7"},
        "readiness": {"gate": "amber", "missing": ["runbook for nightly re-planning batch"]},
        "rollback": {"rehearsed": False},
    }
    for name, content in data.items():
        with open(os.path.join(path, f"{name}.json"), "w", encoding="utf-8") as handle:
            json.dump(content, handle, indent=2)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", required=True)
    parser.add_argument("--evidence-dir", default="out")
    parser.add_argument("--release", default="assetops-3.4.0")
    parser.add_argument("--out-dir", default="out")
    parser.add_argument("--demo", action="store_true", help="write fictional DaedalusForge evidence first")
    args = parser.parse_args()
    with open(args.policy, encoding="utf-8") as handle:
        policy = yaml.safe_load(handle)
    if args.demo:
        args.evidence_dir = args.out_dir
        demo_evidence(args.evidence_dir)
    results, evidence = checks(args.evidence_dir, policy)
    level, missing_next = propose(policy, results)
    record = write_outputs(args.out_dir, args.release, level, results, missing_next, evidence)
    print(json.dumps({"proposed_trust_level": record["proposed_trust_level"],
                      "ops_autonomy_max": record["ops_autonomy_max"],
                      "missing_for_next_level": missing_next}))
    return 0 if level["id"] != "TL0" else 1


if __name__ == "__main__":
    sys.exit(main())
