#!/usr/bin/env bash
# pafac_run_test.sh RUN : one-shot test evaluation. The only way to touch RUN/sealed/.
# Interpreter: 03_exp/code/PYTHON (one line with a path, written by the experimenter), else the project .venv.
set -uo pipefail
if [[ $# -ne 1 || "$1" == "--help" || "$1" == "-h" ]]; then sed -n '2,3p' "$0"; [[ $# -eq 1 ]]; exit; fi
here="$(cd "$(dirname "$0")" && pwd)"
root="$(cd "$here/../../.." && pwd)"
run="$(realpath -e "$1")" || exit 1
py="$root/.venv/bin/python"; [[ -x "$py" ]] || py=python3
"$py" "$here/run_test_checks.py" pre "$run" || exit 1
epy="$py"; [[ -s "$run/03_exp/code/PYTHON" ]] && epy="$(head -n1 "$run/03_exp/code/PYTHON")"
cd "$run/03_exp/code" || exit 1
PAFAC_SCRIPTS="$here" "$epy" eval_test.py --sealed "$run/sealed" --out "$run/03_exp/results_test.json" 2>&1 | tee "$run/03_exp/logs/test_eval.log"
code=${PIPESTATUS[0]}
"$py" "$here/run_test_checks.py" post "$run" "$code"
