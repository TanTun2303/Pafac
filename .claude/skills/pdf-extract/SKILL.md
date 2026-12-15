---
name: pdf-extract
description: pafac stage 1. Turn PDFs into page-located evidence records. Used by L1.
user-invocable: false
---

# PDF extraction

**Purpose:** text and tables with page numbers, then evidence. **When:** after papers are selected.

## Procedure
1. `.venv/bin/python .claude/pafac/scripts/pdf_extract.py RUN` (all selected and seed papers) or `--key <k> ...`.
   Output: `01_lit/extracted/<key>.json` = `{key, source, scanned, pages: [{page, text, tables}]}`.
2. Read the pages that matter: abstract, method summary, **experimental setup, result tables**, limitations, future work.
3. Write evidence records (skill `evidence-citation`) to `evidence.jsonl`. For each selected or seed paper, aim for:
   - the main claim and method;
   - dataset, split, metrics with their definitions, number of runs or seeds;
   - reported numbers of the method and **every baseline** in the main table;
   - limitations and future work.
   For papers known only by abstract: 1–2 records.
4. Table extraction is best effort. Check a table against the page text before you record a number. If they disagree, read the PDF page itself with the Read tool.
5. **Scanned PDF** (`scanned: true`) or no PDF: use the abstract only, and add a note in the record and in `search_log.md`.

## Checklist
- [ ] Page numbers are PDF pages from the extract · [ ] numbers carry metric, dataset and condition · [ ] `validate.py evidence` is OK
