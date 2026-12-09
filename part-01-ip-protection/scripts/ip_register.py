#!/usr/bin/env python3
# Part 1 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/ip_register.py
# Purpose: Build the IP register from GitHub repository custom properties (REST API) and write
#          a Markdown register for owners, a CSV for the Sentinel watchlist and a JSON summary with
#          coverage, gaps and a SHA-256 digest of the register.
# Guidelines: G-IP1, G-IP7, G-IP9
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage:
#   GH_TOKEN=<token> python3 scripts/ip_register.py --org daedalusforge --out register/
#   python3 scripts/ip_register.py --input raw.json --out register/      # offline, e.g. for tests
#   add --fail-on-gaps to exit with code 3 while unclassified repositories exist
#
# Token: GitHub App installation token with "Custom properties: read" (organisation) and
#        "Metadata: read" (repository). No personal access token needed.
"""Build an IP register from repository custom properties."""
import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
API_VERSION = os.environ.get("GITHUB_API_VERSION", "2026-03-10")
PROPS = ["ip_level", "ip_class", "crown_jewel", "owner_team", "shipping_form"]
UNSET = {"unclassified", "unassigned", "", None}
LEVEL_ORDER = ["IP-5", "IP-4", "IP-3", "IP-2", "IP-1", "IP-0", "unclassified"]


def fetch_all(org, token):
    """Return all repositories with their property values (handles pagination)."""
    rows, page = [], 1
    while True:
        query = urllib.parse.urlencode({"per_page": 100, "page": page})
        req = urllib.request.Request(
            f"{API}/orgs/{org}/properties/values?{query}",
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": API_VERSION,
                "User-Agent": "daedalusforge-ip-register",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                batch = json.load(resp)
        except urllib.error.HTTPError as err:
            raise SystemExit(f"GitHub API error {err.code} on page {page}: {err.read()[:300]!r}")
        if not batch:
            return rows
        rows.extend(batch)
        if len(batch) < 100:
            return rows
        page += 1


def as_list(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def normalise(repo):
    props = {p["property_name"]: p.get("value") for p in repo.get("properties", [])}
    entry = {
        "repository": repo.get("repository_full_name") or repo.get("repository_name"),
        "ip_level": props.get("ip_level") or "unclassified",
        "ip_class": as_list(props.get("ip_class")) or ["unclassified"],
        "crown_jewel": props.get("crown_jewel") or "unclassified",
        "owner_team": props.get("owner_team") or "unassigned",
        "shipping_form": as_list(props.get("shipping_form")) or ["unclassified"],
    }
    gaps = []
    if entry["ip_level"] in UNSET:
        gaps.append("ip_level")
    if "unclassified" in entry["ip_class"]:
        gaps.append("ip_class")
    if entry["crown_jewel"] in UNSET:
        gaps.append("crown_jewel")
    if entry["owner_team"] in UNSET:
        gaps.append("owner_team")
    if "unclassified" in entry["shipping_form"]:
        gaps.append("shipping_form")
    # Fail closed (G-IP9): anything not yet classified is handled like a crown jewel.
    entry["treated_as_crown_jewel"] = entry["crown_jewel"] in ("yes", "unclassified")
    entry["gaps"] = gaps
    return entry


def build(rows):
    assets = sorted((normalise(r) for r in rows), key=lambda a: (
        LEVEL_ORDER.index(a["ip_level"]) if a["ip_level"] in LEVEL_ORDER else 99, a["repository"]))
    with_gaps = [a for a in assets if a["gaps"]]
    total = len(assets)
    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "coverage": {
            "repositories": total,
            "complete": total - len(with_gaps),
            "with_gaps": len(with_gaps),
            "coverage_percent": round(100.0 * (total - len(with_gaps)) / total, 1) if total else 100.0,
            "crown_jewels": sum(1 for a in assets if a["crown_jewel"] == "yes"),
            "treated_as_crown_jewel": sum(1 for a in assets if a["treated_as_crown_jewel"]),
        },
        "assets": assets,
    }


def to_markdown(reg, org):
    c = reg["coverage"]
    lines = [
        f"# IP register – {org}",
        "",
        f"Generated {reg['generated_at']} from repository custom properties. Source of truth: GitHub.",
        "",
        f"- Repositories: {c['repositories']}",
        f"- Complete: {c['complete']} ({c['coverage_percent']} %)",
        f"- With gaps: {c['with_gaps']} (handled as crown jewels until classified)",
        f"- Crown jewels: {c['crown_jewels']}",
        "",
        "| Repository | IP level | Crown jewel | Owner team | Asset classes | Shipping form | Gaps |",
        "|---|---|---|---|---|---|---|",
    ]
    for a in reg["assets"]:
        lines.append("| {r} | {l} | {c} | {o} | {k} | {s} | {g} |".format(
            r=a["repository"], l=a["ip_level"], c=a["crown_jewel"], o=a["owner_team"],
            k=", ".join(a["ip_class"]), s=", ".join(a["shipping_form"]),
            g=", ".join(a["gaps"]) or "–"))
    lines.append("")
    return "\n".join(lines)


def write_csv(reg, path):
    # Sentinel watchlist: SearchKey = repository (owner/name)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["repository", "ip_level", "crown_jewel", "treated_as_crown_jewel", "owner_team"])
        for a in reg["assets"]:
            w.writerow([a["repository"], a["ip_level"], a["crown_jewel"],
                        str(a["treated_as_crown_jewel"]).lower(), a["owner_team"]])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--org", default=os.environ.get("GITHUB_ORG", "daedalusforge"))
    ap.add_argument("--input", help="JSON file with the raw API response (offline mode)")
    ap.add_argument("--out", default="register")
    ap.add_argument("--fail-on-gaps", action="store_true")
    args = ap.parse_args(argv)

    if args.input:
        with open(args.input, encoding="utf-8") as f:
            rows = json.load(f)
    else:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("set GH_TOKEN (GitHub App installation token) or use --input")
        rows = fetch_all(args.org, token)

    reg = build(rows)
    os.makedirs(args.out, exist_ok=True)
    md = to_markdown(reg, args.org)
    with open(os.path.join(args.out, "ip-register.md"), "w", encoding="utf-8") as f:
        f.write(md)
    body = json.dumps(reg, indent=2, sort_keys=True)
    with open(os.path.join(args.out, "ip-register.json"), "w", encoding="utf-8") as f:
        f.write(body)
    write_csv(reg, os.path.join(args.out, "ip-register.csv"))

    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    summary = {"org": args.org, "sha256": digest, **reg["coverage"]}
    with open(os.path.join(args.out, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary))
    if args.fail_on_gaps and reg["coverage"]["with_gaps"]:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
