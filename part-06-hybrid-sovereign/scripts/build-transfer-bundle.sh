#!/usr/bin/env bash
# Part 6 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/build-transfer-bundle.sh
# Purpose: Low side (DaedalusForge F-INT exit station). Build a transfer bundle for a disconnected site from
#          transfer/bundle-manifest.yaml: copy every OCI item by digest with all referrers into an OCI
#          layout, download attestation bundles, capture immutable repository IDs, generate a fresh
#          trusted root, write checksums; after two people have signed, seal everything into one tarball.
# Guidelines: G-F2, G-S3, G-S4, G-L7-4
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Requires: oras >= 1.2 (recursive copy "oras cp -r" is marked preview), gh with "gh attestation",
#           notation (low-side trust policy that trusts DaedalusForge's own signing identities), yq v4 (mikefarah),
#           sha256sum, tar, ssh-keygen (OpenSSH >= 8.2 for "-Y verify").
# Usage:
#   scripts/build-transfer-bundle.sh build transfer/bundle-manifest.yaml ./out
#   (two people sign ./out/<bundle-id>/SHA256SUMS, see runbooks/two-person-import.md)
#   scripts/build-transfer-bundle.sh seal ./out/<bundle-id> ./allowed_signers
set -euo pipefail

die() { echo "ERROR: $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || die "missing tool: $1"; }

build() {
  local manifest="$1" out_root="$2"
  for t in oras gh notation yq sha256sum tar; do need "$t"; done
  [[ -f "$manifest" ]] || die "manifest not found: $manifest"

  local id; id="$(yq -r '.bundle.id' "$manifest")"
  [[ -n "$id" && "$id" != "null" ]] || die "bundle.id missing"
  local out="$out_root/$id"
  [[ ! -e "$out" ]] || die "$out exists; bundles are never rebuilt in place"
  mkdir -p "$out"/{oci,attestations,trust,manifest}
  cp "$manifest" "$out/manifest/bundle-manifest.yaml"

  local count; count="$(yq '.items | length' "$manifest")"
  for ((i = 0; i < count; i++)); do
    local name type version source repo digest
    name="$(yq -r ".items[$i].name" "$manifest")"
    type="$(yq -r ".items[$i].type" "$manifest")"
    version="$(yq -r ".items[$i].version" "$manifest")"
    source="$(yq -r ".items[$i].source" "$manifest")"
    repo="$(yq -r ".items[$i].provenanceRepo // \"\"" "$manifest")"
    [[ "$source" == *@sha256:* ]] || die "$name: source must be pinned by digest"
    [[ "$source" != *"<"* ]] || die "$name: replace the placeholder digest in the manifest"
    digest="${source##*@}"
    echo "== $name ($type $version) $digest"

    # Low side verifies its own signatures before anything leaves (vendor data has no Notation signature).
    if [[ "$type" != "advisory-db" ]]; then
      notation verify "$source"
    fi

    # Image or artifact plus all referrers (signatures, SBOM, VEX, model card, evaluation report).
    oras cp -r --to-oci-layout "$source" "$out/oci/$name:$version"

    # Provenance and SBOM attestations from GitHub Actions, verified offline on the high side.
    if [[ -n "$repo" ]]; then
      ( cd "$out/attestations" && gh attestation download "oci://$source" -R "$repo" )
      [[ -s "$out/attestations/$digest.jsonl" ]] || die "$name: no attestation bundle downloaded"
      # Offline verification compares names only; the immutable repository ID travels with the bundle.
      gh api "repos/$repo" --jq .id > "$out/attestations/$name.repo-id"
      echo "$repo" > "$out/attestations/$name.repo-name"
    fi
  done

  # Fresh trusted root with every bundle (G-S4). It has no built-in expiry, so we record when it was made.
  gh attestation trusted-root > "$out/trust/trusted_root.jsonl"
  date -u +%Y-%m-%dT%H:%M:%SZ > "$out/trust/trusted_root.generated-at"
  local root_digest; root_digest="$(sha256sum "$out/trust/trusted_root.jsonl" | cut -d' ' -f1)"
  yq -i ".trustMaterial.trustedRoot.generatedAt = \"$(cat "$out/trust/trusted_root.generated-at")\" |
         .trustMaterial.trustedRoot.digest = \"sha256:$root_digest\"" "$out/manifest/bundle-manifest.yaml"

  # Checksums over every file, in stable order. Two people sign this file before sealing.
  ( cd "$out" && find . -type f ! -name 'SHA256SUMS*' -print0 | sort -z | xargs -0 sha256sum ) > "$out/SHA256SUMS"

  echo
  echo "Built $out"
  echo "Trusted root digest for the out-of-band call: sha256:$root_digest"
  echo "Next: export officer and transfer officer each sign $out/SHA256SUMS:"
  echo "  ssh-keygen -Y sign -f <your-key> -n daedalusforge-transfer -I <your-identity> $out/SHA256SUMS"
  echo "  mv $out/SHA256SUMS.sig $out/SHA256SUMS.<your-identity>.sig"
}

seal() {
  local dir="$1" signers="$2"
  for t in ssh-keygen sha256sum tar; do need "$t"; done
  [[ -f "$dir/SHA256SUMS" ]] || die "no SHA256SUMS in $dir"
  [[ -f "$signers" ]] || die "allowed_signers file not found: $signers"

  # Exactly the files listed must exist and match before sealing.
  ( cd "$dir" && sha256sum --quiet -c SHA256SUMS )

  local -a ids=()
  local sig identity
  for sig in "$dir"/SHA256SUMS.*.sig; do
    [[ -e "$sig" ]] || continue
    identity="$(basename "$sig" .sig)"; identity="${identity#SHA256SUMS.}"
    ssh-keygen -Y verify -f "$signers" -I "$identity" -n daedalusforge-transfer -s "$sig" < "$dir/SHA256SUMS" \
      || die "signature of $identity does not verify"
    ids+=("$identity")
  done
  local distinct; distinct="$(printf '%s\n' "${ids[@]:-}" | sed '/^$/d' | sort -u | wc -l)"
  (( distinct >= 2 )) || die "two distinct signatures required, found $distinct"

  local id; id="$(basename "$dir")"
  local parent; parent="$(dirname "$dir")"
  tar -C "$parent" --sort=name --owner=0 --group=0 --numeric-owner -cf "$parent/$id.tar" "$id"
  ( cd "$parent" && sha256sum "$id.tar" > "$id.tar.sha256" )
  echo "Sealed $parent/$id.tar"
  echo "Tarball digest for the out-of-band call: $(cut -d' ' -f1 "$parent/$id.tar.sha256")"
  echo "Write $id.tar and $id.tar.sha256 to two write-once media, bag and seal them, record the seal IDs."
}

case "${1:-}" in
  build) shift; [[ $# -eq 2 ]] || die "usage: $0 build <bundle-manifest.yaml> <out-dir>"; build "$@" ;;
  seal)  shift; [[ $# -eq 2 ]] || die "usage: $0 seal <bundle-dir> <allowed_signers>"; seal "$@" ;;
  *) die "usage: $0 build <bundle-manifest.yaml> <out-dir> | seal <bundle-dir> <allowed_signers>" ;;
esac
