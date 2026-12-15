---
name: review-rubric
description: pafac stage 4. Review scores, decision rules, issue levels and severity. Used by R1, R2.
user-invocable: false
---

# Review rubric

**Purpose:** consistent, usable reviews. **When:** step 4R.

## Scores (1–10)
| Criterion | 1–3 | 4–5 | 6–7 | 8–10 |
|---|---|---|---|---|
| **Novelty** | Known | Small variation | Clear new element | New and important |
| **Soundness** | Conclusions do not follow | Key control or ablation missing | Solid, small holes | Every claim tested, alternatives ruled out |
| **Clarity** | Cannot be followed | Needs effort | Clear | Could be reimplemented from the text |
| **Significance** | No one would use it | Narrow | Useful to the subfield | Changes practice |
| **Reproducibility** | Key details missing | Some guesswork | Setup, seeds and data given | Full: code, choices, statistics |
| **Overall** | Judgment over all five; it is not an average, and it is at most soundness + 1 |

## Decision
- `accept`: overall at least 8 and no major issue.
- `minor`: overall at least 6; writing or analysis issues only.
- `major`: overall 4–5, or a major issue that needs work but can be fixed.
- `reject`: overall 3 or less, or a critical flaw that cannot be fixed within the idea.

## Issue level (this decides the routing, so choose with care)
| Level | Meaning | Example |
|---|---|---|
| `writing` | Text, structure, citation placement | The introduction overclaims |
| `analysis` | Existing results need another computation or reading | Report per-noise-level accuracy from the saved runs |
| `experiment` | New runs are needed | The ablation that isolates the component is missing |
| `idea` | The hypothesis or method is not worth pursuing as it is | Prior work already shows it |
| `literature` | The review missed work that changes the framing or the baseline | A stronger baseline exists in the same group |

Pick the **lowest** level that really fixes the problem: `experiment` costs GPU time, and `idea` restarts the pipeline. But do not downgrade a real flaw to avoid that cost.

## Severity
`critical`: the main conclusion may be wrong. `major`: a claim is unsupported, or a reviewer would likely reject for it. `minor`: an improvement.

## Writing issues
Each issue gives a location (section, table or line), the problem, and a `required_action` that someone can carry out and check. Praise only what is specific. Review the paper as it is, without assuming good intent or bad.

## Checklist
- [ ] Scores match the text · [ ] each issue is actionable · [ ] a stated weakness is also an issue
