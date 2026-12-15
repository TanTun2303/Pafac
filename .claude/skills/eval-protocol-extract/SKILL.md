---
name: eval-protocol-extract
description: pafac stage 1. Extract evaluation protocols into eval_protocols.json. Used by L2.
user-invocable: false
---

# Evaluation protocol extraction

**Purpose:** `01_lit/eval_protocols.json`, from which the task protocol is chosen. **When:** step 1A.

## Source papers
Seed papers if there are any, otherwise the `auto_selected` ones. Others only if they define the standard benchmark.

## Format (array; schema `eval_protocols`)
```json
[{"id": "P-1", "source_paper_key": "...", "location": {"page": 4, "section": "4.1"}, "task": "...",
  "dataset": {"name": "...", "version": null, "source_url": null},
  "split": {"type": "fixed|cv|scenario_holdout|prompt_holdout|other", "details": "..."},
  "sealed_part": "what must be held out until the end",
  "metrics": [{"name": "accuracy", "definition": "exact definition from the paper", "averaging": null, "threshold": null, "higher_is_better": true}],
  "primary_metric": "accuracy",
  "reported_baselines": [{"method": "...", "value": 0.902, "metric": "accuracy", "conditions": "...", "location": {"page": 2, "table": "1"}}],
  "runs_or_seeds": 3, "gaps": ["what the paper does not specify"]}]
```

## Rules
- **Copy metric definitions exactly:** averaging, thresholds, what counts as positive. If unspecified, say so in `gaps`.
- **Grouping:** numbers are comparable only within the same (dataset, split, metric) group. Use the same names for the same thing, so that groups can be matched.
- **Strongest baseline:** record every baseline in the main table, the paper's own method included, since it is a baseline for us. The strongest one per group decides the protocol later. Public code is not a criterion.
- **Sealed part by type:** fixed → the test split; cv → an outer fold or a fresh holdout; scenario_holdout → the unused scenarios (e.g. attacks); prompt_holdout → the held-out prompts; other → state it.
- `value` is a number on the paper's own scale; put the scale in `conditions`.

## Checklist
- [ ] Each number has a location · [ ] `sealed_part` is concrete · [ ] `validate.py eval_protocols` is OK
