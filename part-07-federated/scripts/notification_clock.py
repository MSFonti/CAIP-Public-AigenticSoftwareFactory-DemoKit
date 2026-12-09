#!/usr/bin/env python3
# Part 7 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/notification_clock.py
# Purpose: Notification-clock tracker for federated chains. Checks the design of every chain in the
#          federation register (hop budgets vs. maximum awareness delay) and, for a live or exercised event,
#          computes per-hop deadlines, the manufacturer's CRA deadlines and the operator's own deadlines.
# Guidelines: G-F22, G-F9, G-F20
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage:
#   python3 scripts/notification_clock.py --register federation/federation-register.yaml --check-design
#   python3 scripts/notification_clock.py --register federation/federation-register.yaml --chain CH-ATL-LIT \
#       --detected 2026-12-03T02:10:00Z --done atlantis-to-daedalusforge=2026-12-03T04:55:00Z --now 2026-12-03T09:00:00Z
# Exit codes: 0 = all within budget, 1 = at least one hop late or overdue, 2 = input or design error.
# Only stdlib and PyYAML are needed (pip install pyyaml).
import argparse
import re
import sys
from datetime import datetime, timedelta, timezone

import yaml

DURATION = re.compile(r"^P(?:(?P<d>\d+)D)?(?:T(?:(?P<h>\d+)H)?(?:(?P<m>\d+)M)?)?$")


def parse_duration(value):
    match = DURATION.match(str(value))
    if not match or value in ("P", "PT"):
        raise ValueError(f"unsupported ISO 8601 duration: {value}")
    parts = {k: int(v) if v else 0 for k, v in match.groupdict().items()}
    return timedelta(days=parts["d"], hours=parts["h"], minutes=parts["m"])


def parse_time(value):
    text = value.strip().replace("Z", "+00:00")
    stamp = datetime.fromisoformat(text)
    if stamp.tzinfo is None:
        raise ValueError(f"timestamp needs a time zone (use Z for UTC): {value}")
    return stamp.astimezone(timezone.utc)


def fmt(stamp):
    return stamp.strftime("%Y-%m-%d %H:%M UTC") if stamp else "-"


def load_register(path):
    with open(path, encoding="utf-8") as handle:
        register = yaml.safe_load(handle)
    if register.get("kind") != "FederationRegister":
        raise ValueError(f"{path} is not a FederationRegister")
    return register


def check_design(register):
    policy = register.get("policy", {})
    max_delay = parse_duration(policy.get("maxAwarenessDelay", "PT8H"))
    ok = True
    print(f"Design check - maximum awareness delay {max_delay}")
    for chain in register.get("chains", []):
        total = sum((parse_duration(h["within"]) for h in chain["hops"]), timedelta())
        status = "OK" if total <= max_delay else "TOO SLOW"
        ok &= status == "OK"
        print(f"  {chain['id']:<12} hops={len(chain['hops'])} end-to-end={total} -> {status}")
        for hop in chain["hops"]:
            if not hop.get("contract"):
                print(f"    hop {hop['name']}: no contract reference")
                ok = False
    return ok


def track(register, chain_id, detected, done, now):
    chain = next((c for c in register.get("chains", []) if c["id"] == chain_id), None)
    if chain is None:
        raise ValueError(f"chain {chain_id} not found in register")
    policy = register.get("policy", {})
    early = parse_duration(policy.get("manufacturerEarlyWarning", "PT24H"))
    notif = parse_duration(policy.get("manufacturerNotification", "PT72H"))
    conservative = bool(policy.get("planConservatively", True))

    print(f"Chain {chain['id']}: {chain['description']}")
    print(f"Detected by {chain['detectedBy']} at {fmt(detected)}; now {fmt(now)}\n")
    print(f"{'hop':<22}{'budget':<10}{'deadline':<22}{'done':<22}status")

    late = False
    start = detected
    awareness = {}
    for hop in chain["hops"]:
        budget = parse_duration(hop["within"])
        deadline = start + budget
        finished = done.get(hop["name"])
        if finished:
            status = "OK" if finished <= deadline else "LATE"
        else:
            status = "OPEN" if now <= deadline else "OVERDUE"
        late |= status in ("LATE", "OVERDUE")
        print(f"{hop['name']:<22}{hop['within']:<10}{fmt(deadline):<22}{fmt(finished):<22}{status}")
        awareness[hop["to"]] = (finished or deadline, bool(finished))
        start = finished or deadline

    print("\nManufacturer duties (CRA Art. 14) - submitted by a human PSIRT lead:")
    for name in chain.get("manufacturers", []):
        entry = next((v for k, v in awareness.items() if k.startswith(name.split()[0])), None)
        if entry is None:
            continue
        psirt, actual = entry
        legal_ew, legal_nt = psirt + early, psirt + notif
        label = "aware" if actual else "aware at the latest (hop open)"
        line = f"  {name}: {label} {fmt(psirt)} -> early warning {fmt(legal_ew)}, notification {fmt(legal_nt)}"
        if conservative:
            line += f" | planning value from first detection: {fmt(detected + early)}"
        print(line)

    if chain.get("operatorDeadlines"):
        print("\nOperator duties (own channels):")
        for item in chain["operatorDeadlines"]:
            print(f"  {item['party']} ({item['regime']}): {fmt(detected + parse_duration(item['within']))}")
    return not late


def main():
    parser = argparse.ArgumentParser(description="Notification-clock tracker for federated chains")
    parser.add_argument("--register", required=True)
    parser.add_argument("--check-design", action="store_true")
    parser.add_argument("--chain")
    parser.add_argument("--detected", help="ISO 8601 timestamp with zone, e.g. 2026-12-03T02:10:00Z")
    parser.add_argument("--done", action="append", default=[], help="hop=timestamp, repeatable")
    parser.add_argument("--now", help="ISO 8601 timestamp; default: current UTC time")
    args = parser.parse_args()

    try:
        register = load_register(args.register)
        if args.check_design:
            return 0 if check_design(register) else 2
        if not (args.chain and args.detected):
            parser.error("--chain and --detected are required unless --check-design is used")
        done = {}
        for item in args.done:
            name, _, stamp = item.partition("=")
            done[name] = parse_time(stamp)
        now = parse_time(args.now) if args.now else datetime.now(timezone.utc)
        return 0 if track(register, args.chain, parse_time(args.detected), done, now) else 1
    except (ValueError, KeyError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
