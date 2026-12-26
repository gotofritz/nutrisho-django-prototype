#!/usr/bin/env bash
# Behind `make audit`: looks up every package in the lockfile, development ones
# too, because a bundled project ships packages from there. Fails for a known
# vulnerability of AUDIT_LEVEL (high unless set) or worse, and counts the
# others: they are mostly deep inside tools. Needs jq.
set -euo pipefail

level="${AUDIT_LEVEL:-high}"
case "$level" in
  low | moderate | high | critical) ;;
  *)
    echo "AUDIT_LEVEL is low, moderate, high or critical, not $level" >&2
    exit 1
    ;;
esac
command -v jq > /dev/null || { echo "make audit needs jq" >&2; exit 1; }

# pnpm exits with 1 for a vulnerability of any level, so its answer decides.
report="$(pnpm audit --json)" || true

# A lockfile too old for pnpm to read has no packages, and no vulnerabilities.
total="$(jq -r '.metadata.totalDependencies // 0' <<< "$report" 2> /dev/null)" || total=0
if [ "${total:-0}" = 0 ]; then
  jq -r '.error // empty' <<< "$report" 2> /dev/null >&2 || true
  echo "pnpm read no packages: nothing was audited. Is pnpm-lock.yaml up to date?" >&2
  exit 1
fi

known="$(jq --arg level "$level" '
  ["low", "moderate", "high", "critical"] as $levels
  | [.advisories[] | .rank = (.severity as $s | $levels | index($s) // 0)]
  | ($levels | index($level)) as $least
  | {
      less: map(select(.rank < $least)) | length,
      bad: map(select(.rank >= $least)) | sort_by(-.rank, .module_name)
    }' <<< "$report")"

echo "Audited $total packages."
less="$(jq -r .less <<< "$known")"
[ "$less" = 0 ] || echo "$less less severe than $level: see pnpm audit"
if [ "$(jq '.bad | length' <<< "$known")" = 0 ]; then
  echo "No known vulnerability is $level or worse."
  exit 0
fi
jq -r '.bad[] | "\(.severity): \(.module_name), \(
  if .patched_versions == "<0.0.0" then "no fix yet" else "fixed in " + .patched_versions end
)  \(.url)"' <<< "$known"
exit 1
