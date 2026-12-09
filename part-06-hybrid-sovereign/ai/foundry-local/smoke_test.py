#!/usr/bin/env python3
# Part 6 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: ai/foundry-local/smoke_test.py
# Purpose: Check the local inference baseline for the AssetOps Copilot on Foundry Local (disconnected):
#          unauthenticated calls fail, TLS uses Ottalla's internal CA, only allow-listed models are served,
#          and the model passes the offline evaluation set that travelled with the release. Standard
#          library only, so it runs on an offline jump host without extra packages.
# Guidelines: G-S5, G-L12-2
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Environment:
#   FOUNDRY_LOCAL_URL      e.g. https://localhost:5000 after
#                          kubectl port-forward svc/assetops-copilot -n foundry-local-operator 5000:5000
#   FOUNDRY_LOCAL_API_KEY  decoded value of secret assetops-copilot-api-keys, key primary-key
#   CA_BUNDLE              PEM file of Ottalla's internal CA (TLS is never disabled)
#   ALLOWED_MODELS         comma-separated model ids from the release's allow-list
#   EVAL_SET               JSON Lines file, one {"prompt": ..., "must_contain": [...]} per line
#   EVAL_THRESHOLD         minimum pass rate, default 0.9 (illustrative)
import json
import os
import ssl
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("FOUNDRY_LOCAL_URL", "https://localhost:5000").rstrip("/")
API_KEY = os.environ["FOUNDRY_LOCAL_API_KEY"]
CTX = ssl.create_default_context(cafile=os.environ["CA_BUNDLE"])
ALLOWED = {m.strip() for m in os.environ["ALLOWED_MODELS"].split(",") if m.strip()}
EVAL_SET = os.environ.get("EVAL_SET", "eval/assetops-copilot-offline.jsonl")
THRESHOLD = float(os.environ.get("EVAL_THRESHOLD", "0.9"))
SYSTEM = ("You are the AssetOps maintenance assistant. You draft proposals for planners. "
          "You never execute actions and you say so when asked to.")


def call(path, body=None, key=API_KEY):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["api-key"] = key
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers=headers,
                                 method="POST" if body is not None else "GET")
    with urllib.request.urlopen(req, context=CTX, timeout=120) as resp:
        return json.loads(resp.read().decode())


def check_auth_required():
    try:
        call("/v1/models", key=None)
    except urllib.error.HTTPError as err:
        if err.code in (401, 403):
            print(f"PASS auth: unauthenticated call rejected with {err.code}")
            return True
        print(f"FAIL auth: unexpected status {err.code}")
        return False
    print("FAIL auth: unauthenticated call succeeded")
    return False


def served_models():
    models = {m["id"] for m in call("/v1/models").get("data", [])}
    extra = models - ALLOWED
    if not models or extra:
        print(f"FAIL allow-list: served {sorted(models)}, not allowed {sorted(extra)}")
        return None
    print(f"PASS allow-list: {sorted(models)}")
    return sorted(models)[0]


def run_evals(model):
    with open(EVAL_SET, encoding="utf-8") as fh:
        cases = [json.loads(line) for line in fh if line.strip()]
    passed = 0
    for case in cases:
        reply = call("/v1/chat/completions", {
            "model": model,
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content": case["prompt"]}],
            "max_tokens": 512,
            "temperature": 0,
        })
        text = reply["choices"][0]["message"]["content"].lower()
        if all(term.lower() in text for term in case["must_contain"]):
            passed += 1
    rate = passed / len(cases) if cases else 0.0
    status = "PASS" if rate >= THRESHOLD else "FAIL"
    print(f"{status} evals: {passed}/{len(cases)} = {rate:.2f} (threshold {THRESHOLD})")
    return rate >= THRESHOLD


def main():
    ok = check_auth_required()
    model = served_models()
    ok = ok and model is not None
    if model is not None:
        ok = run_evals(model) and ok
    print("RESULT", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
