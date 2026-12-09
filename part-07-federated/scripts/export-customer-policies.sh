#!/usr/bin/env bash
# Part 7 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/export-customer-policies.sh
# Purpose: Run by the CUSTOMER's policy owner (Atlantis) at T1: exports the Azure Policy assignments that apply to the
#          AssetOps subscription plus the policy and initiative definitions they reference, writes SHA256SUMS and,
#          optionally, pushes and signs the bundle so that the producer can verify where it came from.
# Guidelines: G-F13, G-F5
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage:
#   ./export-customer-policies.sh /subscriptions/<subscription-id> [output-directory]
# Optional environment variables for publishing the signed bundle:
#   BUNDLE_REF=atlantisregistry.azurecr.io/policy/assetops-profile:3.1.0   (oras push target)
#   NOTATION_KEY=<notation-key-name>                                    (notation sign key, e.g. Azure Key Vault plugin)
# Requires: Azure CLI (logged in to the customer tenant), jq; oras and notation only for publishing.
set -euo pipefail

SCOPE="${1:?usage: $0 /subscriptions/<subscription-id> [output-directory]}"
OUT="${2:-policy-export}"
API_VERSION="2023-04-01"

command -v az >/dev/null || { echo "Azure CLI not found" >&2; exit 2; }
command -v jq >/dev/null || { echo "jq not found" >&2; exit 2; }

mkdir -p "$OUT/definitions"

echo "Exporting assignments effective at $SCOPE (including inherited ones)"
az policy assignment list --scope "$SCOPE" --disable-scope-strict-match --output json > "$OUT/assignments.raw.json"

# Slim, stable view that the producer maps to requirement IDs
jq '[.[] | {name, displayName, policyDefinitionId, enforcementMode, scope,
            parameters: (.parameters // {} | with_entries(.value = .value.value))}] | sort_by(.name)' \
  "$OUT/assignments.raw.json" > "$OUT/assignments.json"

echo "Exporting referenced definitions"
jq -r '.[].policyDefinitionId' "$OUT/assignments.json" | sort -u | while read -r definition_id; do
  file_name="$(echo "$definition_id" | tr '/' '_' | sed 's/^_//').json"
  az rest --method get \
    --url "https://management.azure.com${definition_id}?api-version=${API_VERSION}" \
    --output json > "$OUT/definitions/$file_name"
  # Initiatives reference further definitions; export those as well
  if [[ "$definition_id" == *"/policySetDefinitions/"* ]]; then
    jq -r '.properties.policyDefinitions[].policyDefinitionId' "$OUT/definitions/$file_name" | sort -u |
      while read -r member_id; do
        member_file="$(echo "$member_id" | tr '/' '_' | sed 's/^_//').json"
        [[ -f "$OUT/definitions/$member_file" ]] && continue
        az rest --method get \
          --url "https://management.azure.com${member_id}?api-version=${API_VERSION}" \
          --output json > "$OUT/definitions/$member_file"
      done
  fi
done

rm -f "$OUT/assignments.raw.json"
( cd "$OUT" && find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS )
echo "Wrote $(jq length "$OUT/assignments.json") assignments and $(find "$OUT/definitions" -type f | wc -l) definitions to $OUT"

if [[ -n "${BUNDLE_REF:-}" ]]; then
  command -v oras >/dev/null || { echo "oras not found" >&2; exit 2; }
  ( cd "$OUT" && oras push "$BUNDLE_REF" \
      --artifact-type application/vnd.daedalusforge.policy-profile.v1 \
      assignments.json SHA256SUMS definitions )
  if [[ -n "${NOTATION_KEY:-}" ]]; then
    command -v notation >/dev/null || { echo "notation not found" >&2; exit 2; }
    notation sign --key "$NOTATION_KEY" "$BUNDLE_REF"
  fi
  echo "Published $BUNDLE_REF - send the digest to the producer through the exchange gateway (T1)"
fi
