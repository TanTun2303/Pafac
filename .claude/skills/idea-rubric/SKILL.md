---
name: idea-rubric
description: pafac stage 2. Idea schema and 1-10 scoring anchors. Used by I1, I2, I3.
user-invocable: false
---

# Idea rubric

**Purpose:** comparable ideas and comparable scores. **When:** you propose or score an idea.

## Idea object (schema `idea`; every field is required)
```json
{"id": "IDEA-101", "title": "...", "parents": [], "links": {"gaps": ["G1"], "problems": ["P1"], "findings": ["F2"]},
 "hypothesis": "falsifiable, names the metric and the direction", "method_sketch": "...", "novelty_claim": "...",
 "nearest_prior_art": [{"key": "refs.bib key", "difference": "..."}], "expected_contribution": "...",
 "protocol_id": "P-1", "datasets": ["..."], "baselines": ["..."], "metrics": ["..."],
 "compute": {"vram_gb": 6, "gpu_hours": 10}, "risks": ["..."], "kill_criteria": ["..."], "status": "active"}
```
Each idea links to at least one G, N, P or F item (put N ids under `problems`). One idea tests one hypothesis. Prefer a simple method with a clean ablation over a stack of parts.

## Anchors
| | Feasibility | Novelty | Significance |
|---|---|---|---|
| **1–2** | Data unavailable, or far over 12 GB / the per-idea GPU-h | Already published | Closes no listed gap |
| **3–4** | Fits only with cuts that weaken the test | A known method on a near-identical setting | Small corner case |
| **5–6** | Fits, with one real risk | A known method in a new setting, with a reason to expect a difference | Closes part of a gap |
| **7–8** | Fits with margin; data and protocol ready | A new mechanism or a new combination with a clear rationale; differs from the nearest key on a point that matters | Closes a listed gap that several papers share |
| **9–10** | Uses a small part of the budget; the pilot is trivial | No close prior art after a targeted search | Changes how the field evaluates or builds |

The limits come from config (`hardware.vram_gb`, `budget.gpu_hours_per_idea`), as snapshotted in `00_input.md`. Novelty above 6 needs a named nearest paper and its difference.

## Checklist
- [ ] Hypothesis can fail · [ ] prior-art keys exist in `refs.bib` · [ ] compute is an estimate, not a wish
