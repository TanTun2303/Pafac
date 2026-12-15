#!/usr/bin/env bash
# Sequential experiment queue. Copy to 03_exp/code/ and launch with launch_queue.py (never directly).
# queue.tsv: one run per line, "<run_name><TAB><command>"; run_name = <config>_s<seed>. Validation data only.
# Each command must write ../logs/runs/<run_name>.json = {"config","seed","metrics":{...}} (read by stats.py).
# Markers in ../logs: DONE_<run>, FAILED_<run>, QUEUE_DONE. Finished runs are skipped, so a relaunch resumes.
set -uo pipefail
cd "$(dirname "$0")" || exit 1
only=""; [[ "${1:-}" == "--only" ]] && only="$2"
logs=../logs; mkdir -p "$logs/runs"
run_dir="$(cd ../.. && pwd)"
scripts="${PAFAC_SCRIPTS:?launch with launch_queue.py}"
root="$(cd "$scripts/../../.." && pwd)"
py="$root/.venv/bin/python"; [[ -x "$py" ]] || py=python3
device="$(nvidia-smi -L >/dev/null 2>&1 && echo gpu0 || echo cpu)"; device="${PAFAC_DEVICE:-$device}"
while IFS=$'\t' read -r name cmd <&3; do
  [[ -z "$name" || "$name" == \#* ]] && continue
  [[ -n "$only" && "$name" != "$only" ]] && continue
  [[ -e "$logs/DONE_$name" ]] && continue
  t0=$(date +%s.%N)
  if bash -c "$cmd" > "$logs/$name.log" 2>&1; then rm -f "$logs/FAILED_$name"; touch "$logs/DONE_$name"
  else echo "exit $?" > "$logs/FAILED_$name"; fi
  h=$(awk -v a="$t0" -v b="$(date +%s.%N)" 'BEGIN{printf "%.6f",(b-a)/3600}')
  "$py" "$scripts/gpu_ledger.py" add "$run_dir" --run-name "$name" --hours "$h" --device "$device"
done 3< queue.tsv
date -Is > "$logs/QUEUE_DONE"
