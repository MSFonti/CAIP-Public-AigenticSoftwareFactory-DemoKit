#!/usr/bin/env bash
# Part 3 · The AI-Driven Software Factory on Microsoft · Starter Kit
# File: scripts/entry-gate-h8b.sh
# Purpose: Receiver entry gate for an artefact transfer (T3). "verify" re-checks everything the
#          sender claims with the receiver's own tools and policy and writes a verification report
#          (READY_FOR_H8B or QUARANTINE). It never accepts. "record" writes the receiver exchange
#          record AFTER the acceptance owner has decided H8b, cross-referencing the sender record.
# Guidelines: G-F3, G-F8, G-F18
# Status: illustrative sample – verify against current documentation (checked 2026-12-09). Provided as is, without warranty.
#
# Usage (online receiver, for example ops-ch-saas or ops-atlantis):
#   scripts/entry-gate-h8b.sh verify --image <registry>/apps/assetops-platform@sha256:<hex> \
#       --bundle <registry>/transfer/assetops-platform@sha256:<hex> --out intake/
# Usage (disconnected receiver, for example ops-ottalla; material arrives on controlled media):
#   OFFLINE_DIR=/media/intake scripts/entry-gate-h8b.sh verify --image ... --bundle ... --out intake/
#   OFFLINE_DIR must contain image.jsonl, sbom.jsonl, passport.jsonl (attestation bundles),
#   trusted_root.jsonl and the pulled bundle files in bundle/.
# After the acceptance owner's decision:
#   scripts/entry-gate-h8b.sh record --report intake/verification-report.json \
#       --decision accepted --approver <upn> --sender-record <ledger-id>
#
# Requirements on the isolated intake runner (pin versions): gh >= 2.97.0, jq, oras, trivy,
# python3 with jsonschema and pyyaml, the receiver's own copy of tools/passport_check.py.

set -euo pipefail

SENDER_REPO="${SENDER_REPO:-daedalusforge/assetops-platform}"
SENDER_REPO_ID="${SENDER_REPO_ID:-812345678}"
SIGNER_WORKFLOW="${SIGNER_WORKFLOW:-daedalusforge/assetops-platform/.github/workflows/build.yml}"
RECEIVER="${RECEIVER:-ops-ch-saas}"
MIN_TRUST_LEVEL="${MIN_TRUST_LEVEL:-TL2}"
VULN_SEVERITY="${VULN_SEVERITY:-CRITICAL}"
PASSPORT_PREDICATE="https://factory.example/passport/v1"
SBOM_PREDICATE="https://cyclonedx.org/bom"
OFFLINE_DIR="${OFFLINE_DIR:-}"

usage() {
  sed -n '11,24p' "$0"
  exit 2
}

log() { printf '%s %s\n' "$(date -u +%H:%M:%S)" "$*" >&2; }

verify_attestation() {
  # $1 = subject (oci://... or local file), $2 = predicate type or "", $3 = offline bundle file, $4 = output
  local subject="$1" predicate="$2" offline_bundle="$3" out="$4"
  local args=(attestation verify "$subject" --repo "$SENDER_REPO" --format json)
  if [[ -n "$predicate" ]]; then
    args+=(--predicate-type "$predicate")
  else
    args+=(--signer-workflow "$SIGNER_WORKFLOW")
  fi
  if [[ -n "$OFFLINE_DIR" ]]; then
    args+=(--bundle "$OFFLINE_DIR/$offline_bundle" --custom-trusted-root "$OFFLINE_DIR/trusted_root.jsonl")
  fi
  gh "${args[@]}" > "$out"
}

cmd_verify() {
  local image="" bundle="" out="intake"
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --image) image="$2"; shift 2 ;;
      --bundle) bundle="$2"; shift 2 ;;
      --out) out="$2"; shift 2 ;;
      *) usage ;;
    esac
  done
  [[ -n "$image" && -n "$bundle" ]] || usage
  mkdir -p "$out"
  local failures=()

  log "1/6 build provenance, signer workflow and immutable repository ID"
  if verify_attestation "oci://$image" "" image.jsonl "$out/provenance.json" &&
     jq -e --arg id "$SENDER_REPO_ID" \
       'all(.[]; .verificationResult.signature.certificate.sourceRepositoryIdentifier == $id)' \
       "$out/provenance.json" > /dev/null; then
    log "    provenance ok"
  else
    failures+=("provenance or repository ID")
  fi

  log "2/6 SBOM attestation on the image"
  verify_attestation "oci://$image" "$SBOM_PREDICATE" sbom.jsonl "$out/sbom-attestation.json" ||
    failures+=("SBOM attestation")

  log "3/6 passport attestation on the transfer bundle"
  verify_attestation "oci://$bundle" "$PASSPORT_PREDICATE" passport.jsonl "$out/passport-attestation.json" ||
    failures+=("passport attestation")

  log "4/6 pull the bundle and compare the passport with its attested predicate"
  if [[ -n "$OFFLINE_DIR" ]]; then
    cp -r "$OFFLINE_DIR/bundle" "$out/bundle"
  else
    oras pull "$bundle" --output "$out/bundle" > /dev/null
  fi
  if ! jq -e --slurpfile p "$out/bundle/passport.json" \
       'any(.[]; .verificationResult.statement.predicate == $p[0])' \
       "$out/passport-attestation.json" > /dev/null; then
    failures+=("passport in bundle differs from attested passport")
  fi

  log "5/6 receiver's own vulnerability policy on the SBOM (never the sender's)"
  trivy sbom "$out/bundle/sbom.cdx.json" --exit-code 1 --severity "$VULN_SEVERITY" --quiet \
    --format json --output "$out/vulnerabilities.json" || failures+=("vulnerability policy ($VULN_SEVERITY)")

  log "6/6 passport completeness, minimum trust level and image binding"
  local digest="${image##*@}"
  python3 tools/passport_check.py "$out/bundle/passport.json" --transfer T3 \
    --schema passport/application-passport.schema.json \
    --min-trust-level "$MIN_TRUST_LEVEL" --image-digest "$digest" \
    --json-report "$out/passport-report.json" || failures+=("passport completeness")

  local status="READY_FOR_H8B"
  [[ ${#failures[@]} -eq 0 ]] || status="QUARANTINE"
  local failures_json="[]"
  if [[ ${#failures[@]} -gt 0 ]]; then
    failures_json=$(printf '%s\n' "${failures[@]}" | jq -R . | jq -s .)
  fi
  jq -n --arg status "$status" --arg receiver "$RECEIVER" --arg image "$image" --arg bundle "$bundle" \
    --arg at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" --arg mode "$([[ -n "$OFFLINE_DIR" ]] && echo offline || echo online)" \
    --argjson failures "$failures_json" \
    '{status: $status, receiver: $receiver, transferPoint: "T3", image: $image, bundle: $bundle,
      verificationMode: $mode, failures: $failures, verifiedAt: $at,
      note: "Automated verification only. Acceptance (H8b) is a human decision."}' \
    > "$out/verification-report.json"
  log "result: $status (report: $out/verification-report.json)"
  [[ "$status" == "READY_FOR_H8B" ]]
}

cmd_record() {
  local report="" decision="" approver="" sender_record=""
  while [[ $# -gt 0 ]]; do
    case "$1" in
      --report) report="$2"; shift 2 ;;
      --decision) decision="$2"; shift 2 ;;
      --approver) approver="$2"; shift 2 ;;
      --sender-record) sender_record="$2"; shift 2 ;;
      *) usage ;;
    esac
  done
  [[ -f "$report" && -n "$approver" && -n "$sender_record" ]] || usage
  case "$decision" in accepted|rejected) ;; *) usage ;; esac
  if [[ "$decision" == "accepted" ]] && ! jq -e '.status == "READY_FOR_H8B"' "$report" > /dev/null; then
    log "refusing: a quarantined transfer cannot be recorded as accepted"
    exit 1
  fi
  local dir
  dir="$(dirname "$report")"
  jq --arg decision "$decision" --arg approver "$approver" --arg sender "$sender_record" \
     --arg reportHash "sha256:$(sha256sum "$report" | cut -d' ' -f1)" \
     --arg at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
     '{side: "receiver", receiver: .receiver, transferPoint: .transferPoint, image: .image, bundle: .bundle,
       decision: "H8b", outcome: $decision, decidedBy: $approver, decidedAt: $at,
       counterReference: $sender, verificationReport: $reportHash}' \
     "$report" > "$dir/receiver-record.json"
  sha256sum "$dir/receiver-record.json" | tee "$dir/receiver-record.sha256"
  log "receiver record written; hand it to the evidence-ledger client of $RECEIVER"
}

main() {
  [[ $# -ge 1 ]] || usage
  local sub="$1"; shift
  case "$sub" in
    verify) cmd_verify "$@" ;;
    record) cmd_record "$@" ;;
    *) usage ;;
  esac
}

main "$@"
