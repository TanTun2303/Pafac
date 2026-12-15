---
name: lit-synthesis
description: pafac stage 1. Write literature_review.md from evidence. Used by L2.
user-invocable: false
---

# Literature synthesis

**Purpose:** `01_lit/literature_review.md`, the file the user reads. **When:** step 1A.

## Procedure
1. Read all of `evidence.jsonl` and `papers.jsonl`. Group the evidence by question, not by paper.
2. **Cross-check:** for each claim you plan to make, open the extract at the cited location and confirm that it says so. Do not use a record that fails this check, and report it in `note`.
3. Copy `.claude/pafac/templates/literature_review.md` and fill the sections: 1 Scope & search log · 2 Paper table · 3 Findings (F) · 4 Research gaps (G) · 5 New problems (N: emerging problems from recent papers and their future-work sections) · 6 Problems we discovered (P) · 7 Evaluation protocols summary · 8 Limitations of this review.
4. **Item format** (parsed by a script, so keep it exact, one line per marker):
   ```
   ### F1 — <statement>
   **Evidence:** E3, E17
   **Explanation:** <why the evidence supports it>
   **Confidence:** high
   ```
   Confidence: high = several independent sources or one strong direct measurement; medium = one good source; low = indirect.
5. **P items** show the reasoning chain: the observations (with E ids), then the inference. Good sources: contradictions between papers, untested assumptions, weak evaluations.
6. A gap means "we searched and did not find it". Say which search that rests on.

## Checklist
- [ ] Every item has all three markers · [ ] the explanation is an argument, not a restatement · [ ] limitations name the abstract-only papers and failed sources
