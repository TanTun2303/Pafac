---
name: stats-report
description: pafac stage 3. Compute statistics and write report.md. Used by E.
user-invocable: false
---

# Statistics and report

**Purpose:** `results.json`, `report.md`, `figs/`. **When:** `MODE=analyze`.

## Procedure
1. Check `queue_status.py RUN`. List failed runs. Never fill in a missing run: compare on the seeds both configs have, and say so.
2. ```
   .venv/bin/python .claude/pafac/scripts/stats.py --in RUN/03_exp/logs/runs --split val --out RUN/03_exp/results.json [--paper-reported <json>]
   ```
   It gives mean, sample std, bootstrap 95% CI (10 000 resamples), paired tests of the method against every other config, and Holm-adjusted p. Follow the field's convention from `domain_pack.md` for what goes in the main table.
3. Fill `.claude/pafac/templates/report.md` → `03_exp/report.md`: 1 Summary · 2 Results table · 3 What each result means · 4 Hypothesis verdict · 5 Choices and rationale · 6 Limitations · 7 GPU-h used. Section 5 copies **every** entry of `choices[]`, deviations first. Keep the heading "Choices and rationale" ("Lựa chọn và lý do" in Vietnamese).
4. **Figures** in `03_exp/figs/`, as PDF plus PNG, with error bars and axis units. At least one: the primary metric per config.

## Honest reading
- With 3 seeds, tests have little power: a p above 0.05 is "not shown", not "no effect". A bootstrap over 3 values is narrow and unreliable: say so.
- The verdict follows the success criterion in the task, not the best-looking metric. A negative result is a result.
- If an ablation does as well as the method, the component is not what helps. Say it.
- These are validation numbers, and choices were made on them. The test comes later.

## Checklist
- [ ] Numbers match `results.json` · [ ] failed runs reported · [ ] `validate.py step 3A RUN` is OK
