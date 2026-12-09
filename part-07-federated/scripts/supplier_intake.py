#!/usr/bin/env python3
# Part 7 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/supplier_intake.py
# Purpose: Entry-gate intake for a supplier component such as Litware's document-understanding model (T3).
#          Checks file digests against the supplier manifest, the CycloneDX SBOM (format, version, components,
#          licences), the model card (required fields) and the licence against an allowlist, then writes an
#          intake record for the human acceptance decision (H8b). It never accepts on its own.
# Guidelines: G-F3, G-F2, G-F8, G-F7
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Expected delivery folder:
#   manifest.yaml     supplier, component, version, files: [{path, sha256}], contract
#   sbom.cdx.json     CycloneDX SBOM (1.5 or later), may contain a machine-learning-model component
#   model-card.yaml   structured model card (fields listed in MODEL_CARD_FIELDS)
#   LICENSE           licence text; its SPDX identifier is given in the manifest
#   model files       as listed in the manifest
# Usage:
#   python3 scripts/supplier_intake.py --delivery inbound/litware/docmodel-4.2.0 --out reports/intake-litware-4.2.0.yaml
# Exit codes: 0 = all checks passed (ready for H8b), 1 = at least one check failed, 2 = input error.
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

import yaml

MODEL_CARD_FIELDS = [
    "model_name", "version", "supplier", "intended_use", "out_of_scope_use", "training_data_summary",
    "evaluation", "known_limitations", "licence", "security_contact", "update_policy",
]
DEFAULT_ALLOWED_LICENCES = ["Apache-2.0", "MIT", "BSD-3-Clause", "LicenseRef-Litware-Commercial-2026"]
SUPPORTED_SBOM_VERSIONS = {"1.5", "1.6", "1.7"}


def sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_digests(delivery, manifest):
    results = []
    for item in manifest.get("files", []):
        path = os.path.join(delivery, item["path"])
        if not os.path.isfile(path):
            results.append((f"file {item['path']}", False, "missing"))
            continue
        actual = sha256(path)
        expected = item["sha256"].removeprefix("sha256:")
        results.append((f"digest {item['path']}", actual == expected, actual))
    if not manifest.get("files"):
        results.append(("manifest files", False, "manifest lists no files"))
    return results


def check_sbom(path, component_name):
    results = []
    with open(path, encoding="utf-8") as handle:
        sbom = json.load(handle)
    results.append(("sbom format", sbom.get("bomFormat") == "CycloneDX", sbom.get("bomFormat")))
    results.append(("sbom spec version", sbom.get("specVersion") in SUPPORTED_SBOM_VERSIONS, sbom.get("specVersion")))
    main = sbom.get("metadata", {}).get("component", {})
    results.append(("sbom main component", main.get("name") == component_name, main.get("name")))
    components = sbom.get("components", [])
    results.append(("sbom has components", len(components) > 0, f"{len(components)} components"))
    no_licence = [c.get("name", "?") for c in components if not c.get("licenses")]
    results.append(("sbom licences per component", not no_licence, ", ".join(no_licence[:5]) or "all present"))
    no_id = [c.get("name", "?") for c in components if not (c.get("purl") or c.get("hashes"))]
    results.append(("sbom purl or hash per component", not no_id, ", ".join(no_id[:5]) or "all present"))
    models = [c for c in components + [main] if c.get("type") == "machine-learning-model"]
    results.append(("sbom declares the model", bool(models), f"{len(models)} model component(s)"))
    return results


def check_model_card(path, manifest):
    with open(path, encoding="utf-8") as handle:
        card = yaml.safe_load(handle) or {}
    results = []
    missing = [f for f in MODEL_CARD_FIELDS if not card.get(f)]
    results.append(("model card required fields", not missing, ", ".join(missing) or "complete"))
    results.append(("model card version matches", str(card.get("version")) == str(manifest.get("version")),
                    f"card {card.get('version')} / manifest {manifest.get('version')}"))
    metrics = (card.get("evaluation") or {}).get("metrics") or []
    results.append(("model card evaluation metrics", bool(metrics), f"{len(metrics)} metric(s)"))
    return results


def main():
    parser = argparse.ArgumentParser(description="Supplier SBOM and model-card intake")
    parser.add_argument("--delivery", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--allowed-licence", action="append", default=[],
                        help="SPDX identifier; repeat to extend the default allowlist")
    args = parser.parse_args()

    try:
        with open(os.path.join(args.delivery, "manifest.yaml"), encoding="utf-8") as handle:
            manifest = yaml.safe_load(handle)
        results = check_digests(args.delivery, manifest)
        results += check_sbom(os.path.join(args.delivery, "sbom.cdx.json"), manifest["component"])
        results += check_model_card(os.path.join(args.delivery, "model-card.yaml"), manifest)
    except (OSError, KeyError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    allowed = set(DEFAULT_ALLOWED_LICENCES + args.allowed_licence)
    licence = manifest.get("licence", "")
    results.append(("licence on allowlist", licence in allowed, licence))
    results.append(("licence text present", os.path.isfile(os.path.join(args.delivery, "LICENSE")), "LICENSE"))

    passed = all(ok for _, ok, _ in results)
    record = {
        "kind": "SupplierIntakeRecord",
        "contract": manifest.get("contract"),
        "supplier": manifest.get("supplier"),
        "component": manifest.get("component"),
        "version": manifest.get("version"),
        "checkedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "checks": [{"check": name, "passed": ok, "detail": str(detail)} for name, ok, detail in results],
        "result": "ready-for-acceptance" if passed else "rejected-by-gate",
        "decision": {"point": "H8b", "owner": "Luca Rossi", "status": "pending" if passed else "not-applicable"},
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as handle:
        yaml.safe_dump(record, handle, sort_keys=False)

    for name, ok, detail in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    print(f"\nResult: {record['result']} -> {args.out}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
