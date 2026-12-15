---
name: latex-build
description: pafac stage 4. Templates and the LaTeX build loop. Used by W and R1.
user-invocable: false
---

# LaTeX build

**Purpose:** a compiled `main.pdf`. **When:** step 4W, and as a check in 4R.

## Templates (`state.venue_template`)
| Name | Files | Notes |
|---|---|---|
| `ieeetran_journal` | `templates/latex/ieeetran_journal/` | IEEEtran from the TeX distribution |
| `elsarticle` | `templates/latex/elsarticle/` | elsarticle from the TeX distribution |
| `ieee_access` | `templates/latex/ieee_access/` | Ships its own class and fonts. If `ieeeaccess.cls` is missing there, use `ieeetran_journal` and say so in `note` |

Set up (first write only): copy `.claude/pafac/templates/latex/<name>/.` and `.claude/pafac/templates/latex/sections` into `RUN/04_paper/`. Do not edit class files.

## Build loop
```
bash .claude/pafac/scripts/latex_build.sh RUN/04_paper
```
1. On failure it prints `file:line: error` and the log tail. Fix the **first** error, then build again. At most `paper.max_compile_attempts` attempts; then return `status: blocked` with the error.
2. On success it lists undefined references and citations. Fix those too.
3. An error in generated `numbers.tex` is fixed by running `make_numbers.py` again, not by hand.
4. A missing package: prefer a construct that does not need it. Never install with sudo.
5. Look at the PDF (Read tool) for overfull tables and missing figures.

**Reviewers** use `latex_build.sh RUN/04_paper --check`: it builds in a temporary copy and changes nothing.

## Checklist
- [ ] Exit code 0 · [ ] no undefined references · [ ] pages looked at
