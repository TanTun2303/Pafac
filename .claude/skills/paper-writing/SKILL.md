---
name: paper-writing
description: pafac stage 4. Write and revise the paper with macro-only numbers and verified citations. Used by W.
user-invocable: false
---

# Paper writing

**Purpose:** `04_paper/`, aimed at a Q1/Q2 journal. **When:** step 4W.

## `MODE=write`
1. Set up the template (skill `latex-build`). Copy `01_lit/refs.bib` and the needed figures into `04_paper/` (`figs/`). Generate the numbers: `.venv/bin/python .claude/pafac/scripts/make_numbers.py RUN`.
2. **Outline first** (`04_paper/outline.md`): one line per paragraph, with the claim and its evidence. Then the sections, then the abstract last.
3. Section guidance:
   - **Introduction:** problem, why it matters, the gap (cited), the idea in one paragraph, contributions that the results actually support.
   - **Related work:** grouped by idea; say how ours differs from the nearest prior art.
   - **Method:** notation, then the method, enough to reimplement it.
   - **Experimental setup:** protocol and its source, splits, baseline and how it was re-implemented, choices that deviate, seeds, hardware.
   - **Results:** the main table first, then ablations. Say what each result means, the negative ones too.
   - **Discussion:** limitations, threats to validity. **Conclusion:** no new claims.

## Hard rules
- **Numbers only through `\Num…` macros.** Main results come from the test set (`\NumMethodPrimaryMean`); validation values are `\NumVal…`. Never type a result or edit `numbers.tex`. A setup constant in a checked section (batch size, noise level) may be typed with a trailing `% audit-ok: <reason>`. Never use that for a result. A derived value (a difference) is `\NumVs<Config><Metric>Effect`.
- **Cite only keys in `refs.bib`**, and only for what the evidence says.
- **Mandatory:** an AI-use disclosure; a reproducibility statement (seeds, hardware, GPU-h, **number of test evaluations**, with the reason if more than one); a table with the paper-reported **and** the re-run baseline; confidence intervals and Holm-adjusted tests in the appendix.
- Claims match the strength of the evidence: "significantly" only with an adjusted p below 0.05. No "state of the art" from one dataset.
- Author names, affiliations and funding stay as placeholders, and you list them in `note`.

## `MODE=revise`
1. Read the latest `review/cycle_<c>/round_<n>/meta.json`.
2. In `response_to_reviewers.md`, answer **every issue id** under a heading for the cycle and round: what changed and where, or why not. Keep earlier rounds.
3. After a re-experiment, run `make_numbers.py` again, copy the new figures, and check every sentence that interprets a number.
4. An issue that writing cannot fix is said to be open. Do not write around it.

## Before finishing
`number_audit.py RUN`, `cite_audit.py RUN`, then `latex_build.sh RUN/04_paper` as the last action (the PDF must be newer than every `.tex`).

## Checklist
- [ ] Both audits pass · [ ] the PDF builds · [ ] all mandatory parts present · [ ] no TODO or template words left except author data
