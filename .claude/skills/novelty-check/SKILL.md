---
name: novelty-check
description: pafac stage 2. Targeted prior-art search on one idea. Used by I2.
user-invocable: false
---

# Novelty check

**Purpose:** find out whether the idea already exists. **When:** for every idea that enters the top-k, and again before the task spec.

## Procedure
1. Reduce the idea to its claim: *method X* for *problem Y* under *condition Z*.
2. Search for that claim, not the topic: 2–3 queries covering X+Y, a synonym of X + Y, and X+Z. Use WebSearch, and the OpenAlex API: `https://api.openalex.org/works?search=<query>&per-page=10`. Do not limit the years: old work counts.
3. For the closest 1–3 hits, read at least the abstract, and the method if available.
4. Report in your turn: nearest work (title, year, link or key) · what it already does · the remaining difference · whether that difference matters for the hypothesis.
5. Verdict: `exists` (novelty 1–2), `incremental` (3–5), `distinct` (6 or more). If the search failed or was thin, say so: absence of hits is weak evidence.
6. If the idea should cite a paper that is not in `refs.bib`, name it in `note` so the orchestrator can pass it to L1. Do not edit `01_lit/`.

## Checklist
- [ ] Queries listed · [ ] nearest work named, or the search described
