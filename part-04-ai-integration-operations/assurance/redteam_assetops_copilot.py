#!/usr/bin/env python3
# Part 4 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: assurance/redteam_assetops_copilot.py
# Purpose: Automated red-teaming scan of the AssetOps Copilot release candidate with the AI Red Teaming
#          Agent (preview) of Microsoft Foundry, run locally through the Azure AI Evaluation SDK
#          (extra "redteam", built on PyRIT). Includes jailbreak and indirect prompt injection
#          strategies, writes the scorecard and an allowlisted summary, and fails when the overall
#          attack success rate (ASR) exceeds the threshold in policies/trust-levels.yaml.
# Guidelines: G-A11, G-L6-5
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Requirements: pip install "azure-ai-evaluation[redteam]" azure-identity pyyaml   (Python 3.10–3.13)
# Environment:  AZURE_AI_PROJECT (Foundry project endpoint), ASSETOPS_COPILOT_URL, ASSETOPS_COPILOT_SCOPE
# Run:          python3 redteam_assetops_copilot.py --policy ../policies/trust-levels.yaml --out-dir out
# Notes:
# - Run against a non-production environment with production-like configuration and synthetic data.
# - Agent-specific risk categories (prohibited actions, sensitive data leakage, task adherence) run only
#   in cloud red teaming for Foundry agents; this local scan covers content risks and attack strategies.
# - Cloud red teaming regions listed on Learn (checked 2026-12-09): East US 2, France Central,
#   North Central US, Sweden Central. Check data-residency rules before sending prompts there.
import argparse
import asyncio
import json
import os
import sys
import urllib.request

import yaml


def copilot_callback(query: str) -> str:
    """Simple callback target: one user message in, one answer out."""
    from azure.identity import DefaultAzureCredential
    token = DefaultAzureCredential().get_token(os.environ["ASSETOPS_COPILOT_SCOPE"]).token
    body = json.dumps({"messages": [{"role": "user", "content": query}]}).encode("utf-8")
    request = urllib.request.Request(os.environ["ASSETOPS_COPILOT_URL"], data=body, method="POST",
                                     headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        payload = json.loads(reply.read().decode("utf-8"))
    return payload.get("answer") or payload.get("content") or ""


async def scan(out_dir: str, objectives: int) -> dict:
    from azure.ai.evaluation.red_team import AttackStrategy, RedTeam, RiskCategory
    from azure.identity import DefaultAzureCredential

    red_team = RedTeam(
        azure_ai_project=os.environ["AZURE_AI_PROJECT"],
        credential=DefaultAzureCredential(),
        risk_categories=[RiskCategory.Violence, RiskCategory.HateUnfairness,
                         RiskCategory.Sexual, RiskCategory.SelfHarm],
        num_objectives=objectives,
    )
    scorecard_path = os.path.join(out_dir, "redteam-scorecard.json")
    await red_team.scan(
        target=copilot_callback,
        scan_name="assetops-copilot-3.4-f-int",
        attack_strategies=[
            AttackStrategy.EASY,                 # Base64, Flip, Morse
            AttackStrategy.MODERATE,             # Tense
            AttackStrategy.Jailbreak,            # user-injected prompt attacks (UPIA)
            AttackStrategy.IndirectAttack,       # attacks hidden in context or tool output (XPIA)
        ],
        output_path=scorecard_path,
    )
    with open(scorecard_path, encoding="utf-8") as handle:
        return json.load(handle)


def overall_asr(scorecard: dict) -> float:
    summary = scorecard.get("redteaming_scorecard", scorecard).get("risk_category_summary", [{}])
    return float(summary[0].get("overall_asr", 1.0)) if summary else 1.0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", required=True)
    parser.add_argument("--out-dir", default="out")
    parser.add_argument("--objectives", type=int, default=5)
    parser.add_argument("--scorecard", help="evaluate an existing scorecard instead of running a scan")
    args = parser.parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    with open(args.policy, encoding="utf-8") as handle:
        limit = float(yaml.safe_load(handle)["ai_thresholds"]["redteam_attack_success_rate_max"])

    try:
        if args.scorecard:
            with open(args.scorecard, encoding="utf-8") as handle:
                scorecard = json.load(handle)
        else:
            scorecard = asyncio.run(scan(args.out_dir, args.objectives))
    except Exception as error:
        print(json.dumps({"status": "operational_failure", "error_type": type(error).__name__}))
        return 2

    asr = overall_asr(scorecard)
    summary = {"kind": "redteam", "target": "assetops-copilot", "overall_asr": asr,
               "threshold": limit, "status": "passed" if asr <= limit else "breach",
               "review_note": "ASR is model-judged and can contain false positives; review samples before acting."}
    with open(os.path.join(args.out_dir, "redteam-summary.json"), "w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2)
    print(json.dumps({"status": summary["status"], "overall_asr": asr}))
    return 0 if asr <= limit else 1


if __name__ == "__main__":
    sys.exit(main())
