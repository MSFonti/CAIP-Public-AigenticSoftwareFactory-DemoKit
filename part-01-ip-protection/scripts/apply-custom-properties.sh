#!/usr/bin/env bash
# Part 1 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/apply-custom-properties.sh
# Purpose: Create the five required IP properties (fail closed), set DaedalusForge's repository values
#          and create the crown-jewel ruleset in evaluate mode.
# Guidelines: G-IP1, G-IP2, G-IP9
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage:
#   ORG=<organisation> ./scripts/apply-custom-properties.sh [--schema] [--values] [--ruleset] [--dry-run]
# Needs: gh CLI (authenticated as organisation owner or a GitHub App with
#        "Custom properties: admin" and "Administration: write"), jq.
set -euo pipefail

ORG="${ORG:?set ORG to your organisation, e.g. daedalusforge}"
API_VERSION="${API_VERSION:-2026-03-10}"
KIT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCHEMA_FILE="${KIT_DIR}/github/custom-properties.json"
VALUES_FILE="${KIT_DIR}/github/daedalusforge-repo-values.json"
RULESET_FILE="${KIT_DIR}/github/rulesets/crown-jewel-ruleset.json"

DO_SCHEMA=false; DO_VALUES=false; DO_RULESET=false; DRY_RUN=false
for arg in "$@"; do
  case "$arg" in
    --schema)  DO_SCHEMA=true ;;
    --values)  DO_VALUES=true ;;
    --ruleset) DO_RULESET=true ;;
    --dry-run) DRY_RUN=true ;;
    *) echo "unknown argument: $arg" >&2; exit 64 ;;
  esac
done
if ! $DO_SCHEMA && ! $DO_VALUES && ! $DO_RULESET; then
  DO_SCHEMA=true; DO_VALUES=true; DO_RULESET=true
fi

$DRY_RUN || command -v gh >/dev/null || { echo "gh CLI not found" >&2; exit 69; }
command -v jq >/dev/null || { echo "jq not found" >&2; exit 69; }

call() {
  # call <method> <path> <json-file-or-dash>
  local method="$1" path="$2" input="$3"
  if $DRY_RUN; then
    echo "DRY RUN: gh api --method ${method} ${path}"
    if [ "$input" = "-" ]; then cat; else jq -c . "$input"; fi
    return 0
  fi
  gh api --method "$method" "$path" \
    -H "Accept: application/vnd.github+json" \
    -H "X-GitHub-Api-Version: ${API_VERSION}" \
    --input "$input"
}

if $DO_SCHEMA; then
  echo "== 1/3 Custom property schema (replaces definitions of the same name)"
  call PATCH "/orgs/${ORG}/properties/schema" "$SCHEMA_FILE" >/dev/null
  echo "   properties: $(jq -r '[.properties[].property_name] | join(", ")' "$SCHEMA_FILE")"
fi

if $DO_VALUES; then
  echo "== 2/3 Property values per repository batch (max 30 repositories per call)"
  count=$(jq '.batches | length' "$VALUES_FILE")
  for i in $(seq 0 $((count - 1))); do
    batch=$(jq -c ".batches[$i]" "$VALUES_FILE")
    n=$(echo "$batch" | jq '.repository_names | length')
    if [ "$n" -gt 30 ]; then
      echo "   batch $i has $n repositories; split it (limit 30)" >&2
      exit 65
    fi
    echo "$batch" | call PATCH "/orgs/${ORG}/properties/values" - >/dev/null
    echo "   set: $(echo "$batch" | jq -r '.repository_names | join(", ")')"
  done
fi

if $DO_RULESET; then
  echo "== 3/3 Crown-jewel ruleset (created in evaluate mode)"
  name=$(jq -r '.name' "$RULESET_FILE")
  existing=""
  if ! $DRY_RUN; then
    existing=$(gh api "/orgs/${ORG}/rulesets" -H "X-GitHub-Api-Version: ${API_VERSION}" \
      --jq ".[] | select(.name == \"${name}\") | .id" || true)
  fi
  if [ -n "$existing" ]; then
    call PUT "/orgs/${ORG}/rulesets/${existing}" "$RULESET_FILE" >/dev/null
    echo "   updated ruleset ${name} (id ${existing})"
  else
    call POST "/orgs/${ORG}/rulesets" "$RULESET_FILE" >/dev/null
    echo "   created ruleset ${name}"
  fi
  echo "   read rule insights for two weeks, then set \"enforcement\": \"active\" and run --ruleset again"
fi

echo "done"
