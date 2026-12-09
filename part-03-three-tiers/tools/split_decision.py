# Part 3 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: tools/split_decision.py
# Purpose: Evaluate the five split triggers per boundary and recommend "same factory,
#          logical separation" or the separate instances that are needed. Two modes:
#          file mode (all landscapes of one application) and --ask (one boundary, yes/no).
# Guidelines: G-F15, G-F17
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
"""Usage:
    python tools/split_decision.py split/assetops-landscapes.yaml [--json result.json]
    python tools/split_decision.py --ask

Store the printed result with the decision record of the federation owner.
Requires Python 3.9+ and PyYAML (file mode only).
"""
import argparse
import json
import sys

DEFAULT_TRIGGERS = {
    "TR1": {"attribute": "legalOwner", "name": "Change of owner",
            "question": "Does the legal owner of the landscape change?"},
    "TR2": {"attribute": "trustZone", "name": "Change of trust zone",
            "question": "Does the classification or trust zone change?"},
    "TR3": {"attribute": "regulatoryRole", "name": "Change of regulatory role",
            "question": "Does the regulatory role of the party running this landscape change?"},
    "TR4": {"attribute": "agentsActInProduction", "name": "Different autonomy profile",
            "question": "Do agents act on production without per-action approval on one side only?",
            "consider": True},
    "TR5": {"attribute": "toolset", "name": "Change of toolset",
            "question": "Does the receiver impose its own toolset?"},
}

SAME = "same instance, logical separation"
CONSIDER = "consider: stays a profile until the autonomy board decides"
SPLIT = "separate instance"
SPLIT_BY_DECISION = "separate instance by recorded decision"


def fired(a: dict, b: dict, triggers: dict) -> list[str]:
    return [tr for tr, rule in triggers.items() if a.get(rule["attribute"]) != b.get(rule["attribute"])]


def verdict(trs: list[str], triggers: dict, decided: bool) -> str:
    if any(not triggers[tr].get("consider") for tr in trs):
        return SPLIT
    if trs:
        return SPLIT_BY_DECISION if decided else CONSIDER
    return SAME


def decide(spec: dict) -> dict:
    triggers = spec.get("triggers") or DEFAULT_TRIGGERS
    decided = set(spec.get("decidedSplits") or [])
    names = spec.get("instanceNames") or {}
    core = spec.get("coreInstance", "core")

    rows = []
    first = fired(spec["dev"], spec["int"], triggers)
    rows.append({"boundary": "F-DEV -> F-INT", "triggers": first,
                 "verdict": verdict(first, triggers, "int" in decided)})
    if rows[0]["verdict"].startswith("separate"):
        instances = [{"name": f"{core}-dev", "profiles": ["F-DEV"]},
                     {"name": f"{core}-int", "profiles": ["F-INT"]}]
    else:
        instances = [{"name": core, "profiles": ["F-DEV", "F-INT"]}]

    groups: list[tuple[dict, list[str]]] = []
    for landscape, attrs in spec["ops"].items():
        trs = fired(spec["int"], attrs, triggers)
        result = verdict(trs, triggers, landscape in decided)
        rows.append({"boundary": f"F-INT -> F-OPS {landscape}", "triggers": trs, "verdict": result})
        if not result.startswith("separate"):
            instances[-1]["profiles"].append(f"F-OPS {landscape}")
            continue
        # Landscapes without any trigger between them share one F-OPS instance.
        group = next((g for g in groups if not fired(g[0], attrs, triggers)), None)
        if group:
            group[1].append(landscape)
        else:
            groups.append((attrs, [landscape]))

    for _, members in groups:
        instances.append({"name": names.get(members[0], f"ops-{members[0]}"),
                          "profiles": [f"F-OPS {m}" for m in members]})

    model = ("one factory with logical separation" if len(instances) == 1
             else f"federated model with {len(instances)} instances")
    return {"application": spec.get("application"), "rows": rows, "instances": instances, "result": model}


def print_result(res: dict, triggers: dict) -> None:
    print(f"Application: {res['application']}")
    for row in res["rows"]:
        trs = " ".join(row["triggers"]) or "-"
        print(f"  {row['boundary']:26} {trs:12} {row['verdict']}")
    print("Instances:")
    for inst in res["instances"]:
        print(f"  {inst['name']:14} {', '.join(inst['profiles'])}")
    print(f"Result: {res['result']}")
    used = sorted({tr for row in res["rows"] for tr in row["triggers"]})
    for tr in used:
        print(f"  {tr} = {triggers[tr]['name']}")


def ask() -> int:
    print("Answer y or n for ONE boundary (for example F-INT -> a new operations landscape).")
    hard, judgement = [], []
    for tr, rule in DEFAULT_TRIGGERS.items():
        answer = input(f"{rule['question']} [y/n] ").strip().lower()
        if answer.startswith("y"):
            (judgement if rule.get("consider") else hard).append(tr)
    if hard:
        print(f"Recommendation: {SPLIT} ({', '.join(DEFAULT_TRIGGERS[t]['name'] for t in hard)}).")
        return 0
    if judgement:
        recorded = input("Has the autonomy board recorded a decision to split? [y/n] ").strip().lower()
        print(f"Recommendation: {SPLIT_BY_DECISION if recorded.startswith('y') else CONSIDER}.")
        return 0
    print(f"Recommendation: {SAME}. A new region alone is not a trigger.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Split decision per application")
    parser.add_argument("spec", nargs="?", help="YAML file with triggers and landscapes")
    parser.add_argument("--ask", action="store_true", help="interactive questions for one boundary")
    parser.add_argument("--json", help="write the result as JSON to this file")
    args = parser.parse_args()

    if args.ask:
        return ask()
    if not args.spec:
        parser.error("give a spec file or use --ask")

    import yaml

    with open(args.spec, encoding="utf-8") as fh:
        spec = yaml.safe_load(fh)
    res = decide(spec)
    print_result(res, spec.get("triggers") or DEFAULT_TRIGGERS)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(res, fh, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
