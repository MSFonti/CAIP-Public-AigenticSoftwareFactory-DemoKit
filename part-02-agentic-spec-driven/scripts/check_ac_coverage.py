#!/usr/bin/env python3
# Part 2 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/check_ac_coverage.py
# Purpose: Required check - every acceptance criterion (AC-n) of every feature spec has at least one test
#          that names it; no test names an unknown criterion; no open clarification marker remains.
# Guidelines: G-L6-6, G-L4-1, G-L4-5, G-L5-3
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
"""Acceptance-criterion coverage gate (spec-to-test traceability).

Conventions (see templates/spec-template.md and AGENTS.md):
  * A feature lives in specs/<NNN-short-name>/spec.md, for example specs/014-maintenance-threshold-alerts/spec.md.
  * The spec defines acceptance criteria as list items that start with a bold ID:
        - **AC-1**: Given ..., When ..., Then ...
  * A test file names the feature it belongs to once, anywhere in the file:
        # spec: 014-maintenance-threshold-alerts
  * Every test names the criteria it covers in a comment or docstring:
        # covers: AC-1
        # covers: AC-2, AC-3
    If only one spec is checked, the "spec:" line may be omitted.

  * The spec carries a status line: **Status**: Draft | Approved | Implemented
        Draft        - being written; only the structure is checked.
        Approved     - H1 recorded; no open clarification marker; missing tests are reported as "pending".
        Implemented  - the feature is complete; every criterion MUST have a test.
    --strict treats Approved like Implemented (use it in release workflows).

The check fails (exit code 1) when
  * a criterion of an Implemented spec (or, with --strict, an Approved spec) has no test that names it,
  * a test names a criterion that the spec does not define (stale or mistyped reference),
  * a criterion is defined twice in one spec, or a spec defines no criterion at all,
  * an Approved or Implemented spec still contains an open "[NEEDS CLARIFICATION" marker,
  * the status line is missing or unknown,
  * a test file with "covers:" lines names an unknown feature, or cannot be mapped to a feature.

It proves that a test references each criterion - not that the test is good. Human review stays necessary.

Usage:
  python3 scripts/check_ac_coverage.py --specs specs --tests tests
  python3 scripts/check_ac_coverage.py --specs specs --tests tests --strict --json coverage.json
"""
import argparse
import json
import os
import pathlib
import re
import sys

AC_DEFINITION = re.compile(r"^\s*[-*]\s+\*\*(AC-\d+)\*\*", re.MULTILINE)
SPEC_STATUS = re.compile(r"^\*\*Status\*\*:\s*([A-Za-z]+)", re.MULTILINE)
STATUSES = ("draft", "approved", "implemented")
TEST_SPEC_LINE = re.compile(r"\bspec:\s*(\d{3}-[a-z0-9][a-z0-9-]*)")
TEST_COVERS_LINE = re.compile(r"\bcovers:\s*(AC-\d+(?:\s*,\s*AC-\d+)*)")
OPEN_CLARIFICATION = "[NEEDS CLARIFICATION"
TEST_SUFFIXES = {".py", ".ts", ".js", ".cs", ".java", ".go", ".feature"}


def read_text(path):
    return path.read_text(encoding="utf-8", errors="replace")


def load_specs(spec_root, findings):
    """Return {feature: {"path", "status", "criteria"}} for every specs/<feature>/spec.md."""
    specs = {}
    for spec_path in sorted(spec_root.glob("*/spec.md")):
        feature = spec_path.parent.name
        text = read_text(spec_path)
        match = SPEC_STATUS.search(text)
        status = match.group(1).lower() if match else "missing"
        if status not in STATUSES:
            findings.append((spec_path, f"{feature}: status '{status}' - use Draft, Approved or Implemented"))
        criteria = AC_DEFINITION.findall(text)
        seen = set()
        for ac_id in criteria:
            if ac_id in seen:
                findings.append((spec_path, f"{feature}: {ac_id} is defined more than once"))
            seen.add(ac_id)
        if not criteria:
            findings.append((spec_path, f"{feature}: no acceptance criteria found (expected '- **AC-1**: ...')"))
        if status in ("approved", "implemented") and OPEN_CLARIFICATION in text:
            findings.append((spec_path, f"{feature}: open [NEEDS CLARIFICATION] marker in an {status} spec"))
        specs[feature] = {"path": spec_path, "status": status,
                          "criteria": sorted(seen, key=lambda x: int(x.split("-")[1]))}
    return specs


def load_references(test_roots, specs, findings):
    """Return {(feature, AC id): [test files]} from 'spec:' and 'covers:' annotations."""
    references = {}
    single_feature = next(iter(specs)) if len(specs) == 1 else None
    for root in test_roots:
        if not root.exists():
            findings.append((root, f"test folder {root} does not exist"))
            continue
        for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix in TEST_SUFFIXES):
            text = read_text(path)
            covered = set()
            for group in TEST_COVERS_LINE.findall(text):
                covered.update(part.strip() for part in group.split(","))
            if not covered:
                continue
            features = set(TEST_SPEC_LINE.findall(text))
            if not features and single_feature:
                features = {single_feature}
            if not features:
                findings.append((path, "has 'covers:' lines but no 'spec: <NNN-feature>' line"))
                continue
            for feature in sorted(features):
                if feature not in specs:
                    findings.append((path, f"names unknown feature '{feature}' (no specs/{feature}/spec.md)"))
                    continue
                for ac_id in covered:
                    references.setdefault((feature, ac_id), []).append(path)
    return references


def write_step_summary(rows, covered, total, finding_count):
    summary_file = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_file:
        return
    lines = ["### Acceptance-criterion coverage", "",
             f"Covered: **{covered} of {total}** · findings: **{finding_count}**", "",
             "| Feature | Criterion | Tests |", "|---|---|---|"]
    for feature, ac_id, tests in rows:
        lines.append(f"| {feature} | {ac_id} | {', '.join(tests) if tests else 'MISSING'} |")
    with open(summary_file, "a", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Every acceptance criterion needs at least one test that names it.")
    parser.add_argument("--specs", default="specs", help="folder that contains <NNN-feature>/spec.md files")
    parser.add_argument("--tests", nargs="+", default=["tests"], help="one or more test folders")
    parser.add_argument("--strict", action="store_true", help="require full coverage for Approved specs as well")
    parser.add_argument("--json", default="", help="optional path for a machine-readable coverage report")
    args = parser.parse_args(argv)

    findings = []
    specs = load_specs(pathlib.Path(args.specs), findings)
    if not specs:
        print(f"::error::no specs found under {args.specs}/<feature>/spec.md")
        return 1
    references = load_references([pathlib.Path(t) for t in args.tests], specs, findings)

    enforced = ("approved", "implemented") if args.strict else ("implemented",)
    rows = []
    pending = 0
    for feature, spec in specs.items():
        for ac_id in spec["criteria"]:
            tests = sorted({str(p) for p in references.get((feature, ac_id), [])})
            rows.append((feature, ac_id, tests))
            if tests:
                continue
            if spec["status"] in enforced:
                findings.append((spec["path"], f"{feature}: {ac_id} has no test that names it"))
            elif spec["status"] == "approved":
                pending += 1
                print(f"::notice file={spec['path']}::{feature}: {ac_id} pending - no test yet (spec Approved)")
    for (feature, ac_id), paths in sorted(references.items()):
        if ac_id not in specs[feature]["criteria"]:
            for path in sorted(set(paths)):
                findings.append((path, f"{feature}: {ac_id} is named by a test but not defined in the spec"))

    total = len(rows)
    covered = sum(1 for _, _, tests in rows if tests)
    for feature, ac_id, tests in rows:
        print(f"{'OK     ' if tests else 'MISSING'} {feature} {ac_id} {', '.join(tests)}")
    for path, message in findings:
        print(f"::error file={path}::{message}")
    print(f"Acceptance criteria covered by tests: {covered} of {total}; pending: {pending}; findings: {len(findings)}")

    write_step_summary(rows, covered, total, len(findings))
    if args.json:
        report = {"covered": covered, "total": total, "pending": pending,
                  "criteria": [{"feature": f, "id": a, "tests": t} for f, a, t in rows],
                  "findings": [{"file": str(p), "message": m} for p, m in findings]}
        pathlib.Path(args.json).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
