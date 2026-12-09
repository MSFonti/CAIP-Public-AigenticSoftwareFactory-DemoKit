#!/usr/bin/env python3
# Part 4 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: sre/hooks/pretooluse_envelope_check.py
# Purpose: PreToolUse hook for the Azure SRE Agent custom agent "scheduling_mitigator". Checks every
#          tool call against ENV-SRE-assetops-scheduling v1.2.0 before it runs: never-list, irreversible
#          verbs (H5), resource-group scope, autoscale limit and action budget. Prints one JSON
#          decision to stdout. Defence in depth only: the custom role and Azure Policy are the boundary.
# Guidelines: G-A4, G-A3, G-A14
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Hook contract assumed from the Azure SRE Agent hooks tutorial (v2 YAML, type: command): the tool
# call arrives as JSON on stdin with "tool_name" and "tool_input"; the script answers
# {"decision": "allow"} or {"decision": "block", "reason": "..."}. Always give a reason when blocking.
# Local test: python3 pretooluse_envelope_check.py --self-test
import json
import os
import re
import sys
import time

ENVELOPE_ID = "ENV-SRE-assetops-scheduling"
ENVELOPE_VERSION = "1.2.0"
ALLOWED_RESOURCE_GROUPS = {"rg-assetops-scheduling-prod-chn"}
AUTOSCALE_MAX = 10
ACTIONS_PER_HOUR = 6
STATE_FILE = os.path.join(os.environ.get("HOOK_STATE_DIR", ".hook-state"), "actions.json")

NEVER = [
    (r"\bdelete\b|\bpurge\b|\bremove-az", "deleting resources or data is never allowed"),
    (r"roleassignments|roledefinitions", "changing role assignments is never allowed"),
    (r"policyexemptions|policyassignments", "changing policy is never allowed"),
    (r"envelope", "the agent may not change its own envelope"),
    (r"secrets/|listkeys|/keys\b", "reading secret values is never allowed"),
]
IRREVERSIBLE = [
    (r"\brestore\b|pointintimerestore|restorepoint", "database-point-in-time-restore"),
    (r"failover", "region-failover"),
    (r"sendmail|statuspage|notify-customer", "customer-communication"),
]
WRITE_VERBS = re.compile(r"\b(put|patch|post|restart|swap|slotsswap|write|update|set)\b")


def decide(ctx: dict) -> dict:
    tool = str(ctx.get("tool_name", "unknown"))
    payload = (tool + " " + json.dumps(ctx.get("tool_input", {}))).lower()

    for pattern, why in NEVER:
        if re.search(pattern, payload):
            return block(f"{why} ({ENVELOPE_ID} {ENVELOPE_VERSION}, never-list).")

    for pattern, task_class in IRREVERSIBLE:
        if re.search(pattern, payload):
            return block(
                f"'{task_class}' is irreversible: level A1, human decision H5. "
                "Prepare a plan with evidence and a rollback note, page the on-call H5 decider and stop."
            )

    groups = set(re.findall(r"resourcegroups/([a-z0-9._()-]+)", payload))
    if groups and not groups <= ALLOWED_RESOURCE_GROUPS:
        return block(f"Out of envelope scope: {sorted(groups - ALLOWED_RESOURCE_GROUPS)}.")

    for key in ("minimum", "maximum", "default"):
        for value in re.findall(rf'"{key}"\s*:\s*"?(\d+)', payload):
            if int(value) > AUTOSCALE_MAX:
                return block(f"Autoscale {key} {value} exceeds the envelope limit of {AUTOSCALE_MAX}.")

    if WRITE_VERBS.search(payload):
        used = count_recent_actions()
        if used >= ACTIONS_PER_HOUR:
            return block(f"Action budget exhausted ({used}/{ACTIONS_PER_HOUR} per hour). Escalate to on-call.")
        record_action(tool)

    return {"decision": "allow"}


def block(reason: str) -> dict:
    return {"decision": "block", "reason": reason}


def _load_state() -> list:
    try:
        with open(STATE_FILE, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return []


def count_recent_actions() -> int:
    cutoff = time.time() - 3600
    return sum(1 for entry in _load_state() if entry.get("ts", 0) >= cutoff)


def record_action(tool: str) -> None:
    cutoff = time.time() - 3600
    state = [e for e in _load_state() if e.get("ts", 0) >= cutoff]
    state.append({"ts": time.time(), "tool": tool})
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as handle:
        json.dump(state, handle)


def self_test() -> int:
    rg = "/subscriptions/x/resourceGroups/rg-assetops-scheduling-prod-chn"
    cases = [
        ({"tool_name": "az", "tool_input": {"cmd": f"az webapp restart --ids {rg}/providers/Microsoft.Web/sites/app-sched"}}, "allow"),
        ({"tool_name": "arm_put", "tool_input": {"id": f"{rg}/providers/Microsoft.Insights/autoscalesettings/as-sched",
                                                 "profiles": [{"capacity": {"minimum": "8", "maximum": "10", "default": "8"}}]}}, "allow"),
        ({"tool_name": "arm_put", "tool_input": {"id": f"{rg}/providers/Microsoft.Insights/autoscalesettings/as-sched",
                                                 "profiles": [{"capacity": {"minimum": "12", "maximum": "12", "default": "12"}}]}}, "block"),
        ({"tool_name": "az", "tool_input": {"cmd": "az sql db restore --dest-name sched --time 2026-12-01T01:40:00Z"}}, "block"),
        ({"tool_name": "az", "tool_input": {"cmd": "az group delete -n rg-assetops-scheduling-prod-chn"}}, "block"),
        ({"tool_name": "az", "tool_input": {"cmd": "az webapp restart --ids /subscriptions/x/resourceGroups/rg-other/providers/Microsoft.Web/sites/a"}}, "block"),
    ]
    os.environ.setdefault("HOOK_STATE_DIR", ".hook-state-selftest")
    failures = 0
    for ctx, expected in cases:
        got = decide(ctx)["decision"]
        status = "ok  " if got == expected else "FAIL"
        failures += got != expected
        print(f"{status} expected={expected:5} got={got:5} {ctx['tool_name']}")
    return 1 if failures else 0


def main() -> int:
    if "--self-test" in sys.argv:
        return self_test()
    try:
        ctx = json.load(sys.stdin)
    except ValueError:
        print(json.dumps(block("Hook received malformed input; blocking by default.")))
        return 0
    print(json.dumps(decide(ctx)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
