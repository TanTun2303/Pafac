---
name: number-audit
description: pafac stage 4. Run the number and citation audits and audit the experiment code. Used by R1.
user-invocable: false
---

# Number, citation and code audit

**Purpose:** find wrong numbers and broken experiments before any judgment of the text. **When:** first in step 4R.

## Scripts
```
.venv/bin/python .claude/pafac/scripts/number_audit.py RUN     # {pass, mismatches[], allowed[]}
.venv/bin/python .claude/pafac/scripts/cite_audit.py RUN       # {pass, unknown_keys[]}
bash .claude/pafac/scripts/latex_build.sh RUN/04_paper --check
```
Exit code 1 means findings, not a crash. Put the results in `audits` of `meta.json`. Each real problem also becomes an issue with `source: "audit"`.

Then check by hand:
- **`allowed[]`:** is each `% audit-ok` literal really a setup constant? A result there is a major issue.
- `numbers.tex` is current: the key values equal those in `results_test.json` (summary) and `task_v<n>.json` (reported baseline).
- The prose agrees with the numbers: direction, size, "significant", which config is best.
- 5 citations at random: does the evidence support the sentence?
- The paper states the number of test evaluations in `state.json`.

## Code audit (`03_exp/code/`)
- [ ] **Leakage:** preprocessing fitted on train only; no duplicates across splits
- [ ] **Test use:** no code path reads the sealed data except `eval_test.py`; no tuning on test; the raw data is not used to rebuild the test part
- [ ] **Seeds:** set everywhere, the same for all configs; the seed changes what it should
- [ ] **Metric:** the implementation matches the protocol's definition (averaging, threshold)
- [ ] **Fairness:** baseline and method have the same data, epochs and tuning effort
- [ ] **Ablations** change one thing each
- [ ] The method in the paper is the method in the code
- [ ] `choices[]` in `setup.json` is complete; deviations are in the paper

Findings go to `audits.code.findings[]` with file and line. You read code; you do not change or run it.
