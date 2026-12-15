---
name: experiment-runner
description: pafac stage 3. Pilot, budget check, queue and launch. Used by E.
user-invocable: false
---

# Experiment runner

**Purpose:** run baseline, method and ablations × seeds on **validation only**, in the background. **When:** the end of `MODE=setup` or `MODE=extend`.

## Procedure
1. **Pilot:** run one seed of the most expensive config, for a short but representative time. Measure minutes per run and peak VRAM. Save the model the way the queue will. Add its time to the ledger:
   `.venv/bin/python .claude/pafac/scripts/gpu_ledger.py add RUN --run-name pilot --hours <h> --device <gpu0|cpu>`
2. **Project:** `projected_gpu_hours` = all queued runs + 10%. Then `gpu_ledger.py check RUN --projected <h>`. If it fails: cut cost without changing the hypothesis (log the choice), or write `setup.json` with `status: not_launched` and a `reason` that starts with "budget:".
3. **Queue:** copy `.claude/pafac/templates/run_queue.sh` to `03_exp/code/` unchanged, and write `queue.tsv`: one line per run, `<config>_s<seed><TAB><command>`. Commands run in `03_exp/code/`, use the interpreter in `PYTHON`, save the model, and write `../logs/runs/<run>.json`. Order by seed (every config for seed 0 first), so that a partial queue is still comparable. The script times each run, writes to the ledger, and leaves `DONE_<run>`, `FAILED_<run>` and `QUEUE_DONE`.
4. **Write `setup.json`** (schema `setup`), then launch:
   ```
   .venv/bin/python .claude/pafac/scripts/launch_queue.py RUN --projected <h>
   ```
   It checks the budget, starts the queue detached (its own session), and prints `{pid, start_time}`. Put both in `setup.json` with `status: launched`. (It fills them in by itself if `setup.json` already exists.)
5. Do not wait for the queue. Return.

## Extend mode
Add lines to `queue.tsv`. Finished runs are skipped. To redo a run, use a new config name; do not delete old results. The harness stays locked.

## Deviations
Every choice goes into `choices[]` in `setup.json`. `deviates_from_task: true` when it differs from `task_v<n>`. If it **changes the hypothesis**, set `changes_hypothesis: true` and `status: not_launched`, and do not launch: the task is rewritten and the user confirms it.

## Checklist
- [ ] No command mentions the sealed data · [ ] pilot in the ledger · [ ] `validate.py setup RUN/03_exp/setup.json` is OK
