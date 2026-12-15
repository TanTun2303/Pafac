---
name: baseline-reimpl
description: pafac stage 3. Run official baseline code or reimplement from the paper. Used by E.
user-invocable: false
---

# Baseline

**Purpose:** our own re-run of the baseline: the number the method is compared with. **When:** `MODE=setup`.

## Procedure
1. **Official code exists:** use it at a fixed commit and record the URL and commit. Change only data loading and output, so that it uses our harness. Read the code before running it.
2. **No code:** implement from the paper. Make a list of everything needed (architecture, preprocessing, optimizer, schedule, hyperparameters) with the E id or page for each. **Every unspecified detail is a choice:** record it in `setup.json` with the options and why.
3. **Fairness:** baseline and method share the data, preprocessing, harness, seeds and tuning budget. Tune on validation only. If you tune the method over k settings, give the baseline k settings too.
4. Keep the code flat and short: one file per config family, shapes in comments, no framework of your own.
5. Put the reported value next to the re-run in the report. A difference is described, not "fixed": do not tune toward the reported number, and never replace the re-run with it.

## Checklist
- [ ] Source and commit, or a list of choices · [ ] same harness and seeds · [ ] equal tuning effort
