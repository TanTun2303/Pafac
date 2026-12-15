---
name: evidence-citation
description: How pafac agents record evidence and cite it. Loaded by all pafac-* agents.
user-invocable: false
---

# Evidence and citation

**Purpose:** make every statement about prior work traceable. **When:** whenever you read a source or make a claim about one.

## Evidence record (one JSON line in `01_lit/evidence.jsonl`, written by L1)
```json
{"id": "E12", "paper_key": "smith2025robust", "location": {"page": 5, "table": "2"}, "kind": "number", "content": "ResNet-18 accuracy 91.2 at sigma=0.5 on CIFAR-10 test", "note": "mean of 5 runs"}
```
- `kind`: `quote` (verbatim), `number`, `table`, `figure`, `claim` (faithful paraphrase).
- `location`: the most exact place you can give: page, section, table, figure. For an abstract-only source use `{"section": "abstract"}`.
- `content`: at most 60 words. Numbers always carry metric, dataset and condition.
- Ids are unique and never reused or renumbered. In `extend` mode, continue from the highest id.

## Citing
- In reviews, ideas, tasks and reports: `(E12)` or `(E3, E17)`. In the paper: `\cite{key}` with a key from `refs.bib`.
- Cite the evidence that supports the statement itself, not a paper on the same topic.

## When support is missing
Write "no evidence found", lower the confidence, or drop the claim. If sources disagree, cite both sides. Never fill a gap from memory.

## Checklist
- [ ] Location exact · [ ] content matches the source · [ ] every cited id exists
