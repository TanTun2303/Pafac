---
name: task-spec
description: pafac stage 2. Write task_draft.md/.json for the idea chosen at G2. Used by I2.
user-invocable: false
---

# Task specification

**Purpose:** the contract the experiment follows. The user confirms it, then it is frozen. **When:** step 2T (`MODE=taskspec`).

## Protocol selection
1. From `eval_protocols.json`, take the protocols that fit the chosen idea and group them by (dataset, split, metric).
2. Within the group that fits the hypothesis, pick the protocol with the **highest reported baseline on the primary metric** (the lowest, if lower is better). Public code is **not** required. Never compare values across groups.
3. Name an `alternative_id` (the next best; `null` if there is none, and say so).
4. If the call says the user wants the alternative protocol or an edit, do exactly that and note the change.

## Writing
1. Fill `.claude/pafac/templates/task.md` → `03_exp/task_draft.md`, and `task_draft.json` (schema `task`) with the same content. `version` = `state.task_version + 1`. For version 2 and later, fill "Reason for this version".
2. **Baseline:** `reported_value` from the protocol; `has_public_code` true only if you found the code.
3. **Ablations:** each one removes or replaces a single component, so that the gain can be attributed. Include the trivial control if there is one (e.g. the baseline with the same extra data or compute).
4. **Metrics:** copy the definitions. One primary metric.
5. **Success criterion:** written now, numeric, and checkable from `results_test.json` alone. Include what would count as a failure.
6. **Budget:** the estimate from `compute-estimate` must fit `gpu_hours_per_idea`.

## Checklist
- [ ] `why_strongest` names the numbers compared · [ ] `sealed_part` is concrete · [ ] `.md` and `.json` agree · [ ] `validate.py step 2T RUN` is OK
