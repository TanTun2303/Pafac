---
name: lit-search
description: pafac stage 1. Search, rank and select papers with the pafac scripts. Used by L1.
user-invocable: false
---

# Literature search

**Purpose:** build `papers.jsonl` and `search_log.md`. **When:** step 1L.

## Procedure
1. **Query plan.** From the keywords and `requirements.md`, write 2–4 short queries (2–6 words each): the core topic, a synonym variant, the method side, the evaluation side (dataset or benchmark). Record the plan and why in `search_log.md`.
2. **Search.**
   ```
   .venv/bin/python .claude/pafac/scripts/lit_search.py RUN --query "..." --query "..." [--seed]
   ```
   Use `--seed` when `inputs/papers/` has PDFs. Sources: OpenAlex, arXiv, Semantic Scholar; window: the last `lit.window_years` years. One source failing is fine: it is logged. Check seed metadata that the script reports as unmatched and correct it in `papers.jsonl`.
3. **Rank** runs inside the search. To re-run it alone: `rank_venue.py RUN`.
4. **Select and download.**
   ```
   .venv/bin/python .claude/pafac/scripts/select_papers.py RUN [--also key1 key2]
   ```
   - **Seed-first rule:** seed papers are the basis and the source of evaluation protocols. Nothing is auto-selected then.
   - **Without seeds:** the top `lit.auto_top_k` by tier (SJR Q1 / CORE A*–A first), then citations per year, from the window only. They get `auto_selected: true`.
   - Before this step, delete clearly off-topic rows from `papers.jsonl`, and log each removal with the reason. Do not delete a paper because its results are inconvenient.
   - `--also` fetches PDFs of other papers worth reading in full (about 5–10).
5. **Extend mode** (`MODE=extend`): `lit_search.py RUN --extend --focus "<focus text>"` plus new `--query` variants. It keeps existing papers.
6. WebSearch is only for finding names and synonyms to search. A paper enters the review only through the scripts.

## Output
`papers.jsonl` (schema `paper`), `papers_raw.json`, `search_log.md` (queries, counts, removals, failures).

## Checklist
- [ ] 2–4 queries logged · [ ] `validate.py paper RUN/01_lit/papers.jsonl` is OK · [ ] PDFs fetched, or the paper marked abstract-only
