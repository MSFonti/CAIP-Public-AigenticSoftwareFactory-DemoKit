#!/usr/bin/env bash
# Part 6 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/apply-revocation.sh
# Purpose: High side (Ottalla). Verify and apply a signed revocation list (revocation/revocation-list.yaml):
#          check the PSIRT signature with the local trust policy, refuse replays, add revoked digests to the
#          intake gate, and in full mode remove them from the trusted registry and update the Gatekeeper
#          constraint (platform/deny-revoked-digests.yaml). Certificate entries are reported for a key ceremony.
# Guidelines: G-S4, G-S7, G-L7-4, G-S6
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage:
#   scripts/apply-revocation.sh --gate-only registry.ot.ottalla.local/quarantine/psirt/revocation-list@sha256:<digest>
#   scripts/apply-revocation.sh --full      registry.ot.ottalla.local/quarantine/psirt/revocation-list@sha256:<digest>
# Exit codes: 0 applied, 1 rejected, 3 applied but a key ceremony is required for certificate entries.
set -euo pipefail

MODE="${1:?usage: apply-revocation.sh --gate-only|--full <reference@digest>}"
REF="${2:?usage: apply-revocation.sh --gate-only|--full <reference@digest>}"
INTAKE_CONF="${INTAKE_CONF:-/etc/daedalusforge-intake}"
STATE="${STATE:-/var/lib/daedalusforge-intake}"
WORK="${WORK:-/srv/intake}"
SITE="${SITE:-ottalla-ot}"
TREG="${TREG:-registry.ot.ottalla.local/trusted}"
CONSTRAINT_FILE="${CONSTRAINT_FILE:-$(dirname "$0")/../platform/deny-revoked-digests.yaml}"
export XDG_CONFIG_HOME="$INTAKE_CONF/xdg"

die() { echo "REVOCATION REJECTED: $*" >&2; exit 1; }
for t in oras notation yq jq sha256sum; do command -v "$t" >/dev/null 2>&1 || die "missing tool: $t"; done
[[ "$MODE" == "--gate-only" || "$MODE" == "--full" ]] || die "unknown mode $MODE"
[[ "$REF" == *@sha256:* ]] || die "reference must be pinned by digest"
if [[ "$MODE" == "--full" ]]; then command -v kubectl >/dev/null 2>&1 || die "missing tool: kubectl"; fi
mkdir -p "$STATE" "$WORK"
touch "$STATE/revoked-digests.txt" "$STATE/evidence-log.jsonl"
[[ -f "$STATE/revocation-sequence" ]] || echo 0 > "$STATE/revocation-sequence"

# 1 Signature: only the PSIRT identity may sign revocation lists (trust/trustpolicy.oci.json).
notation verify "$REF" || die "PSIRT signature not valid"

# 2 Fetch the list into a fresh working directory.
dir="$WORK/revocation-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$dir"
oras pull "$REF" -o "$dir" >/dev/null
list="$(find "$dir" -maxdepth 1 -name '*.yaml' | head -n 1)"
[[ -n "$list" ]] || die "no YAML file in the artifact"

# 3 Content checks: kind, scope, monotonic sequence, timestamp sanity.
[[ "$(yq -r '.kind' "$list")" == "RevocationList" ]] || die "not a RevocationList"
yq -e ".spec.scope[] | select(. == \"$SITE\")" "$list" >/dev/null || die "list is not addressed to $SITE"
seq="$(yq -r '.metadata.sequence' "$list")"
last="$(cat "$STATE/revocation-sequence")"
[[ "$seq" =~ ^[0-9]+$ ]] || die "sequence is not a number"
if (( seq == last )) && [[ "$(cat "$STATE/revocation-last-digest" 2>/dev/null)" == "${REF##*@}" ]]; then
  echo "Revocation list sequence $seq already applied; nothing to do."
  exit 0
fi
(( seq > last )) || die "sequence $seq is not newer than $last (replay or conflicting list)"
issued="$(date -u -d "$(yq -r '.metadata.issuedAt' "$list")" +%s)" || die "unreadable issuedAt"
(( issued <= $(date -u +%s) + 600 )) || die "list is dated in the future"

# 4 Digest entries: the list is complete, so it replaces the digest set; never shrink silently.
new="$dir/revoked-digests.txt"
yq -r '.spec.entries[] | select(.type == "artifact-digest") | .digest' "$list" | sort -u > "$new"
removed="$(comm -23 <(sort -u "$STATE/revoked-digests.txt") "$new" || true)"
if [[ -n "$removed" ]]; then
  echo "Note: these digests are no longer listed and stay blocked until SEC confirms in writing:"
  echo "$removed"
  sort -u "$STATE/revoked-digests.txt" "$new" > "$dir/merged.txt" && mv "$dir/merged.txt" "$new"
fi
cp "$new" "$STATE/revoked-digests.txt"
echo "$seq" > "$STATE/revocation-sequence"
echo "${REF##*@}" > "$STATE/revocation-last-digest"
echo "Gate updated: $(wc -l < "$new") revoked digests, sequence $seq."

# 5 Full mode: remove revoked releases from trusted/ and deny them at admission.
if [[ "$MODE" == "--full" ]]; then
  while IFS=$'\t' read -r digest repo; do
    [[ -n "$digest" ]] || continue
    if oras manifest fetch --descriptor "$TREG/$repo@$digest" >/dev/null 2>&1; then
      oras manifest delete --force "$TREG/$repo@$digest"
      echo "Removed $TREG/$repo@$digest"
    fi
  done < <(yq -r '.spec.entries[] | select(.type == "artifact-digest") | [.digest, .repository] | @tsv' "$list")

  digests_json="$(jq -R . < "$new" | jq -cs .)"
  yq "(select(.kind == \"K8sDenyRevokedDigests\") | .spec.parameters.digests) = $digests_json" \
    "$CONSTRAINT_FILE" > "$dir/deny-revoked-digests.yaml"
  kubectl apply -f "$dir/deny-revoked-digests.yaml"
  echo "Admission constraint updated."
fi

# 6 Evidence record (hash-chained, same log as the intake gate) and acknowledgement for the PSIRT channel.
prev="$(tail -n 1 "$STATE/evidence-log.jsonl" | jq -r '.hash // "genesis"' 2>/dev/null || echo genesis)"
[[ -n "$prev" ]] || prev="genesis"
rec="$(jq -cn --arg at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" --arg ref "$REF" --arg seq "$seq" --arg mode "$MODE" \
        --arg prev "$prev" --arg n "$(wc -l < "$new")" \
        '{at: $at, type: "revocation", list: $ref, sequence: ($seq|tonumber), mode: $mode,
          revokedDigests: ($n|tonumber), prev: $prev}')"
hash="$(printf '%s' "$prev$rec" | sha256sum | cut -d' ' -f1)"
jq -c --arg h "sha256:$hash" '. + {hash: $h}' <<<"$rec" >> "$STATE/evidence-log.jsonl"
echo "ACK $SITE revocation-list sequence $seq applied ($MODE) record sha256:$hash" | tee "$dir/acknowledgement.txt"

# 7 Certificate entries cannot be applied by script: trust stores change only by key ceremony.
certs="$(yq -r '.spec.entries[] | select(.type == "signing-certificate") | .subject' "$list")"
if [[ -n "$certs" ]]; then
  echo "KEY CEREMONY REQUIRED for:"
  echo "$certs"
  exit 3
fi
