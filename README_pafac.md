# pafac v1-test: user guide

A research pipeline that runs inside Claude Code. You give keywords and, if you have them, papers and requirements. Nine subagents do the literature review, debate ideas, run experiments, then write and review a paper. You decide at two points.

```
literature (L1, L2) -> idea debate (I1, I2, I3) -> G2: you pick an idea and confirm the task
  -> experiments on validation data (E) -> G3: you decide -> test set, once -> paper (W) with 3 review rounds (R2, R1)
```

Architecture: `pafac.v1-test_architecture.md`. Full specification: `build-pafac-v1-test.md`. Build record: `BUILD_LOG.md`.

## Models
| Agents | Model |
|---|---|
| I2 (idea critic), R1 (lead reviewer) | Fable 5.2 (`claude-fable-5-2`) |
| L1, L2, I1, I3, E, W, R2 | Opus 5.5 (`claude-opus-5-5`) |

To change: edit `models` in `.claude/pafac/config.yaml`, run `.venv/bin/python .claude/pafac/scripts/sync_models.py`, and restart Claude Code. The orchestrator uses whatever model your session uses.

## Install from a clone
```
git clone https://github.com/TanTun2303/Pafac
python3 Pafac/install_pafac.py /path/to/your/workspace
cd /path/to/your/workspace && claude
```
The installer copies pafac into the workspace and creates its `.venv` (about 640 MB). Run it again to update.

**IEEE Access template:** its class, fonts and logos are copyrighted and not in this repository. Download the LaTeX template from IEEE and put its files in `.claude/pafac/templates/latex/ieee_access/` (keep the `main.tex` that is there) before installing. Without them, the writer uses `ieeetran_journal`.

**Status:** test version. The unit tests pass, but no run has finished end to end yet (see `BUILD_LOG.md`).

## Before the first run
1. Open Claude Code **in this folder**. Agent files load at start, so restart it after changing one.
2. In `.claude/pafac/config.yaml`, set `lit.openalex_mailto` to your email. OpenAlex then gives you faster, more reliable access. While the placeholder is there, no address is sent.
3. Optional: `export S2_API_KEY=...` for Semantic Scholar. Without a key it is often rate limited, and the search goes on with the other sources.
4. Optional: venue rankings, see `.claude/pafac/data/README.md` (`sjr.csv`, `core.csv`). Without them, tiers come from an OpenAlex proxy.

## Inputs (all optional, but keywords must come from the command or from `requirements.md`)
| File or folder | Use |
|---|---|
| `papers/*.pdf` | Seed papers. They become the basis, and the source of evaluation protocols. Without them, the top 5 from the last 3 years are selected |
| `requirements.md` | Your constraints and reminders. **Every agent reads it** |
| `dataset/` | Your data (linked, not copied) |
| `env/` | `environment.yml`, `requirements.txt`, `Dockerfile` or `setup.md` |

Example `requirements.md`:
```
Keywords: ROS2 intrusion detection, flow features, few-shot

Topic: ...
Constraints: ...
```
Without a `Keywords:` line, keywords are derived from the topic you describe.

They are looked for in the project root, or in the folder given with `--inputs <dir>`.

## Commands
| Command | Effect |
|---|---|
| `/pafac start` | New run. Keywords come from `requirements.md` |
| `/pafac start <keywords> [--inputs <dir>]` | New run with these keywords (they win over the file) |
| `/pafac resume [<slug>]` | Continue (latest run by default), also after closing the session |
| `/pafac status [<slug>]` | Where it is, GPU-h used, open issues |
| `/pafac stage <step> [<slug>]` | Run one step again. It overwrites that step's outputs |

Long experiments run in a detached process, so they go on if you close the session. `/pafac resume` picks them up.

Dry run on toy data (CPU, offline literature):
```
PAFAC_DRYRUN=1 PAFAC_FIXTURES=$PWD/examples/toy/fixtures claude
/pafac start "digits noise robustness" --inputs examples/toy/inputs --dry-run --auto-gates
```

## Your decisions
- **G2:** pick an idea, then confirm the task: protocol, baseline, metrics, budget, success criterion. It is then frozen. Any later change is a new version that you confirm again.
- **G3:** write the paper, run more experiments (validation only), try another idea, or stop. **The test set is evaluated only after you choose "Write paper".** Each further evaluation, possible only after a review loop-back, is counted and disclosed in the paper.

## Outputs (`runs/<slug>/`)
| File | Content |
|---|---|
| `01_lit/literature_review.md` | Findings, gaps and problems, each with evidence |
| `02_ideas/ideas_ranked.md`, `debate_log.md` | Ranked ideas, the arguments |
| `03_exp/report.md`, `results.json`, `results_test.json` | Experiments |
| `04_paper/main.pdf`, `response_to_reviewers.md` | The paper |
| `review/review_history.md`, `scorecard.json`, `venue.md` | All reviews, scores, venue ideas |
| `FINAL_REPORT.md` | Summary, with the issues still open |
| `decisions.log` | Every decision, with the time |

## Main config keys (`.claude/pafac/config.yaml`)
| Key | Default | Meaning |
|---|---|---|
| `report_language` | `en` | `vi` for reports in Vietnamese |
| `budget.gpu_hours_per_idea` / `gpu_hours_run_cap` | 24 / 48 | Checked before every launch. A run copies them at start |
| `experiment.seeds` | 3 | |
| `lit.window_years` / `auto_top_k` / `min_verified_papers` | 3 / 5 / 15 | |
| `debate.time_cap_min` / `stable_rounds` / `max_rounds` / `top_k` | 60 / 2 / 10 / 5 | |
| `loops.max_idea_changes` / `max_reexperiments` | 1 / 2 | |
| `review.rounds` | 3 | Starts again after a loop-back |

## Known limitations
- **The guard prevents accidents and leaves an audit trail. It is not a security boundary** against a deliberately adversarial agent. It checks paths and command text. A script that opens `sealed/` by itself is not caught, and if the test data can be rebuilt from a public dataset, only the instructions forbid that. R1 checks for it in the code audit.
- The guard also applies to you when you work through Claude Code in this folder, e.g. `rm -rf runs/<slug>` is blocked. Run it yourself in a terminal.
- With 3 seeds, significance tests have little power, and a bootstrap over 3 values is unreliable. Raise `experiment.seeds` if the budget allows.
- The internal review is not peer review. Venue suggestions are only about scope. Read the paper, the code and the citations before you submit anything, and check your venue's rules on AI use.
- Papers without an open-access PDF are known only by their abstract. Put important ones in `papers/`.
- Author names, affiliations and funding in the paper are placeholders.

## Switching to v1-dev later
Install Codex CLI, then replace the calls to `pafac-idea-critic` and `pafac-reviewer-lead` in `.claude/skills/pafac/SKILL.md` with `codex exec` steps that get the same prompt (agent file + skills) and write the same files. Schemas, scripts and the other agents stay as they are.

## Tests
`PYTHONPATH= .venv/bin/python -m pytest .claude/pafac/tests -q` (the empty `PYTHONPATH` keeps ROS packages out).
