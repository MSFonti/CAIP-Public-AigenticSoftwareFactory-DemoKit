# Part 3 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: tools/passport_check.py
# Purpose: Check that an application passport is complete for a transfer point (T1-T4) and,
#          for artefact transfers, that trust level, countersignature and image digest fit.
#          Used by the sender exit gate (H8a) and again by the receiver entry gate (H8b).
# Guidelines: G-F1, G-F2, G-F3
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
"""Usage:
    python tools/passport_check.py <passport.json|yaml> --transfer T3 \
        [--schema passport/application-passport.schema.json] [--min-trust-level TL2] \
        [--image-digest sha256:<hex>] [--json-report report.json]

Exit code 0 = complete, 1 = incomplete or inconsistent, 2 = usage or file error.
Requires Python 3.9+. PyYAML is needed only for YAML passports; jsonschema is optional
(without it, the script runs the built-in completeness checks only and says so).
"""
import argparse
import json
import sys
from pathlib import Path

TRUST_ORDER = ["TL0", "TL1", "TL2", "TL3"]

# Passport section -> transfer points at which the section is mandatory.
MANDATORY = {
    "identity": {"T1", "T2", "T3", "T4"},
    "regulatory": {"T1", "T2", "T3", "T4"},
    "intent": {"T1", "T2"},
    "composition": {"T2", "T3", "T4"},
    "provenance": {"T2", "T3", "T4"},
    "ip": {"T2", "T3", "T4"},
    "evidence": {"T2", "T3"},
    "vulnerabilityStatus": {"T3", "T4"},
    "assurance": {"T3"},
    "operations": {"T3", "T4"},
}

# Nested fields that must not be empty at a transfer point.
DEEP = {
    "T2": ["provenance.sourceRepositoryId", "composition.sbom"],
    "T3": [
        "provenance.sourceRepositoryId",
        "assurance.trustLevel",
        "assurance.countersignedBy",
        "assurance.riskAssessment",
        "operations.rollback",
        "operations.envelopeProposal",
        "operations.serviceGraphFragment",
        "operations.feedbackContract",
    ],
    "T4": ["operations.serviceGraphFragment", "operations.runbooks", "operations.feedbackContract"],
}


def load(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in (".yaml", ".yml"):
        import yaml  # PyYAML, only needed for YAML passports

        return yaml.safe_load(text)
    return json.loads(text)


def get(doc: dict, dotted: str):
    node = doc
    for part in dotted.split("."):
        if not isinstance(node, dict):
            return None
        node = node.get(part)
    return node


def schema_errors(passport: dict, schema_path: Path) -> tuple[list[str], bool]:
    try:
        import jsonschema
    except ImportError:
        return [], False
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    errors = []
    for err in sorted(validator.iter_errors(passport), key=lambda e: list(e.path)):
        where = "/".join(str(p) for p in err.path) or "(root)"
        errors.append(f"schema: {where}: {err.message}")
    return errors, True


def check(passport: dict, transfer: str, min_trust: str | None, image_digest: str | None) -> list[str]:
    problems = [f"missing section: {k}" for k, points in MANDATORY.items()
                if transfer in points and not passport.get(k)]
    problems += [f"missing field: {f}" for f in DEEP.get(transfer, []) if not get(passport, f)]

    if transfer == "T3":
        level = get(passport, "assurance.trustLevel")
        if min_trust and level in TRUST_ORDER and TRUST_ORDER.index(level) < TRUST_ORDER.index(min_trust):
            problems.append(f"trust level {level} below required {min_trust}")
        exploited = get(passport, "vulnerabilityStatus.openActivelyExploited")
        if isinstance(exploited, int) and exploited > 0:
            problems.append(f"{exploited} open actively exploited vulnerabilities")

    if image_digest:
        purl = get(passport, "metadata.purl") or ""
        if f"@{image_digest}" not in purl:
            problems.append(f"passport purl does not reference image digest {image_digest}")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description="Application passport completeness check")
    parser.add_argument("passport", type=Path)
    parser.add_argument("--transfer", required=True, choices=["T1", "T2", "T3", "T4"])
    parser.add_argument("--schema", type=Path, default=Path("passport/application-passport.schema.json"))
    parser.add_argument("--min-trust-level", choices=TRUST_ORDER, default=None)
    parser.add_argument("--image-digest", default=None, help="sha256:<hex> of the image being transferred")
    parser.add_argument("--json-report", type=Path, default=None)
    args = parser.parse_args()

    try:
        passport = load(args.passport)
    except (OSError, ValueError) as exc:
        print(f"ERROR cannot read passport: {exc}", file=sys.stderr)
        return 2

    problems, schema_used = [], False
    if args.schema.exists():
        errs, schema_used = schema_errors(passport, args.schema)
        problems += errs
    problems += check(passport, args.transfer, args.min_trust_level, args.image_digest)

    product = get(passport, "metadata.product")
    version = get(passport, "metadata.version")
    if not schema_used:
        print("note: jsonschema not installed or schema not found - built-in checks only")
    if problems:
        print(f"{product} {version} at {args.transfer}: INCOMPLETE")
        for p in problems:
            print(f"  - {p}")
    else:
        level = get(passport, "assurance.trustLevel") or "-"
        print(f"{product} {version} at {args.transfer}: complete (trust level {level})")

    if args.json_report:
        args.json_report.write_text(json.dumps({
            "product": product, "version": version, "transfer": args.transfer,
            "schemaValidated": schema_used, "complete": not problems, "problems": problems,
        }, indent=2), encoding="utf-8")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
