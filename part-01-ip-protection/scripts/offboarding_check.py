#!/usr/bin/env python3
# Part 1 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/offboarding_check.py
# Purpose: Same-day offboarding check for leavers and suppliers. Lists what a person or a supplier
#          left behind in a GitHub organisation: organisation membership, outside and direct
#          collaborators, deploy keys on crown-jewel repositories, GitHub App installations and
#          fine-grained personal access tokens and token requests. Optionally revokes what it may.
# Guidelines: G-IP2, G-IP7, G-IP8
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage (dry run is the default):
#   GH_TOKEN=<app-installation-token> python3 scripts/offboarding_check.py --org daedalusforge \
#       --leaver <login> --supplier fabrikam --out offboarding/<case-id>
#   add --apply --confirm daedalusforge to revoke fine-grained tokens, delete deploy keys and remove
#   outside collaborators that the check marked "revoke". App installations are never removed
#   automatically; owner 2 decides in the GitHub UI.
#
# Token: GitHub App installation token. Organisation permissions: Members (read), Administration
# (read), Custom properties (read), Personal access tokens (read; write for --apply), Personal
# access token requests (read). Repository permissions: Administration (read; write for --apply),
# Metadata (read). The fine-grained token endpoints accept GitHub App tokens only.
"""Same-day offboarding check for leavers and suppliers."""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
API_VERSION = os.environ.get("GITHUB_API_VERSION", "2026-03-10")


class GitHub:
    def __init__(self, token):
        self.token = token

    def _req(self, method, path, body=None, params=None):
        url = path if path.startswith("http") else f"{API}{path}"
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params, doseq=True)
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {self.token}",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": "daedalusforge-offboarding-check",
        })
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
                return resp.status, (json.loads(raw) if raw else None), resp.headers.get("Link", "")
        except urllib.error.HTTPError as err:
            return err.code, None, ""

    def get(self, path, params=None):
        return self._req("GET", path, params=params)

    def paged(self, path, params=None, key=None):
        params = dict(params or {}, per_page=100)
        url, items = path, []
        while url:
            status, data, link = self.get(url, params)
            if status != 200:
                raise RuntimeError(f"GET {url} returned {status}")
            items.extend(data.get(key, []) if key else data)
            nxt = re.search(r'<([^>]+)>;\s*rel="next"', link or "")
            url, params = (nxt.group(1), None) if nxt else (None, None)
        return items

    def post(self, path, body):
        return self._req("POST", path, body=body)[0]

    def delete(self, path):
        return self._req("DELETE", path)[0]


def finding(kind, target, detail, action, ref=None):
    return {"kind": kind, "target": target, "detail": detail, "action": action, "ref": ref}


def matches(text, patterns):
    text = (text or "").lower()
    return any(p in text for p in patterns)


def crown_jewel_repos(gh, org, register_csv=None):
    """Repositories with crown_jewel = yes or unclassified (fail closed)."""
    if register_csv:
        import csv
        with open(register_csv, encoding="utf-8") as f:
            return sorted(r["repository"].split("/")[-1] for r in csv.DictReader(f)
                          if r.get("treated_as_crown_jewel", "true") == "true")
    repos = []
    for repo in gh.paged(f"/orgs/{org}/properties/values"):
        props = {p["property_name"]: p.get("value") for p in repo.get("properties", [])}
        if props.get("crown_jewel") in ("yes", "unclassified", None):
            repos.append(repo["repository_name"])
    return sorted(repos)


def check(gh, org, leavers, suppliers, repos, stale_days):
    out = []
    now = dt.datetime.now(dt.timezone.utc)

    # 1 Organisation membership of leavers (SCIM should already have suspended them)
    for login in leavers:
        status, _, _ = gh.get(f"/orgs/{org}/members/{login}")
        if status == 204:
            out.append(finding("org-member", login, "still listed as organisation member", "revoke"))

    # 2 Outside collaborators (organisations with personal accounts)
    for user in gh.paged(f"/orgs/{org}/outside_collaborators"):
        login = user["login"]
        if login in leavers or matches(login, suppliers):
            out.append(finding("outside-collaborator", login, "outside collaborator in organisation", "revoke"))

    # 3 Crown-jewel repositories: direct collaborators and deploy keys
    for repo in repos:
        for user in gh.paged(f"/repos/{org}/{repo}/collaborators", {"affiliation": "direct"}):
            login = user["login"]
            if login in leavers or matches(login, suppliers):
                out.append(finding("repo-collaborator", f"{org}/{repo}", f"direct collaborator {login}", "revoke",
                                   ref=login))
        for key in gh.paged(f"/repos/{org}/{repo}/keys"):
            added_by = key.get("added_by") or ""
            title = key.get("title") or ""
            last_used = key.get("last_used")
            detail = (f"deploy key '{title}' (id {key['id']}, read_only={key.get('read_only')}, "
                      f"added_by={added_by or 'unknown'}, last_used={last_used or 'never'})")
            if added_by in leavers or matches(title, suppliers):
                out.append(finding("deploy-key", f"{org}/{repo}", detail, "revoke", ref=key["id"]))
            elif not key.get("read_only", True):
                out.append(finding("deploy-key", f"{org}/{repo}", detail + "; write access", "review", ref=key["id"]))
            elif last_used:
                age = (now - dt.datetime.fromisoformat(last_used.replace("Z", "+00:00"))).days
                if age > stale_days:
                    out.append(finding("deploy-key", f"{org}/{repo}", detail + f"; unused {age} days", "review",
                                       ref=key["id"]))
            else:
                out.append(finding("deploy-key", f"{org}/{repo}", detail + "; owner unknown", "review", ref=key["id"]))

    # 4 GitHub App installations (never removed automatically)
    for inst in gh.paged(f"/orgs/{org}/installations", key="installations"):
        slug = inst.get("app_slug", "")
        if matches(slug, suppliers):
            out.append(finding("app-installation", slug,
                               f"installation {inst['id']}, repository_selection={inst.get('repository_selection')}",
                               "decide", ref=inst["id"]))

    # 5 Fine-grained personal access tokens and pending requests (GitHub App tokens only)
    for login in leavers:
        try:
            for pat in gh.paged(f"/orgs/{org}/personal-access-tokens", {"owner[]": login}):
                out.append(finding("fine-grained-pat", login,
                                   f"token '{pat.get('token_name')}' (id {pat['id']}), last used "
                                   f"{pat.get('token_last_used_at') or 'never'}, expires {pat.get('token_expires_at')}",
                                   "revoke", ref=pat["id"]))
        except RuntimeError as err:
            out.append(finding("fine-grained-pat", login, f"could not list tokens: {err}", "review"))
    try:
        for req in gh.paged(f"/orgs/{org}/personal-access-token-requests"):
            owner = (req.get("owner") or {}).get("login", "")
            if owner in leavers or matches(owner, suppliers):
                out.append(finding("pat-request", owner, f"pending request {req['id']} for '{req.get('token_name')}'",
                                   "deny", ref=req["id"]))
    except RuntimeError as err:
        out.append(finding("pat-request", "*", f"could not list token requests: {err}", "review"))
    return out


def apply(gh, org, findings):
    results = []
    pat_ids = [f["ref"] for f in findings if f["kind"] == "fine-grained-pat" and f["action"] == "revoke" and f["ref"]]
    if pat_ids:
        status = gh.post(f"/orgs/{org}/personal-access-tokens", {"action": "revoke", "pat_ids": pat_ids})
        results.append({"revoke_pats": pat_ids, "status": status})
    req_ids = [f["ref"] for f in findings if f["kind"] == "pat-request" and f["ref"]]
    if req_ids:
        status = gh.post(f"/orgs/{org}/personal-access-token-requests",
                         {"pat_request_ids": req_ids, "action": "deny", "reason": "Offboarding: leaver or supplier"})
        results.append({"deny_requests": req_ids, "status": status})
    for f in findings:
        if f["action"] != "revoke":
            continue
        if f["kind"] == "deploy-key":
            results.append({"delete_deploy_key": f["ref"], "repo": f["target"],
                            "status": gh.delete(f"/repos/{f['target']}/keys/{f['ref']}")})
        elif f["kind"] == "outside-collaborator":
            results.append({"remove_outside_collaborator": f["target"],
                            "status": gh.delete(f"/orgs/{org}/outside_collaborators/{f['target']}")})
        elif f["kind"] == "repo-collaborator":
            results.append({"remove_collaborator": f["ref"], "repo": f["target"],
                            "status": gh.delete(f"/repos/{f['target']}/collaborators/{f['ref']}")})
    return results


def to_markdown(org, leavers, suppliers, findings):
    lines = [f"# Offboarding check – {org}", "",
             f"Leavers: {', '.join(leavers) or '–'} · Suppliers: {', '.join(suppliers) or '–'} · "
             f"Run: {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')}", "",
             "| Kind | Target | Detail | Proposed action |", "|---|---|---|---|"]
    for f in findings:
        lines.append(f"| {f['kind']} | {f['target']} | {f['detail']} | {f['action']} |")
    if not findings:
        lines.append("| – | – | nothing found | – |")
    lines += ["", "Owner 1 (people manager or supplier manager): ______  Owner 2 (platform security): ______", ""]
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--org", required=True)
    ap.add_argument("--leaver", action="append", default=[], help="GitHub login of a leaver (repeatable)")
    ap.add_argument("--supplier", action="append", default=[],
                    help="lower-case text that identifies a supplier in logins, key titles or app slugs (repeatable)")
    ap.add_argument("--register", help="ip-register.csv to scope crown-jewel repositories")
    ap.add_argument("--stale-days", type=int, default=90)
    ap.add_argument("--out", default="offboarding")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--confirm", help="must equal --org when --apply is used")
    args = ap.parse_args(argv)

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("set GH_TOKEN to a GitHub App installation token")
    if not args.leaver and not args.supplier:
        raise SystemExit("give at least one --leaver or --supplier")
    suppliers = [s.lower() for s in args.supplier]

    gh = GitHub(token)
    repos = crown_jewel_repos(gh, args.org, args.register)
    findings = check(gh, args.org, args.leaver, suppliers, repos, args.stale_days)

    os.makedirs(args.out, exist_ok=True)
    report = {"org": args.org, "leavers": args.leaver, "suppliers": suppliers, "crown_jewel_repos": repos,
              "findings": findings, "applied": []}
    if args.apply:
        if args.confirm != args.org:
            raise SystemExit("--apply needs --confirm <org>; nothing was changed")
        report["applied"] = apply(gh, args.org, findings)
    with open(os.path.join(args.out, "findings.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, default=str)
    with open(os.path.join(args.out, "findings.md"), "w", encoding="utf-8") as f:
        f.write(to_markdown(args.org, args.leaver, suppliers, findings))
    open_items = [f for f in findings if f["action"] in ("revoke", "deny", "decide")]
    print(json.dumps({"crown_jewel_repos": len(repos), "findings": len(findings), "open": len(open_items),
                      "applied": len(report["applied"])}))
    return 2 if open_items and not args.apply else 0


if __name__ == "__main__":
    sys.exit(main())
