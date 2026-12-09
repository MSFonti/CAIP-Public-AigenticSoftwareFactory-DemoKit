#!/usr/bin/env bash
# Part 6 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/offline-verify.sh
# Purpose: High side (Ottalla OT intake runner, F-INT high side). Verify a transfer bundle offline before
#          anyone decides on acceptance: tarball digest against the out-of-band value, safe extraction,
#          two export signatures, file checksums, age and digest of the trusted root, revocation list,
#          Notation signatures with the locally installed trust policy, GitHub attestations (provenance
#          and SBOM) with the imported trusted root and the immutable repository ID. Writes a hash-chained
#          intake record. Promotion to trusted/ happens only after the human acceptance (H8b).
# Guidelines: G-F3, G-S3, G-S4, G-S6, G-L7-4
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Trust anchors are installed on the intake runner by key ceremony and NEVER taken from the bundle:
#   $INTAKE_CONF/allowed_signers                      SSH principals of the transfer officers
#   $INTAKE_CONF/xdg/notation/trustpolicy.oci.json   see trust/trustpolicy.oci.json
#   $INTAKE_CONF/xdg/notation/truststore/x509/...    DaedalusForge release, policy, PSIRT and TSA roots
# Usage (run by the two import officers together):
#   EXPECTED_TAR_DIGEST=<read-by-phone> EXPECTED_ROOT_DIGEST=<read-by-phone> \
#     scripts/offline-verify.sh /media/import/OTU-3.6.0-01.tar
set -euo pipefail

BUNDLE_TAR="${1:?usage: offline-verify.sh <bundle.tar>}"
INTAKE_CONF="${INTAKE_CONF:-/etc/daedalusforge-intake}"
STATE="${STATE:-/var/lib/daedalusforge-intake}"
WORK="${WORK:-/srv/intake}"
QREG="${QREG:-registry.ot.ottalla.local/quarantine}"
MAX_TRUST_AGE_DAYS="${MAX_TRUST_AGE_DAYS:-30}"      # illustrative; binding value set by SEC (G-S4)
CLOCK_SKEW_SECONDS=600
SBOM_PREDICATE="https://cyclonedx.org/bom"
: "${EXPECTED_TAR_DIGEST:?read the tarball digest from the out-of-band call}"
: "${EXPECTED_ROOT_DIGEST:?read the trusted-root digest from the out-of-band call}"
export XDG_CONFIG_HOME="$INTAKE_CONF/xdg"             # Notation reads trust store and policy from here

RESULT="rejected"; BUNDLE_ID="unknown"; NOTE="started"
die() { NOTE="$*"; echo "GATE FAILED: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "missing tool: $1"; }
for t in oras gh notation yq jq sha256sum tar ssh-keygen; do need "$t"; done
mkdir -p "$STATE" "$WORK"
touch "$STATE/revoked-digests.txt" "$STATE/evidence-log.jsonl"

# Append a hash-chained intake record on every exit, passed or rejected (G-S6).
record() {
  local prev seq rec hash
  prev="$(tail -n 1 "$STATE/evidence-log.jsonl" | jq -r '.hash // "genesis"' 2>/dev/null || echo genesis)"
  [[ -n "$prev" ]] || prev="genesis"
  seq="$(( $(wc -l < "$STATE/evidence-log.jsonl") + 1 ))"
  rec="$(jq -cn --arg seq "$seq" --arg at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" --arg bundle "$BUNDLE_ID" \
          --arg result "$RESULT" --arg note "$NOTE" --arg tar "$EXPECTED_TAR_DIGEST" --arg prev "$prev" \
          '{seq: ($seq|tonumber), at: $at, type: "intake", bundle: $bundle, result: $result, note: $note,
            tarDigest: $tar, prev: $prev}')"
  hash="$(printf '%s' "$prev$rec" | sha256sum | cut -d' ' -f1)"
  jq -c --arg h "sha256:$hash" '. + {hash: $h}' <<<"$rec" >> "$STATE/evidence-log.jsonl"
}
trap record EXIT

# 1 Media integrity and the out-of-band digest.
actual="$(sha256sum "$BUNDLE_TAR" | cut -d' ' -f1)"
[[ -f "$BUNDLE_TAR.sha256" ]] && grep -q "^$actual " "$BUNDLE_TAR.sha256" || die "tarball does not match its sidecar checksum"
[[ "$actual" == "${EXPECTED_TAR_DIGEST#sha256:}" ]] || die "tarball digest differs from the out-of-band value"

# 2 Safe extraction: no absolute paths, no parent references, no links, no devices.
if tar -tvf "$BUNDLE_TAR" | awk '{print substr($1,1,1)}' | grep -qv '^[-d]$'; then die "bundle contains links or special files"; fi
if tar -tf "$BUNDLE_TAR" | grep -Eq '(^/|(^|/)\.\.(/|$))'; then die "bundle contains unsafe paths"; fi
BUNDLE_ID="$(tar -tf "$BUNDLE_TAR" | head -n 1 | cut -d/ -f1)"
[[ -n "$BUNDLE_ID" && ! -e "$WORK/$BUNDLE_ID" ]] || die "bundle id empty or already imported: $BUNDLE_ID"
tar -C "$WORK" --no-same-owner --no-same-permissions -xf "$BUNDLE_TAR"
B="$WORK/$BUNDLE_ID"; M="$B/manifest/bundle-manifest.yaml"

# 3 Two distinct export signatures over SHA256SUMS.
signers=0
for sig in "$B"/SHA256SUMS.*.sig; do
  [[ -e "$sig" ]] || continue
  id="$(basename "$sig" .sig)"; id="${id#SHA256SUMS.}"
  ssh-keygen -Y verify -f "$INTAKE_CONF/allowed_signers" -I "$id" -n daedalusforge-transfer -s "$sig" \
    < "$B/SHA256SUMS" >/dev/null || die "export signature of $id does not verify"
  signers=$((signers + 1))
done
(( signers >= 2 )) || die "two export signatures required, found $signers"

# 4 Every file listed, nothing extra.
( cd "$B" && sha256sum --quiet -c SHA256SUMS ) || die "file checksum mismatch"
listed="$(cut -c67- "$B/SHA256SUMS" | sort)"
present="$(cd "$B" && find . -type f ! -name 'SHA256SUMS*' | sort)"
[[ "$listed" == "$present" ]] || die "bundle contains files that SHA256SUMS does not list"

# 5 Fresh trusted root (G-S4): digest from the call, maximum age, not from the future.
root="$B/trust/trusted_root.jsonl"
[[ "sha256:$(sha256sum "$root" | cut -d' ' -f1)" == "sha256:${EXPECTED_ROOT_DIGEST#sha256:}" ]] \
  || die "trusted root digest differs from the out-of-band value"
generated="$(date -u -d "$(cat "$B/trust/trusted_root.generated-at")" +%s)" || die "unreadable trusted-root timestamp"
now="$(date -u +%s)"
(( generated <= now + CLOCK_SKEW_SECONDS )) || die "trusted root is dated in the future"
age_days=$(( (now - generated) / 86400 ))
(( age_days <= MAX_TRUST_AGE_DAYS )) || die "trusted root is $age_days days old (maximum $MAX_TRUST_AGE_DAYS)"

# 6 Items: revocation list first, so that its entries already apply to the rest of this bundle.
verify_item() {
  local i="$1" name type version target source digest
  name="$(yq -r ".items[$i].name" "$M")"; type="$(yq -r ".items[$i].type" "$M")"
  version="$(yq -r ".items[$i].version" "$M")"; target="$(yq -r ".items[$i].target" "$M")"
  source="$(yq -r ".items[$i].source" "$M")"; digest="${source##*@}"
  echo "== $name ($type $version)"
  if grep -qx "$digest" "$STATE/revoked-digests.txt"; then die "$name $digest is revoked"; fi

  oras cp -r --from-oci-layout "$B/oci/$name:$version" "$QREG/$target:$version"
  [[ "$(oras manifest fetch --descriptor "$QREG/$target:$version" | jq -r .digest)" == "$digest" ]] \
    || die "$name: digest in quarantine differs from the manifest"

  if [[ "$type" != "advisory-db" ]]; then
    notation verify "$QREG/$target@$digest" || die "$name: Notation signature rejected by local trust policy"
  fi

  if [[ -f "$B/attestations/$name.repo-id" ]]; then
    local repo_name expected ids
    repo_name="$(cat "$B/attestations/$name.repo-name")"; expected="$(cat "$B/attestations/$name.repo-id")"
    ids="$(gh attestation verify "oci://$QREG/$target@$digest" -R "$repo_name" \
            --bundle "$B/attestations/$digest.jsonl" --custom-trusted-root "$root" \
            --format json --jq '.[].verificationResult.signature.certificate.sourceRepositoryIdentifier' | sort -u)"
    [[ "$ids" == "$expected" ]] || die "$name: provenance from repository ID '$ids', expected '$expected'"
    gh attestation verify "oci://$QREG/$target@$digest" -R "$repo_name" \
      --bundle "$B/attestations/$digest.jsonl" --custom-trusted-root "$root" \
      --predicate-type "$SBOM_PREDICATE" >/dev/null || die "$name: no valid SBOM attestation"
  fi

  if [[ "$type" == "revocation" ]]; then
    local rc=0
    "$(dirname "$0")/apply-revocation.sh" --gate-only "$QREG/$target@$digest" || rc=$?
    case "$rc" in
      0) ;;
      3) echo "Note: certificate entries need a key ceremony (runbooks/two-person-import.md, section 7)." ;;
      *) die "revocation list rejected" ;;
    esac
  fi
  if [[ "$type" == "image" ]] && command -v trivy >/dev/null 2>&1; then
    trivy image --skip-db-update --offline-scan --exit-code 1 --severity CRITICAL "$QREG/$target@$digest" \
      || die "$name: critical vulnerability without VEX statement"
  fi
}

count="$(yq '.items | length' "$M")"
for ((i = 0; i < count; i++)); do
  if [[ "$(yq -r ".items[$i].type" "$M")" == "revocation" ]]; then verify_item "$i"; fi
done
for ((i = 0; i < count; i++)); do
  if [[ "$(yq -r ".items[$i].type" "$M")" != "revocation" ]]; then verify_item "$i"; fi
done

RESULT="passed-awaiting-H8b"; NOTE="all checks passed; trusted root ${age_days}d old"
echo
echo "Gate passed for $BUNDLE_ID. Nothing is promoted yet."
echo "Next: both import officers countersign SHA256SUMS; Ottalla's operations lead decides acceptance (H8b);"
echo "then promote each item from quarantine/ to trusted/ as described in runbooks/two-person-import.md."
