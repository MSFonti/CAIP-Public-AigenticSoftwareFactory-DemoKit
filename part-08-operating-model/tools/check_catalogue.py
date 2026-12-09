# Part 8 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: tools/check_catalogue.py
# Purpose: Guardrail check for metrics/metrics-catalogue.yaml - required fields, all six families,
#          a valid counter-metric per metric, team or system level only, improvement use only.
# Guidelines: G-L13-1, G-L13-4, G-L13-5
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage:  python tools/check_catalogue.py metrics/metrics-catalogue.yaml [--cadences factory/cadences.yaml]
# Requires: Python 3.10+, pyyaml (pip install pyyaml==6.0.2)
import argparse
import sys

import yaml

REQUIRED = ["id", "family", "name", "definition", "formula", "source", "owner", "review", "counterMetric"]
ALLOWED_LEVELS = {"team", "system"}
FAMILIES = {"flow", "quality-security", "autonomy", "ip", "cost", "people"}


def check(catalogue: dict, cadence_ids: set[str] | None) -> list[str]:
    defaults = catalogue.get("defaults", {})
    metrics = catalogue.get("metrics", [])
    ids = [m.get("id") for m in metrics]
    findings = [f"duplicate metric id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    if not defaults.get("baselineVersion"):
        findings.append("defaults: baselineVersion missing (G-L13-4)")

    for m in metrics:
        mid = m.get("id", "<no id>")
        findings += [f"{mid}: missing {key}" for key in REQUIRED if not m.get(key)]
        if m.get("family") not in FAMILIES:
            findings.append(f"{mid}: unknown family {m.get('family')}")
        counter = m.get("counterMetric")
        if counter and counter not in ids:
            findings.append(f"{mid}: unknown counter-metric {counter}")
        if counter == mid:
            findings.append(f"{mid}: a metric cannot be its own counter-metric")
        levels = set(m.get("level", defaults.get("level", [])))
        if not levels or not levels <= ALLOWED_LEVELS:
            findings.append(f"{mid}: level must be team and/or system, found {sorted(levels)}")
        if m.get("use", defaults.get("use")) != "improvement":
            findings.append(f"{mid}: metrics serve improvement, never targets or ratings")
        if cadence_ids is not None and m.get("review") not in cadence_ids:
            findings.append(f"{mid}: review cadence {m.get('review')} not defined in cadences file")

    missing_families = FAMILIES - {m.get("family") for m in metrics}
    findings += [f"family {f}: no metric defined" for f in sorted(missing_families)]
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Metric catalogue guardrails (G-L13-5).")
    parser.add_argument("catalogue", nargs="?", default="metrics/metrics-catalogue.yaml")
    parser.add_argument("--cadences", help="optional path to factory/cadences.yaml")
    args = parser.parse_args()
    with open(args.catalogue, encoding="utf-8") as f:
        catalogue = yaml.safe_load(f)
    cadence_ids = None
    if args.cadences:
        with open(args.cadences, encoding="utf-8") as f:
            cadence_ids = {c.get("id") for c in yaml.safe_load(f).get("cadences", [])}
    findings = check(catalogue, cadence_ids)
    for finding in findings:
        print(f"::error file={args.catalogue}::{finding}")
    count = len(catalogue.get("metrics", []))
    print(f"catalogue {'OK' if not findings else 'FAILED'}: {count} metrics, {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
