---
name: eval-harness
description: pafac stage 3. Build, test, seal and lock the evaluation harness. Used by E.
user-invocable: false
---

# Evaluation harness

**Purpose:** evaluation fixed before any result exists. **When:** `MODE=setup`, in this exact order.

1. **Prepare the data.** Build the split from the protocol, with a fixed split seed, inside `03_exp/code/data/`: `train`, `val`, and the sealed part as its own file. The protocol's split has no validation part → carve it out of train and log the choice. Check for duplicates and leakage between parts.
2. **Seal.**
   ```
   .venv/bin/python .claude/pafac/scripts/seal_test.py seal RUN --src RUN/03_exp/code/data/<test file> --protocol P-<n>
   ```
   From now on you cannot read it, so do not print or analyze the test part before this step either. Do not rebuild it later from the raw data. If the protocol was sealed in an earlier task version, reuse it: rebuild only train and val, with the same split seed. `--copy-external` is for a held-out file that only exists in the user's dataset: the original stays readable, so never open it.
3. **Write the harness** in `03_exp/code/`:
   - `harness.py`: metrics (standard library implementations such as `sklearn.metrics`), loading, and `evaluate(predict_fn, data)`.
   - `eval_val.py`: evaluates one run on val and writes `../logs/runs/<run>.json` = `{"config", "seed", "metrics": {...}}`.
   - `eval_test.py --sealed <dir> --out <file>`: loads the saved model of **every finished run** (find them by `../logs/DONE_*`, so that later ablations need no edit), evaluates them on `<dir>/P-<n>/…`, writes one JSON per run to a temporary directory, then calls
     `python $PAFAC_SCRIPTS/stats.py --in <tmp> --split test --out <file>` with the project interpreter if this environment lacks scipy or jsonschema. It prints no test values.
   - Any random corruption (e.g. noise) uses a fixed seed derived from the run seed, so every config sees the same inputs.
4. **Test it** (`test_harness.py`): each metric on synthetic data with a known answer (all right, all wrong, a hand-computed mix); against the dataset's official script when there is one (`official_script_checked`; `null` if none exists); and a **full rehearsal** of `eval_test.py` on a fake sealed directory made from validation data, after the pilot has saved a model. The real run happens once, so it must not fail on a bug.
5. **Lock** both files, after the tests pass and before the queue starts:
   ```
   .venv/bin/python .claude/pafac/scripts/hash_lock.py lock RUN/03_exp/code/harness.py
   .venv/bin/python .claude/pafac/scripts/hash_lock.py lock RUN/03_exp/code/eval_test.py
   ```
   Record `harness: {path: "03_exp/code/harness.py", sha256, tests_passed, official_script_checked}` in `setup.json`. After this they cannot be edited. A bug found later means `status: blocked`, with the reason.

## Checklist
- [ ] sealed → written → tested → locked · [ ] config names `baseline`, `method`, `ablation_<x>` · [ ] the rehearsal passed
