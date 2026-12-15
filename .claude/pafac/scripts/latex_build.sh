#!/usr/bin/env bash
# latex_build.sh <paper dir> [--check] : latexmk -pdf main.tex with bibtex; prints the log tail on failure.
# --check builds in a temporary copy, so a reviewer can test the build without changing the paper directory.
set -uo pipefail
if [[ $# -lt 1 || "$1" == "--help" ]]; then sed -n '2,3p' "$0"; [[ "${1:-}" == "--help" ]]; exit; fi
dir="$1"; [[ -f "$dir/main.tex" ]] || { echo "missing: $dir/main.tex" >&2; exit 1; }
if [[ "${2:-}" == "--check" ]]; then
  tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
  cp -r "$dir/." "$tmp/"; dir="$tmp"
fi
cd "$dir" || exit 1
latexmk -pdf -bibtex -interaction=nonstopmode -halt-on-error -file-line-error main.tex > build.out 2>&1
code=$?
if [[ $code -ne 0 || ! -s main.pdf ]]; then
  echo "BUILD FAILED (exit $code)" >&2
  grep -nE '^[^ ]+:[0-9]+: |^! ' build.out | head -15 >&2
  tail -n 40 build.out >&2
  exit 1
fi
grep -E 'undefined (references|citations)|Citation .* undefined|Reference .* undefined' main.log | sort -u | head -20
echo "OK: $dir/main.pdf"
