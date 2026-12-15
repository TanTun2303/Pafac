---
name: lit-quality-check
description: pafac stage 1. Run the automatic quality check and write the focus for an extra search. Used by L2.
user-invocable: false
---

# Literature quality check

**Purpose:** catch missing evidence before the debate. **When:** at the end of step 1A (the orchestrator runs it again as step 1Q).

## Procedure
1. `.venv/bin/python .claude/pafac/scripts/lit_quality.py RUN` writes `quality.json`.
2. It passes when: at least `lit.min_verified_papers` papers are in `refs.bib`; every F / G / N / P item has at least one resolvable evidence id, an explanation and a confidence; findings and gaps exist.
3. Fix what you can yourself: format errors, wrong ids, or an item with no support (find evidence or delete the item).
4. If papers or evidence are missing, do not lower the bar. Put a **focus text** in your `note` for one extra search (`MODE=extend`), 5–15 words of searchable terms naming what is missing, e.g. "gaussian noise augmentation kernel SVM digits benchmark".

The extra search runs at most `lit.max_extra_search_rounds` time(s). After that the pipeline continues and the failure stays on record.

## Checklist
- [ ] Format problems fixed · [ ] a remaining failure is explained and has a focus text
