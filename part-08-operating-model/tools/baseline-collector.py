# Part 8 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: tools/baseline-collector.py
# Purpose: Collect baseline and review data from your own systems into CSV files:
#          (1) pull request lead time and agent share per repository and ISO week (GitHub REST API),
#          (2) the enterprise Copilot usage metrics reports (enterprise-1-day and repos-1-day).
# Guidelines: G-L13-1, G-L13-4, G-L13-5
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Endpoints (GitHub Docs "REST API endpoints for Copilot usage metrics", checked 9 Dec 2026, API version 2026-03-10):
#   GET /enterprises/{enterprise}/copilot/metrics/reports/enterprise-1-day?day=YYYY-MM-DD
#   GET /enterprises/{enterprise}/copilot/metrics/reports/repos-1-day?day=YYYY-MM-DD
#   -> {"download_links": [...], "report_day": "YYYY-MM-DD"}; the links are signed NDJSON files.
# Prerequisites: the enterprise policy "Copilot usage metrics" is enabled; GH_TOKEN is a GitHub App token with the
#   enterprise permission "Enterprise Copilot metrics" (read) and repository "Pull requests" (read).
# The NDJSON field names are not fixed here: records are flattened as they come. Verify them against
#   "GitHub Copilot usage metrics" in GitHub Docs before you build dashboards on top.
# Agent pull requests are detected by author login (AGENT_LOGINS); verify the login of your coding agent.
# Pull request lead time (opened -> merged) is a proxy; true change lead time comes from deployment
#   records (queries/system-metrics.kql). Reports stay at repository, team or enterprise level - never per person.
#
# Usage:
#   export GH_TOKEN=<github-app-token> GH_ENTERPRISE=daedalusforge
#   python tools/baseline-collector.py pulls --repos daedalusforge/assetops-scheduling daedalusforge/assetops-copilot --since 2026-05-01
#   python tools/baseline-collector.py copilot --start 2026-05-01 --end 2026-06-30
# Requires: Python 3.10+, standard library only.
import argparse
import csv
import datetime as dt
import json
import os
import re
import statistics
import sys
import urllib.error
import urllib.request

API = os.environ.get("GITHUB_API_URL", "https://api.github.com")  # GHE.com: https://api.<subdomain>.ghe.com
API_VERSION = "2026-03-10"
AGENT_LOGINS = {s.strip() for s in os.environ.get("AGENT_LOGINS", "Copilot,copilot-swe-agent[bot]").split(",")}
OUT_DIR = os.environ.get("OUT_DIR", "out")


def headers() -> dict:
    token = os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("GH_TOKEN is not set")
    return {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": API_VERSION,
    }


def get(url: str) -> tuple[object, str]:
    request = urllib.request.Request(url, headers=headers())
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read()
        return (json.loads(body) if body else {}), response.headers.get("Link", "")


def next_link(link_header: str) -> str | None:
    match = re.search(r'<([^>]+)>;\s*rel="next"', link_header or "")
    return match.group(1) if match else None


def read_ndjson(url: str):
    with urllib.request.urlopen(url, timeout=120) as response:  # signed link: no Authorization header
        for line in response:
            if line.strip():
                yield json.loads(line)


def flatten(record: dict, prefix: str = "") -> dict:
    out = {}
    for key, value in record.items():
        name = f"{prefix}{key}"
        if isinstance(value, dict):
            out.update(flatten(value, f"{name}."))
        elif isinstance(value, list):
            out[name] = json.dumps(value, separators=(",", ":"))
        else:
            out[name] = value
    return out


def parse_time(value: str | None) -> dt.datetime | None:
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None


def iso_week(moment: dt.datetime) -> str:
    year, week, _ = moment.isocalendar()
    return f"{year}-W{week:02d}"


def collect_pulls(repos: list[str], since: dt.date) -> list[dict]:
    rows = []
    since_ts = dt.datetime.combine(since, dt.time.min, tzinfo=dt.timezone.utc)
    for repo in repos:
        url = f"{API}/repos/{repo}/pulls?state=closed&sort=updated&direction=desc&per_page=100"
        while url:
            page, link = get(url)
            for pr in page:
                if parse_time(pr["updated_at"]) < since_ts:
                    url = None
                    break
                created, merged = parse_time(pr["created_at"]), parse_time(pr.get("merged_at"))
                if created < since_ts:
                    continue
                login = (pr.get("user") or {}).get("login", "")
                rows.append({
                    "repo": repo,
                    "number": pr["number"],
                    "author_type": "agent" if login in AGENT_LOGINS else "human",
                    "created_at": pr["created_at"],
                    "merged_at": pr.get("merged_at") or "",
                    "merged": merged is not None,
                    "lead_time_hours": round((merged - created).total_seconds() / 3600, 1) if merged else "",
                    "week": iso_week(created),
                })
            else:
                url = next_link(link)
    return rows


def summarise(rows: list[dict]) -> list[dict]:
    groups: dict[tuple[str, str], list[dict]] = {}
    for row in rows:
        groups.setdefault((row["repo"], row["week"]), []).append(row)
    summary = []
    for (repo, week), items in sorted(groups.items()):
        merged = [r for r in items if r["merged"]]
        agent = [r for r in items if r["author_type"] == "agent"]
        agent_merged = [r for r in agent if r["merged"]]
        summary.append({
            "repo": repo,
            "week": week,
            "prs_closed": len(items),
            "prs_merged": len(merged),
            "median_pr_lead_time_hours": round(statistics.median([r["lead_time_hours"] for r in merged]), 1) if merged else "",
            "agent_prs_closed": len(agent),
            "agent_prs_merged": len(agent_merged),
            "agent_prs_merged_pct": round(100 * len(agent_merged) / len(agent), 1) if agent else "",
            "agent_share_of_merged_pct": round(100 * len(agent_merged) / len(merged), 1) if merged else "",
        })
    return summary


def collect_copilot(enterprise: str, start: dt.date, end: dt.date, report: str) -> list[dict]:
    rows = []
    day = start
    while day <= end:
        url = f"{API}/enterprises/{enterprise}/copilot/metrics/reports/{report}?day={day.isoformat()}"
        try:
            meta, _ = get(url)
        except urllib.error.HTTPError as error:
            print(f"{report} {day}: HTTP {error.code} - skipped", file=sys.stderr)
            meta = {}
        for link in (meta or {}).get("download_links", []):
            rows += [{"report_day": meta.get("report_day", day.isoformat()), **flatten(r)} for r in read_ndjson(link)]
        day += dt.timedelta(days=1)
    return rows


def write_csv(name: str, rows: list[dict]) -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, name)
    fields = sorted({key for row in rows for key in row}) if rows else ["empty"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows):6d} rows -> {path}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Baseline collector for the factory metric catalogue.")
    sub = parser.add_subparsers(dest="command", required=True)
    pulls = sub.add_parser("pulls", help="pull request lead time and agent share per repository and week")
    pulls.add_argument("--repos", nargs="+", required=True, help="owner/repo list")
    pulls.add_argument("--since", type=dt.date.fromisoformat, required=True)
    copilot = sub.add_parser("copilot", help="enterprise Copilot usage metrics reports")
    copilot.add_argument("--enterprise", default=os.environ.get("GH_ENTERPRISE"))
    copilot.add_argument("--start", type=dt.date.fromisoformat, required=True)
    copilot.add_argument("--end", type=dt.date.fromisoformat, default=dt.date.today() - dt.timedelta(days=2))
    copilot.add_argument("--reports", nargs="+", default=["enterprise-1-day", "repos-1-day"],
                         choices=["enterprise-1-day", "repos-1-day"])
    args = parser.parse_args()

    stamp = dt.date.today().isoformat()
    if args.command == "pulls":
        rows = collect_pulls(args.repos, args.since)
        write_csv(f"pulls-{stamp}.csv", rows)
        write_csv(f"pulls-summary-{stamp}.csv", summarise(rows))
    else:
        if not args.enterprise:
            sys.exit("set --enterprise or GH_ENTERPRISE")
        for report in args.reports:
            write_csv(f"copilot-{report}-{args.start}-{args.end}.csv",
                      collect_copilot(args.enterprise, args.start, args.end, report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
