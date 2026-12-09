#!/usr/bin/env python3
# Part 1 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/shipping_gate.py
# Purpose: Exit gate for PaaS and product bundles. Fails a bundle that contains sources, symbols,
#          tests or internal documents above its IP level, or files outside the level's allowlist.
# Guidelines: G-IP6, G-IP9
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage: python3 scripts/shipping_gate.py <bundle.tar.gz|bundle.zip|directory> <IP-level> [policy.yaml]
# Exit codes: 0 pass · 1 blocked (findings) · 2 no rule for this level (IP release decision needed)
"""Shipping-content gate: does a bundle ship more than its IP level allows?"""
import fnmatch
import json
import pathlib
import sys
import tarfile
import zipfile

import yaml


def list_files(bundle):
    p = pathlib.Path(bundle)
    if p.is_dir():
        return [f.relative_to(p).as_posix() for f in p.rglob("*") if f.is_file()]
    if tarfile.is_tarfile(p):
        with tarfile.open(p) as t:
            return [m.name[2:] if m.name.startswith("./") else m.name for m in t.getmembers() if m.isfile()]
    if zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as z:
            return [n for n in z.namelist() if not n.endswith("/")]
    raise SystemExit(f"unsupported bundle format: {bundle}")


def matches(path, pattern):
    return fnmatch.fnmatch(path, pattern) or fnmatch.fnmatch(path, "*/" + pattern)


def main(bundle, level, policy_file="release/ip-shipping.yaml"):
    with open(policy_file, encoding="utf-8") as f:
        policy = yaml.safe_load(f)
    rule = policy["levels"].get(level)
    if rule is None:
        print(json.dumps({"bundle": bundle, "ipLevel": level, "result": "no-rule",
                          "note": "no shipping rule for this level; the IP owner decides (H9)"}))
        return 2
    findings = []
    files = sorted(list_files(bundle))
    for f in files:
        for category in rule["deny"]:
            hit = next((pat for pat in policy["deny"][category] if matches(f, pat)), None)
            if hit:
                findings.append({"file": f, "reason": category, "pattern": hit})
        if not any(matches(f, pat) for pat in rule["allow"]):
            findings.append({"file": f, "reason": "not in allowlist"})
    result = "blocked" if findings else "pass"
    print(json.dumps({"bundle": bundle, "ipLevel": level, "files": len(files), "result": result,
                      "findings": findings}, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__ + "\nusage: shipping_gate.py <bundle> <IP-level> [policy.yaml]")
    sys.exit(main(*sys.argv[1:4]))
