# Build log: pafac v1-test

## P0 Preflight (2026-12-15)
- Claude Code 2.1.347, Python 3.12.3, git 2.43, RTX 3080 Ti 12 GB, latexmk/pdflatex/bibtex (MiKTeX) with IEEEtran + elsarticle, 746 GB free.
- `.venv` created with all dependencies (plus matplotlib). `.gitignore`: `runs/`, `.venv/`.

## P1 Core
- Config, loader, state, validate, log_decision, 14 schemas with one valid and one invalid fixture each. Tests pass (22).

## P2 Shared scripts
- All scripts from the spec, plus small helpers: `run_test_checks.py` (logic of `pafac_run_test.sh`), `launch_queue.py`, `archive.py`, `sync_models.py`, `common.py`. Tests pass (58 total).

## P3 Literature scripts
- All scripts, `lit_common.py`, fixtures from `examples/toy/make_fixtures.py` (fictional papers). Tests pass (67 total).

## P4-P7 Templates, skills, agents, orchestrator, guard
- 25 skills, 9 agents, 3 LaTeX templates (all compile), guard hook. Tests pass (160 total).

## P8 Dry runs: not finished
- Dry run A (toy data, offline literature, auto gates) went through one re-experiment loop and a second, disclosed test evaluation, then stopped in `4R`: the machine lost power. It never reached `DONE`.
- Dry run B (forced re-experiment loop): not run.
- Live literature APIs and `/pafac start` without keywords were used in a real workspace, which has not got past `1L` yet (same power problem).

## P9 Docs and installer
- `README_pafac.md`, `install_pafac.py`. Installer tested on a scratch folder: name clash refused, install, update keeps the edited config.
- Keywords can come from `requirements.md`. Tests pass (167 total).

## Deviations from the spec
- Statistics: paired t-test by default; Wilcoxon only if Shapiro rejects normality and n >= 6. With fewer than 6 pairs Wilcoxon cannot reach p < 0.05.
- Debate is "stable" when the top-k set is equal over `stable_rounds` + 1 consecutive entries.
- Idea ids have a range per agent: I1 101-199, I2 201-299, I3 301-399.
- The task lock is one `task_v<n>.sha256` covering the .md and the .json.
- `seal_test.py` refuses sources outside the run unless `--copy-external` is given.
- A crashed test evaluation without an output file is not counted. Any output counts.
- The number audit also covers the abstract, with a `% audit-ok: <reason>` whitelist.
- The guard also limits each agent's write scope, stops agents from running the test wrapper, and blocks recursive rm/mv/chmod on a run directory.
- Keywords are optional on the command line.
