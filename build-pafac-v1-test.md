---
description: Build the complete /pafac (v1-test) multi-agent research pipeline in this repository
---

# Build /pafac — version v1-test (Claude Code only)

> **Ghi chú cho người dùng (Tung):** Đặt file này ở thư mục gốc của project rồi mở Claude Code, gõ:
> `Read build-pafac-v1-test.md and build everything it specifies.`
> Hoặc chép file vào `.claude/commands/` rồi chạy `/build-pafac-v1-test`.
> Phần dưới viết bằng tiếng Anh để Claude Code làm theo chính xác nhất.

You are building a complete, working research pipeline called **pafac**, version **v1-test**, inside this repository. Everything runs in Claude Code: one orchestrator skill in the main session and 9 subagents. There is no external agent (no Codex) in this version.

Read this whole file before writing anything. It is the single source of truth. Where it says "must", treat it as an acceptance criterion.

---

## 0. Rules for you, the builder

1. **Build in the phases of §12, in order.** After each phase, run that phase's tests. Fix failures before moving on. Append a short entry to `BUILD_LOG.md` for each phase: what you built, test results, and deviations.
2. **The architecture decisions in §1 are locked.** Do not redesign them. If a Claude Code feature named here does not exist in the installed version, use the nearest supported mechanism. Record it under `## Deviations` in `BUILD_LOG.md` and continue.
3. **Ask the user (AskUserQuestion) only when:**
   - installing a system package needs sudo, or a LaTeX / CUDA component is missing;
   - something in this file is contradictory and the choice changes the architecture.

   Otherwise, decide and log the decision.
4. **Python 3.10+.** Python dependencies: `requests`, `pyyaml`, `jsonschema`, `pymupdf`, `numpy`, `scipy`, `scikit-learn`, `bibtexparser`, `rapidfuzz`, `pytest`. Install them into a project venv at `.venv/` unless the user's `env/` says otherwise.
5. **Network:** only for package installs and the optional live API smoke tests in §11. Never commit secrets. The Semantic Scholar key is read from env `S2_API_KEY` (optional). OpenAlex uses the `mailto` from config.
6. **Prompts, skills and code are written in English.** Human-facing reports follow `report_language` in config (default `en`; `vi` = Vietnamese).
7. **Never kill processes the pipeline did not start.**

---

## 1. Locked architecture decisions

### Agents and models
- **9 subagents:**
  - Stage 1: L1 Reader, L2 Analyst
  - Stage 2: I1 Proposer, I2 Critic, I3 Impact
  - Stage 3: E Experimenter
  - Stage 4: W Writer, R1 Lead reviewer, R2 Reviewer
- **Models:** I2 and R1 use `model: claude-fable-5-2` (Fable 5.2), so the critics run on a different model than the producers. All other agents use `model: claude-opus-5-5` (Opus 5.5). Both are configurable in config.
- **The orchestrator is the main session**, running skill `pafac`. It calls subagents with the Agent tool, runs scripts, validates every output against JSON Schemas, keeps `state.json`, and owns every human gate. Subagents cannot ask the user.

### Gates
- **Exactly 2 human gates:**
  - **G2:** pick an idea, then confirm `task.md`.
  - **G3:** after results: write paper (pick venue) / more experiments / other idea / stop.
- **Stage 1 does not stop.** It flows straight into Stage 2.

### Inputs
| Input | Required | Notes |
|---|---|---|
| keywords | yes | command argument, or the Keywords line / section of `requirements.md` |
| `papers/` | no | seed PDFs |
| `requirements.md` | no | extra requirements / reminders; **every agent reads it** |
| `dataset/` | no | |
| `env/` | no | environment.yml / requirements.txt / Dockerfile / setup.md |

### Literature
- **If seed papers exist**, they are the basis, and they are the source of evaluation protocols.
- **If not**, auto-select:
  - papers from the last **3 years** only;
  - venue tier: journals by SJR (Q1 first), conferences by CORE (A*/A);
  - rank by **citations per year**, not total citations;
  - take the top **5** to extract protocols, and tag them `auto_selected`.

### Stage 1 quality check (automatic, not a gate)
- At least `min_verified_papers` verified papers.
- Every Finding / Gap / Problem has at least one evidence id that resolves.
- If the check fails, L1 searches more **once**, then the pipeline continues regardless, with the failure recorded.

### Stage 1 outputs
- `literature_review.md` with Findings, Research gaps, New problems, and Problems we discovered ourselves. Every item carries evidence and an explanation of why the evidence supports it.
- `domain_pack.md`, built by L2 from the literature. Every agent after Stage 1 reads it.

### Debate (Stage 2)
- I1, I2 and I3 debate in rounds through a shared log: propose, merge, attack, defend, and all score every active idea each round.
- I2 must attack every top idea for feasibility and prior art.
- **Stop when** wall-clock time reaches 60 min, **or** the top-k list is unchanged for 2 consecutive rounds, **or** `max_rounds` is reached.
- **Output:** `ideas_ranked.md` (top ideas, scores, arguments for and against, proposed protocol, GPU-h estimate). Then G2.

### Evaluation rules
- **Protocol choice:** use the protocol of the paper with the **strongest reported baseline**, comparing only within the same (dataset, split, metric) group. Public code is **not** required. The user approves the choice at G2.
- **The comparison numbers are the pipeline's own re-run of the baseline** (same harness, same seeds). Paper-reported numbers are used only to choose the baseline and are shown side by side for transparency. No deviation warnings.
- **Harness validation:** metric unit tests on synthetic data with known answers, standard library implementations (sklearn etc.), and the dataset's official evaluation script when it exists. Then the harness is hash-locked.
- **Sealed test:** each protocol declares what is held out (test split, unused attack scenarios, held-out prompts…). Test evaluation happens **only after G3**, when the user chooses "write paper", via a one-shot wrapper. Each additional test evaluation, allowed only after a review-driven loop-back (re-experiment or idea change), is counted and must be disclosed in the paper.
- **Statistics:** follow the field's convention (from `domain_pack.md`), with at least mean ± std over 3 seeds. Bootstrap 95% CI and Holm-adjusted tests go in the report and the paper's appendix.

### Experiment rules
- E picks the configuration that fits the hardware itself.
- Every choice and every deviation from `task.md` is logged in the report section **"Choices and rationale"**.
- A deviation that changes the hypothesis means E must not launch. I2 writes a new task draft, and the user confirms it at G2 as the next task version.

### Paper and review
- **Writer:** writes outline → sections → abstract. Numbers only through macros in `numbers.tex`, which is generated from results. Cites only verified keys. Always includes an AI-use disclosure statement.
- **Each review round:**
  1. R2 reviews independently.
  2. R1 runs the number and citation audits, audits the experiment code, merges R2's review, scores the rubric, and classifies every issue.
- **Rubric:** 1–10 for novelty, soundness, clarity, significance, reproducibility and overall, plus a decision: accept / minor / major / reject.
- **3 rounds** per review cycle.
- **Issue routing:**

| Issue level | Routing | Limit |
|---|---|---|
| writing / analysis | W revises, next round | — |
| experiment | back to E | **max 2 times per run** |
| idea / literature | redo from Stage 1, through G2 again | **max 1 time per run** |

- After any loop-back, review **restarts at round 1 of 3**.
- If the loop budget is exhausted, finish and list the open issues.

### Global rules
- `task.md` is frozen after G2. Changing it requires a new version (`task_v<n+1>.md`) with the reason in `decisions.log`.
- A GPU-hour cap per idea (critic feasibility) and a cap for the whole run, enforced before every launch.

---

## 2. Target tree (build all of it)

```
.claude/
  settings.json                  # hooks (§9); keep any existing settings, merge don't overwrite
  agents/
    pafac-lit-reader.md          # L1
    pafac-lit-analyst.md         # L2
    pafac-ideator.md             # I1
    pafac-idea-critic.md         # I2 (Fable 5.2)
    pafac-idea-impact.md         # I3
    pafac-experimenter.md        # E
    pafac-writer.md              # W
    pafac-reviewer-lead.md       # R1 (Fable 5.2)
    pafac-reviewer.md            # R2
  skills/
    pafac/SKILL.md               # orchestrator (§8)
    pafac-contract/SKILL.md
    evidence-citation/SKILL.md
    lit-search/SKILL.md
    pdf-extract/SKILL.md
    lit-synthesis/SKILL.md
    ref-verify/SKILL.md
    eval-protocol-extract/SKILL.md
    domain-pack/SKILL.md
    lit-quality-check/SKILL.md
    debate-protocol/SKILL.md
    idea-rubric/SKILL.md
    novelty-check/SKILL.md
    compute-estimate/SKILL.md
    task-spec/SKILL.md
    env-setup/SKILL.md
    baseline-reimpl/SKILL.md
    eval-harness/SKILL.md
    experiment-runner/SKILL.md
    stats-report/SKILL.md
    paper-writing/SKILL.md
    latex-build/SKILL.md
    review-rubric/SKILL.md
    number-audit/SKILL.md
    venue-match/SKILL.md
  pafac/
    config.yaml
    config.dryrun.yaml
    schemas/*.schema.json        # §4.4
    scripts/*.py, *.sh           # §6
    templates/                   # report, literature_review, ideas_ranked, task, latex
    data/README.md               # how to add sjr.csv / core.csv (optional)
    tests/                       # pytest for every script + hook
examples/toy/                    # dry-run inputs + fixtures (§11)
runs/                            # created at run time, gitignored
README_pafac.md                  # user guide (§12, phase 9)
BUILD_LOG.md
```

Every skill script lives in `.claude/pafac/scripts/`. Each SKILL.md references its scripts by path, so skills share one implementation. Skill and agent names: lowercase, digits and hyphens only.

---

## 3. Configuration — `.claude/pafac/config.yaml`

```yaml
version: v1-test
report_language: en            # en | vi
hardware:
  gpu: "NVIDIA RTX 3080 Ti"
  vram_gb: 12
  allow_cpu_fallback: true
budget:
  gpu_hours_per_idea: 24
  gpu_hours_run_cap: 48        # whole run incl. all loops (user may change)
experiment:
  seeds: 3
  failed_run_retries: 1
lit:
  window_years: 3
  auto_top_k: 5
  min_verified_papers: 15
  max_extra_search_rounds: 1
  sources: [openalex, arxiv, semantic_scholar]
  openalex_mailto: "set-your-email@example.com"
debate:
  time_cap_min: 60
  stable_rounds: 2
  max_rounds: 10
  top_k: 5
  score_weights: {feasibility: 0.34, novelty: 0.33, significance: 0.33}
loops:
  max_idea_changes: 1
  max_reexperiments: 2
review:
  rounds: 3
  restart_after_loop: true
models:
  producer: claude-opus-5-5   # Opus 5.5
  critic: claude-fable-5-2    # Fable 5.2; I2 and R1
paper:
  templates: [ieee_access, ieeetran_journal, elsarticle]
  max_compile_attempts: 5
```

`config.dryrun.yaml` overrides for the dry run:
- `debate.time_cap_min: 4`, `debate.max_rounds: 2`
- `review.rounds: 1`
- `lit.min_verified_papers: 3`
- `budget.gpu_hours_per_idea: 0.2`, `budget.gpu_hours_run_cap: 0.5`
- `hardware.gpu: none`

Every script reads config through one loader, `scripts/config.py`, which merges the dry-run file when `PAFAC_DRYRUN=1`.

---

## 4. Run layout, state and contracts

### 4.1 Run directory
```
runs/<slug>/
  00_input.md                # keywords, inputs found, config snapshot
  state.json  decisions.log  gpu_hours.tsv
  inputs/  papers/  requirements.md  dataset/  env/   # copied or symlinked
  gates/                     # gate records written only by scripts/gate.py
  01_lit/   pdfs/  extracted/  papers.jsonl  evidence.jsonl  refs.bib  refs_rejected.md
            literature_review.md  eval_protocols.json  domain_pack.md  quality.json  search_log.md
  02_ideas/ debate/round_XX_<agent>.md  debate/round_XX_<agent>.json
            debate_log.md  ideas_state.json  ideas_ranked.md
  03_exp/   task_draft.md  task_draft.json  task_v<n>.md  task_v<n>.json  task_v<n>.sha256
            setup.json  code/  logs/  results.json  results_test.json  report.md  figs/
  sealed/                    # held-out data; only the test wrapper may read it
  04_paper/ sections/  main.tex  numbers.tex  refs.bib  main.pdf  response_to_reviewers.md
  review/   cycle_<c>/round_<n>/  r2.md  r2.json  r1.json  meta.json
            scorecard.json  venue.md  review_history.md
  FINAL_REPORT.md
```

`<slug>` = `YYYYMMDD-HHMM-<first 3 keywords, kebab>`.

### 4.2 `state.json`
```json
{
  "version": "v1-test", "slug": "...", "created": "ISO8601", "keywords": "...",
  "dryrun": false,
  "next": "S0",
  "history": [{"step": "1L", "status": "ok|retry|failed", "ts": "...", "outputs": ["..."], "note": ""}],
  "counters": {"lit_extra_search": 0, "debate_round": 0, "idea_changes": 0,
               "reexperiments": 0, "review_cycle": 1, "review_round": 0, "test_evaluations": 0},
  "budget": {"gpu_hours_used": 0.0, "per_idea": 24, "run_cap": 48},
  "debate": {"started_at": null, "top_history": []},
  "selected_idea": null, "task_version": 0, "venue_template": null,
  "queue": {"pid": null, "start_time": null, "status": null},
  "open_issues": []
}
```
Only `scripts/state.py` writes this file. It writes atomically (write to a temp file, then rename).

### 4.3 Step ids and contracts
The orchestrator follows this table. After each step it runs `validate.py` on the required outputs. A missing or invalid output gets **one retry** of the same step, with the validation errors fed back. A second failure stops the pipeline and reports to the user.

| Step | Actor | Required outputs (validated) | Next |
|---|---|---|---|
| `S0` setup | orchestrator | run dir, `00_input.md`, `state.json` | `1L` |
| `1L` search + read | L1 | `papers.jsonl`, `evidence.jsonl`, `extracted/`, `search_log.md` | `1A` |
| `1A` analyze | L2 | `literature_review.md`, `eval_protocols.json`, `domain_pack.md`, `refs.bib`, `refs_rejected.md` | `1Q` |
| `1Q` quality | script `lit_quality.py` | `quality.json` | fail and `lit_extra_search < max` → `1L` (MODE=extend), else `2I` |
| `2I` debate round 0 | I1, I2, I3 in parallel | `round_00_<agent>.md/.json` | `2R` |
| `2R` debate round r | I1, I2, I3 in parallel, then `debate.py aggregate` | `round_r_<agent>.md/.json`, `ideas_state.json` | `debate.py should-stop` → `2R` or `2C` |
| `2C` compile | I3 (MODE=compile) | `ideas_ranked.md` | `G2` |
| `G2` pick idea | orchestrator gate | `gates/G2_pick.json` | `2T` |
| `2T` task spec | I2 (MODE=taskspec) | `task_draft.md`, `task_draft.json` | `G2C` |
| `G2C` confirm task | orchestrator gate, then `hash_lock.py` | `task_v<n>.md/.json/.sha256` | `3S` |
| `3S` setup + launch | E (MODE=setup or MODE=extend) | `setup.json` (`launched` / `not_launched`) | launched → `3W`; `not_launched` with `changes_hypothesis` → `2T` (new draft); budget block → `G3` |
| `3W` wait | orchestrator + `queue_status.py` | `logs/QUEUE_DONE` or failures handled | `3A` |
| `3A` analyze | E (MODE=analyze) | `results.json`, `report.md`, `figs/` | `G3` |
| `G3` decide | orchestrator gate | `gates/G3_<choice>.json` | write → `3T`; more → `3S` (MODE=extend); other → `G2`; stop → `DONE` |
| `3T` test once | script `pafac_run_test.sh` | `results_test.json` | `4W` |
| `4W` write / revise | W | `main.tex`, `numbers.tex`, `main.pdf` (compiled) | `4R` |
| `4R` review round | R2, then R1 | `r2.md`, `r2.json`, `r1.json`, `meta.json` | `4D` |
| `4D` decide | orchestrator, `review_route.py` | updated state | see §8.6 |
| `DONE` | orchestrator | `FINAL_REPORT.md`, `scorecard.json`, `venue.md`, `review_history.md` | — |

### 4.4 JSON Schemas (`.claude/pafac/schemas/`, draft 2020-12)

Write a schema and at least one valid and one invalid fixture for each of these:
- `state`
- `paper` (one `papers.jsonl` line):
  - identity: `key, title, authors[], year, venue, venue_type (journal|conference|preprint)`
  - ids and counts: `doi?, arxiv_id?, openalex_id?, citations, cites_per_year`
  - rank: `rank_source (sjr|core|proxy|none), rank_tier`
  - selection: `seed:bool, auto_selected:bool, pdf_path?, oa:bool`
- `evidence` (one `evidence.jsonl` line):
  - `id ("E\d+"), paper_key`
  - `location{page?, section?, table?, figure?}`
  - `kind (quote|number|table|figure|claim)`
  - `content (≤ 60 words), note?`
- `eval_protocols`: array of objects with:
  - `id ("P-\d+"), source_paper_key, location, task`
  - `dataset{name, version?, source_url?}`
  - `split{type (fixed|cv|scenario_holdout|prompt_holdout|other), details}`
  - `sealed_part`
  - `metrics[{name, definition, averaging?, threshold?, higher_is_better}]`
  - `primary_metric`
  - `reported_baselines[{method, value, metric, conditions, location}]`
  - `runs_or_seeds?, gaps[]`
- `quality`: `pass:bool, verified_papers:int, items_checked:int, items_missing_evidence[], reasons[]`
- `idea`:
  - `id ("IDEA-\d+"), title, parents[]`
  - links: `links{gaps[], problems[], findings[]}`
  - core: `hypothesis, method_sketch, novelty_claim, nearest_prior_art[{key, difference}], expected_contribution`
  - evaluation: `protocol_id, datasets[], baselines[], metrics[]`
  - feasibility: `compute{vram_gb, gpu_hours}, risks[], kill_criteria[]`
  - `status (active|merged|withdrawn)`
- `debate_turn`:
  - `agent, round`
  - `new_ideas[idea], merges[{from[], into}], withdrawals[]`
  - `scores[{idea_id, feasibility 1-10, novelty 1-10, significance 1-10, rationale}]`
  - `attacks[{idea_id, point}]`
- `ideas_state`: `round, ideas[idea + aggregate{feasibility, novelty, significance, composite, n_scores}], top_k[]`
- `task`:
  - `version, idea_id, hypothesis`
  - `protocol{id, why_strongest, alternative_id}`
  - `dataset, split, sealed_part`
  - `baseline{name, source_key, reported_value, has_public_code:bool}`
  - `method, ablations[], metrics{primary, secondary[]}, seeds`
  - `budget{gpu_hours_per_idea}, success_criterion`
- `setup`:
  - `status (launched|not_launched), reason?, pid?, start_time?, queue_runs[]`
  - `env{python, torch?, cuda?, gpu?}`
  - `choices[{what, options, chosen, rationale, deviates_from_task:bool, changes_hypothesis:bool}]`
  - `pilot{measured_minutes, projected_gpu_hours}`
  - `harness{path, sha256, tests_passed:bool, official_script_checked:bool|null}`
- `results`:
  - `split (val|test), configs[]`
  - `per_seed{config:{seed:{metric:value}}}`
  - `summary{config:{metric:{mean, std, ci95_low, ci95_high, n}}}`
  - `tests[{metric, comparison, p_raw, p_holm, effect}]`
  - `paper_reported{metric:value}?`
- `review_r2`: `scores{...}, strengths[], weaknesses[], questions[]`
- `review_meta` (R1 merged):
  - `cycle, round`
  - `scores{novelty, soundness, clarity, significance, reproducibility, overall}`
  - `decision (accept|minor|major|reject)`
  - `issues[{id, level (writing|analysis|experiment|idea|literature), severity (minor|major|critical), location, description, required_action, source (r1|r2|audit)}]`
  - `audits{numbers:{pass, mismatches[]}, citations:{pass, unknown_keys[]}, code:{findings[]}}`
  - `venue_suggestions[{venue, type (journal|conference), tier?, fit_reason}]`
- `scorecard`: final scores per cycle and round, final decision, `test_evaluations`, `gpu_hours_used`

---

## 5. Shared conventions every agent follows (skill `pafac-contract`)

1. **Read first, every time:**
   - `runs/<slug>/inputs/requirements.md` (if present);
   - `01_lit/domain_pack.md` (once it exists);
   - `state.json`;
   - the SKILL.md files listed in your agent file.
2. **The call message names your run and mode:** `RUN=runs/<slug> MODE=<mode>` plus step-specific context. Write only the outputs the contract lists for your step, at those paths. End your reply with a JSON line `{"outputs": [...], "status": "ok|blocked", "note": "..."}`.
3. **Never touch:**
   - `sealed/` and `gates/`;
   - any `task_v*.md` or `*.sha256`;
   - another agent's round files.
4. **Evidence:** every factual claim about prior work cites an evidence id `E<n>` that exists in `evidence.jsonl`, or a refs.bib key. Never invent citations, numbers or quotes. If you cannot find support, say so explicitly.
5. **Language:** write human-facing files in `report_language`; keep JSON keys in English.
6. **Decisions:** log any non-trivial decision by appending to `decisions.log` through `scripts/log_decision.py "<agent>" "<text>"`.

---

## 6. Scripts (`.claude/pafac/scripts/`) — each with a CLI, `--help`, and pytest tests

| Script | Behavior |
|---|---|
| `config.py` | Load and merge config (+ dry-run). |
| `state.py` | `init <slug> --keywords ... --inputs <dir>` · `get [key]` · `set-next <step>` · `history <step> <status> [--outputs ...]` · `inc <counter>` · `add-gpu <hours>` · `show`. Atomic writes; validates against the schema on every write. |
| `validate.py` | `validate.py <schema> <file>` (handles `.jsonl` line by line). Plus `validate.py step <step> RUN`, which checks every required output for that step from the §4.3 table. Exit code 1 with readable errors. |
| `log_decision.py` | Appends a timestamped line to `decisions.log`. |
| `lit_search.py` | Queries OpenAlex (works API: `from_publication_date` = now − window_years; `per-page`; polite `mailto`), arXiv API, and Semantic Scholar Graph API (optional key). Normalizes to `paper` records. Dedups by DOI → arXiv id → normalized title (rapidfuzz ≥ 95). Computes `cites_per_year = citations / max(1, (today − pub_date) in years)` with a floor of 0.5 years. Writes `papers.jsonl` and appends queries and counts to `search_log.md`. `--extend --focus "<text>"` adds results without duplicates. Honors `PAFAC_FIXTURES=<dir>` (reads canned API responses; used in tests and the dry run). |
| `rank_venue.py` | Tiers venues. Uses `.claude/pafac/data/sjr.csv` (SCImago export) and `core.csv` (CORE portal export) if present: match by ISSN, then normalized title or acronym. Otherwise uses a proxy from OpenAlex source stats (`2yr_mean_citedness`, `h_index`) with `rank_source: proxy`. Tiers: `T1` (SJR Q1 / CORE A*–A), `T2`, `T3`, `unknown`. |
| `select_papers.py` | If there are no seed PDFs: choose the top `auto_top_k` by (tier, then `cites_per_year`) and set `auto_selected`. Download open-access PDFs (OpenAlex `best_oa_location`, arXiv) into `01_lit/pdfs/`. If there is no OA PDF, keep it abstract-only and flag it. |
| `pdf_extract.py` | PyMuPDF → `extracted/<key>.json` with per-page text and best-effort tables (`page.find_tables()`), so evidence can cite page and table. |
| `ref_verify.py` | For every bib entry or paper: DOI → Crossref or OpenAlex, title similarity ≥ 0.90; arXiv id → arXiv API; else OpenAlex title search. Writes the verified `refs.bib` and `refs_rejected.md` (with the reason). Honors `PAFAC_FIXTURES`. |
| `lit_quality.py` | Parses `literature_review.md`. Each item heading `### F<n> — …` / `G<n>` / `N<n>` / `P<n>` must have `**Evidence:** E..` (ids exist in `evidence.jsonl`; their paper keys exist in `refs.bib`), `**Explanation:**`, and `**Confidence:** high/medium/low`. Counts verified papers. Writes `quality.json`. |
| `debate.py` | `register RUN <turn.json>` (adds new ideas, applies merges and withdrawals) · `aggregate RUN <round>` (mean scores per idea from all agents' scores for that round; weighted composite; `top_k`; append to `state.debate.top_history`) · `should-stop RUN` (prints `stop:<reason>` or `continue`, based on the elapsed time since `debate.started_at`, the stability of the top_k set over `stable_rounds` consecutive rounds, and `max_rounds`) · `concat RUN` (rebuild `debate_log.md` in round order). |
| `gate.py` | `record RUN <gate> <json>`: writes `gates/<gate>_*.json`. The only writer of `gates/`. |
| `hash_lock.py` | `lock <file>` (writes `<file>.sha256` and sets the file read-only) · `verify <file>`. |
| `seal_test.py` | `seal RUN --src <paths...> --protocol <id>`: moves the held-out data into `runs/<slug>/sealed/`, writes `sealed/MANIFEST.json` with sha256 of each file, and sets permissions to read-only. |
| `pafac_run_test.sh` | `pafac_run_test.sh RUN` (the only way to touch `sealed/`). **Refuses unless:** (a) `gates/G3_write.json` exists, newer than the latest results.json; (b) the harness sha256 verifies; (c) `test_evaluations < 1 + reexperiments + idea_changes`. Then runs `03_exp/code/eval_test.py --sealed runs/<slug>/sealed --out 03_exp/results_test.json`, validates the output, increments `test_evaluations`, and appends to `logs/TEST_EVALUATED`. |
| `gpu_ledger.py` | `add RUN --run-name --hours --device` · `total RUN` · `check RUN --projected <h>` (exit 1 if used + projected > `run_cap`, or projected > `per_idea`). On CPU-only machines it counts device-hours the same way. |
| `queue_status.py` | `RUN`: reads `setup.json`. Checks the pid is alive **and** that its start time matches `/proc/<pid>/stat` (guards against pid reuse). Lists `logs/QUEUE_DONE` and `logs/FAILED_<run>`. Prints JSON `{alive, done, failed[], finished[]}`. |
| `stats.py` | Per-seed results → summary (mean, std, bootstrap 95% CI with 10 000 resamples and a fixed RNG seed), paired tests of method vs baseline per metric (paired t-test, or Wilcoxon if n is small or non-normal; record which), Holm adjustment. Writes the `results` schema. |
| `make_numbers.py` | `results.json` + `results_test.json` → `numbers.tex` with macros like `\NumMethodPrimaryMean`, `\NumBaselinePrimaryStd`, and paper-reported values (`\NumBaselineReported`). Names: CamelCase, letters only. |
| `number_audit.py` | Scans `04_paper/**/*.tex`. (a) Every `\Num…` macro used exists in `numbers.tex`. (b) Every numeric literal in result-bearing environments (tables, `\section{Results}` / `Experiments` text) that is not a macro, a year, a citation, or a figure/table index is reported as a mismatch. Output JSON for R1. |
| `cite_audit.py` | Every `\cite*{}` key exists in the verified `refs.bib`. Lists unknown keys. |
| `latex_build.sh` | `latexmk -pdf` with bibtex. Returns the log tail on failure. |
| `review_route.py` | `RUN`: reads the latest `meta.json` and the counters. Prints the routing decision JSON per §8.6. |
| `final_report.py` | Assembles `FINAL_REPORT.md`, `scorecard.json`, `review_history.md`. |

---

## 7. Agents (`.claude/agents/`)

Every agent file has frontmatter with `name`, `description` (when the orchestrator should use it), `tools`, `model`, and the skills to load.
- **Loading skills:** if your Claude Code version supports a `skills:` field in subagent frontmatter, use it. Otherwise begin the body with "Before anything else, read these files: …" and list each SKILL.md path. Either way, every agent loads `pafac-contract` and `evidence-citation`.
- **Body content:** role, inputs, the outputs for each MODE (exact paths), hard rules, and the final JSON status line.

| File | Model | Tools | Extra skills | MODEs |
|---|---|---|---|---|
| `pafac-lit-reader` (L1) | claude-opus-5-5 | Read, Write, Edit, Bash, Glob, Grep, WebSearch, WebFetch | lit-search, pdf-extract | `initial`, `extend` (focus text from the quality failure or a review issue) |
| `pafac-lit-analyst` (L2) | claude-opus-5-5 | Read, Write, Edit, Bash, Glob, Grep, WebFetch | lit-synthesis, ref-verify, eval-protocol-extract, domain-pack, lit-quality-check | `analyze`, `reanalyze` |
| `pafac-ideator` (I1) | claude-opus-5-5 | Read, Write, Glob, Grep, WebSearch | debate-protocol, idea-rubric | `propose`, `debate` |
| `pafac-idea-critic` (I2) | **claude-fable-5-2** | Read, Write, Bash, Glob, Grep, WebSearch, WebFetch | debate-protocol, idea-rubric, novelty-check, compute-estimate, task-spec | `propose` (feasibility screen + prior-art landscape + at most 2 ideas), `debate` (must attack every current top-k idea), `taskspec` |
| `pafac-idea-impact` (I3) | claude-opus-5-5 | Read, Write, Glob, Grep | debate-protocol, idea-rubric | `propose`, `debate`, `compile` |
| `pafac-experimenter` (E) | claude-opus-5-5 | Read, Write, Edit, Bash, Glob, Grep, WebFetch | env-setup, baseline-reimpl, eval-harness, experiment-runner, stats-report | `setup`, `extend` (extra ablations from G3, or a review-driven re-experiment; issues passed in), `analyze` |
| `pafac-writer` (W) | claude-opus-5-5 | Read, Write, Edit, Bash, Glob, Grep | paper-writing, latex-build | `write`, `revise` (respond to every issue id in `response_to_reviewers.md`) |
| `pafac-reviewer-lead` (R1) | **claude-fable-5-2** | Read, Glob, Grep, Bash, Write | review-rubric, number-audit, venue-match | `review` (writes only under `review/`) |
| `pafac-reviewer` (R2) | claude-opus-5-5 | Read, Glob, Grep, Write | review-rubric | `review` (writes only under `review/`) |

**Agent-specific hard rules:**
- **L1** extracts evidence with exact page / table locations. Quotes ≤ 60 words.
- **L2** builds `literature_review.md` from the template. Every claim cites E-ids. "Problems we discovered" must show the reasoning chain (for example contradictions between papers, untested assumptions, evaluation weaknesses). L2 runs `ref_verify.py` and `lit_quality.py`. It writes `eval_protocols.json` including `reported_baselines`, and `domain_pack.md` (§10).
- **I1 / I2 / I3** write their turn as markdown **plus** a `debate_turn` JSON. They score every active idea every round, criticize at least one idea that is not their own each round, and may merge ideas (credit the parents).
- **I3, MODE=compile:** builds `ideas_ranked.md` from `ideas_state.json`. The ranking comes from the aggregate scores, **not** from I3's opinion, and the arguments against each idea must be kept.
- **I2, MODE=taskspec:**
  1. From `eval_protocols.json`, take the protocols matching the chosen idea, grouped by (dataset, split, metric).
  2. Pick the group's protocol with the highest reported baseline on the primary metric. Public code is not required.
  3. Name an alternative protocol.
  4. Write `task_draft.md/.json` from the template.
- **E:** the rules in §1 and the skills in §10. It never reads `sealed/`. It logs every choice in `setup.json` and in report.md "Choices and rationale". If it would change the hypothesis, it sets `status: not_launched`, `changes_hypothesis: true`.
- **W:** numbers only via `\Num…` macros. Cites only keys in `refs.bib`. Must include the AI-use disclosure, a reproducibility statement (seeds, hardware, GPU-h, number of test evaluations), and a table with both paper-reported and re-run baseline numbers.
- **R1:** runs `number_audit.py`, `cite_audit.py` and `latex_build.sh` (compile check only). Reads `03_exp/code/` and `results*.json`. Merges R2's review into `meta.json`, de-duplicating issues and tagging their source. Classifies the level of every issue. Gives venue suggestions with fit reasons, labeled as advisory.
- **R2:** reviews independently. It does not read `r1.json` of the same round.

---

## 8. Orchestrator skill `pafac` (`.claude/skills/pafac/SKILL.md`)

### 8.1 Commands
- `/pafac start [<keywords>] [--inputs <dir>] [--dry-run] [--auto-gates] [--force-loop experiment|idea]`
- `/pafac resume [<slug>]` (latest run if omitted)
- `/pafac status [<slug>]`
- `/pafac stage <step> [<slug>]` (re-run one step; use with care)

`--auto-gates` and `--force-loop` are accepted **only** together with `--dry-run`.

### 8.2 Main loop
1. Read `next` from `state.json`.
2. Run that step per §4.3.
3. Validate the outputs.
4. Record history.
5. Set the next step.
6. Repeat.

The orchestrator also:
- before calling an agent, passes `RUN=…`, `MODE=…` and step context;
- keeps its own context small: it reads only the agents' JSON status lines and the validation results, not whole documents, except when building a gate question;
- when it launches parallel debate agents, issues all three Agent calls in one message.

### 8.3 Debate (`2I`, `2R`, `2C`)
1. `2I`: set `debate.started_at`. Call I1, I2 and I3 in parallel with `MODE=propose`. Run `debate.py register` for each turn, then `aggregate RUN 0`.
2. `2R` (round r ≥ 1):
   1. `debate.py concat`.
   2. Call I1, I2 and I3 in parallel with `MODE=debate`, giving them the round number, the current `top_k`, and the path to `debate_log.md`.
   3. Register the turns and aggregate.
   4. Run `debate.py should-stop`: `continue` → next round; `stop:*` → `2C`.
   5. Never start a round once the time cap has passed.
3. `2C`: I3 compiles `ideas_ranked.md` (top_k ideas, with scores, arguments for and against, protocol id, GPU-h estimate). Log the stop reason.

### 8.4 Gates (AskUserQuestion; each question must stand on its own)
- **G2 (pick idea):** one option per top idea (up to 4), each with a one-line summary and scores. The user may type another IDEA id. Record with `gate.py`.
- **G2C (confirm task):** show the protocol chosen and why it is the strongest, the alternative, the baseline (reported value; public code yes/no), metrics, seeds, and budget. Options:
  - "Approve and freeze"
  - "Use the alternative protocol" (I2 rewrites, then ask again)
  - "Pick another idea" → `G2`
  - "Edit" (free text → I2 rewrites)

  On approve: copy the draft to `task_v<n>.md/.json`, run `hash_lock.py lock`, and log it.
- **G3 (results):** show a short results summary: primary metric mean ± std for baseline vs method, the hypothesis verdict, GPU-h used / cap. Options:
  - "Write paper" (follow-up: template IEEE Access / IEEEtran journal / elsarticle)
  - "More experiments (validation only)" (free text for what to add)
  - "Try another idea" → `G2`
  - "Stop"
- **Auto-gates (dry run only):** choose the first option every time.

### 8.5 Experiment flow (`3S`, `3W`, `3A`, `3T`)
- **Before `3S`:** run `gpu_ledger.py total`. Pass the remaining budget to E.
- **After `3S`:**
  - `launched` → `3W`.
  - `not_launched` + `changes_hypothesis` → explain to the user, then `2T`: I2 writes a new draft that takes E's reason into account, followed by `G2C` and the next task version.
  - `not_launched` for budget → go to `G3` with the explanation.
- **`3W`:** loop `sleep 300 && python …/queue_status.py RUN`. Each Bash call stays under 10 minutes; repeat calls; tell the user once that long runs need the session open, or that `/pafac resume` will pick up later.
  - On `FAILED_<run>`: relaunch that run once (`run_queue.sh --only <run>`).
  - A second failure: mark it and continue.
  - On `QUEUE_DONE`: go to `3A`.
- **`3T`:** run `pafac_run_test.sh`. If it refuses, report the reason and stop.

### 8.6 Review routing (`4D`, by `review_route.py`)
Let `L` = the set of issue levels with severity major or critical in the latest `meta.json`.

| Condition | Action | Next step |
|---|---|---|
| `idea` or `literature` in `L`, and `idea_changes < max` | increment `idea_changes` and `review_cycle`; set `review_round = 0`; archive `04_paper/` into `review/cycle_<c>/paper_snapshot/`; give the issues as focus | `1L` with `MODE=extend` (then 1A → 1Q → 2I… → G2) |
| else `experiment` in `L`, and `reexperiments < max` | increment `reexperiments` and `review_cycle`; set `review_round = 0`; pass the issues to E | `3S` with `MODE=extend` (then 3W → 3A → G3 → 3T → 4W) |
| else `review_round < rounds` | — | `4W` with `MODE=revise` |
| else | if any major/critical issues remain, copy them to `open_issues` | `DONE` |

Every routing decision is logged in `decisions.log`. `--force-loop experiment|idea` (dry run only) injects one synthetic major issue of that level into cycle 1, round 1, to exercise the path.

### 8.7 Errors and resume
- Any failed step: one retry with the errors; then stop and report. Never fake an output.
- `resume` re-reads `state.json`. If `next` is `3W`, it checks the queue first.
- At `DONE`: run `final_report.py` and show the user the paths, final scores, decision, GPU-h used, number of test evaluations, and open issues.

---

## 9. Hooks — `.claude/settings.json` (merge with existing)

Add a `PreToolUse` hook for `Read|Write|Edit|MultiEdit|Bash|Glob|Grep` that runs `.claude/pafac/scripts/guard.py`. The guard reads the hook JSON from stdin and **blocks with exit code 2** and a clear stderr message when:
1. Any path or command touches `runs/*/sealed/`, unless the Bash command is exactly an invocation of `pafac_run_test.sh`.
2. A Write / Edit / MultiEdit targets `runs/*/gates/`, `runs/*/03_exp/task_v*.md|json`, any `*.sha256`, or a hash-locked harness (a file with a sibling `.sha256`).
3. A Bash command writes to those paths through redirection, `mv`, `cp`, `rm`, `sed -i`, `chmod`, or `tee`. Use a conservative regex check.

The guard always allows `gate.py`, `hash_lock.py`, `seal_test.py` and `state.py` invoked by path.
- If the hook input in this Claude Code version identifies the calling subagent, also restrict R1/R2 writes to `review/`, and I1/I2/I3 writes to `02_ideas/` and `03_exp/task_draft.*`.
- If it does not, rely on the prompts, and note the limitation in `README_pafac.md`: the guard prevents accidents and leaves an audit trail; it is not a security boundary against a deliberately adversarial agent.

Write `tests/test_guard.py` covering allowed and blocked cases.

---

## 10. Skill contents (each SKILL.md: purpose, when to use, step-by-step procedure, script commands, output format, checklist)

| Skill | Must contain |
|---|---|
| `pafac-contract` | §5 verbatim plus the run layout of §4.1 |
| `evidence-citation` | Evidence record format, location rules, quote length, how to cite E-ids and bib keys, what to do when support is missing |
| `lit-search` | Query building from keywords (synonyms; a 2–4 query plan), `lit_search.py` / `rank_venue.py` / `select_papers.py` usage, seed-first rule, auto-selection rule, logging to `search_log.md` |
| `pdf-extract` | `pdf_extract.py`; turning pages and tables into evidence records; handling scanned PDFs (flag them, abstract only) |
| `lit-synthesis` | `templates/literature_review.md` with sections: 1 Scope & search log · 2 Paper table · 3 Findings (F) · 4 Research gaps (G) · 5 New problems (N: emerging problems from recent papers and their future-work sections) · 6 Problems we discovered (P: with reasoning chain) · 7 Evaluation protocols summary · 8 Limitations of this review. Item format: `### F1 — <statement>` / `**Evidence:** E3, E17` / `**Explanation:** <why the evidence supports it>` / `**Confidence:** high/medium/low` |
| `ref-verify` | `ref_verify.py`; never keep an unverified reference |
| `eval-protocol-extract` | The schema, grouping rule, and strongest-baseline rule. Record what is sealed per protocol type. Copy exact metric definitions |
| `domain-pack` | `domain_pack.md` sections: standard datasets & splits · metrics & definitions · typical baselines · reporting norms (seeds, statistics) · threat models & ethics (e.g. responsible disclosure for security) · terminology · venues & scope. Every line cites E-ids |
| `lit-quality-check` | `lit_quality.py`, thresholds, how to write the focus text for `MODE=extend` |
| `debate-protocol` | Round structure, turn markdown + `debate_turn` JSON, mandatory critique, merge etiquette, scoring every active idea, stop conditions, never editing others' files. I2's extra duty to attack the top-k |
| `idea-rubric` | Idea schema; 1–10 anchors for feasibility (fits 12 GB / per-idea GPU-h / data availability), novelty (distance from nearest prior art with keys), significance (which gap/problem it closes, and its size) |
| `novelty-check` | A targeted prior-art search on the idea itself (OpenAlex / S2 / web), reporting the nearest work and the difference |
| `compute-estimate` | VRAM and GPU-h estimation method (parameters, activations, batch size, epochs, measured throughput when possible), fitting 12 GB (mixed precision, gradient checkpointing, smaller batch) |
| `task-spec` | `templates/task.md`, the protocol selection procedure, a success criterion stated before the experiments run |
| `env-setup` | Reading `env/` (conda / pip / Docker / setup.md), creating an isolated env per run, recording versions, `nvidia-smi` checks, CPU fallback |
| `baseline-reimpl` | Use official code if it exists; otherwise implement from the paper's description; document every unspecified detail as a choice |
| `eval-harness` | Generating `eval_test.py` + `eval_val.py` from the protocol; metric unit tests on synthetic data; using sklearn implementations; comparing against the official script; `seal_test.py` and `hash_lock.py` order: prepare data → seal → write harness → test → lock |
| `experiment-runner` | `run_queue.sh` generation (baseline, method, ablations × seeds, **validation only**), wrapping each run with timing → `gpu_ledger.py add`, writing `FAILED_<run>` / `QUEUE_DONE`, `setsid nohup` launch, recording pid + start time in `setup.json`, pilot-based projection, `gpu_ledger.py check` before launch |
| `stats-report` | `stats.py`; `templates/report.md`: 1 Summary · 2 Results table · 3 What each result means · 4 Hypothesis verdict · 5 Choices and rationale · 6 Limitations · 7 GPU-h used |
| `paper-writing` | Section order and guidance for Q1/Q2 journals; macros only; citation rule; mandatory sections (AI-use disclosure, reproducibility statement incl. test-evaluation count, reported-vs-rerun baseline table); responding to reviews |
| `latex-build` | Templates: `ieeetran_journal` (IEEEtran, in TeX Live), `elsarticle` (in TeX Live), `ieee_access` (not in TeX Live: if `templates/latex/ieee_access/` is missing, fall back to IEEEtran journal and tell the orchestrator). `latex_build.sh` loop up to `max_compile_attempts` |
| `review-rubric` | Rubric anchors 1–10 for each criterion, decision rules, issue levels with examples, severity definitions |
| `number-audit` | `number_audit.py` + `cite_audit.py` usage; code-audit checklist (data leakage, test-set use, seeds, metric implementation matches the protocol) |
| `venue-match` | How to suggest venues: scope fit with evidence from `domain_pack.md` venues, journal vs conference, labeled advisory (no acceptance-probability claims) |

---

## 11. Tests and the dry run

1. **Unit tests** (`pytest .claude/pafac/tests -q`):
   - every script;
   - schema fixtures (valid and invalid);
   - the guard;
   - `debate.py` (aggregation, stability, time cap with a mocked clock);
   - `review_route.py` (every branch, including exhausted loops);
   - `pafac_run_test.sh` refusals;
   - `queue_status.py` with a fake pid.
2. **Fixtures:** `examples/toy/fixtures/` holds canned OpenAlex / arXiv / S2 / Crossref responses and 2 tiny public-domain or self-generated PDFs, so `PAFAC_FIXTURES` gives offline, deterministic literature results.
3. **Toy inputs:**
   - `examples/toy/inputs/requirements.md`: "Topic: robustness of a small classifier on the sklearn digits dataset to Gaussian input noise. CPU only. Keep every run under 1 minute."
   - No `dataset/` (sklearn ships it), no `env/`.
4. **Dry run A (happy path):**
   `PAFAC_DRYRUN=1 PAFAC_FIXTURES=examples/toy/fixtures` then `/pafac start "digits noise robustness" --inputs examples/toy/inputs --dry-run --auto-gates`.
   It must reach `DONE` and produce every file in §4.1, all passing validation.
5. **Dry run B (loop path):** the same with `--force-loop experiment`. The log must show cycle 2, `reexperiments = 1`, `test_evaluations = 2` disclosed in the paper, and review restarted at round 1.
6. **Optional live smoke test** (ask the user first; uses the network): `lit_search.py` with 1 real query per source, `--limit 3`.

**Acceptance (all must hold):**
- [ ] All unit tests pass.
- [ ] Dry runs A and B reach `DONE`.
- [ ] All 9 agent files and 25 skills exist and load (list them with the `/agents` command, or by reading the files back).
- [ ] The guard blocks a direct `Read` of `sealed/` and allows `pafac_run_test.sh`.
- [ ] `BUILD_LOG.md` lists phases, test results and deviations.
- [ ] `README_pafac.md` exists.

---

## 12. Build phases

| Phase | Build | Test |
|---|---|---|
| **P0 Preflight** | Check `claude --version`, Python, git, `nvidia-smi`, `latexmk` / `pdflatex` with IEEEtran + elsarticle, disk space. Create `.venv`, install the Python deps. Report what is missing; ask before any sudo install. Add `runs/` and `.venv/` to `.gitignore`. | — |
| **P1 Core** | `config.yaml`, `config.dryrun.yaml`, `config.py`, `state.py`, `validate.py`, `log_decision.py`, all schemas + fixtures | pytest P1 |
| **P2 Shared scripts** | `gate.py`, `hash_lock.py`, `seal_test.py`, `pafac_run_test.sh`, `gpu_ledger.py`, `queue_status.py`, `stats.py`, `make_numbers.py`, `number_audit.py`, `cite_audit.py`, `latex_build.sh`, `review_route.py`, `debate.py`, `final_report.py` | pytest P2 |
| **P3 Literature scripts** | `lit_search.py`, `rank_venue.py`, `select_papers.py`, `pdf_extract.py`, `ref_verify.py`, `lit_quality.py` + fixtures | pytest P3 (offline) |
| **P4 Templates + skills** | All templates and the 24 non-orchestrator SKILL.md files (§10) | Check each SKILL.md has frontmatter with name + description and references existing scripts |
| **P5 Agents** | The 9 agent files (§7) | Frontmatter check; models as specified |
| **P6 Orchestrator** | `skills/pafac/SKILL.md` (§8), including the full step table, gate texts, debate loop, wait loop, routing | Read-through against §4.3 and §8 |
| **P7 Hooks** | `guard.py` + `settings.json` merge | `test_guard.py` |
| **P8 Dry runs** | `examples/toy/`, then dry runs A and B; fix whatever breaks | §11 acceptance |
| **P9 Docs** | `README_pafac.md`: what pafac is, inputs to prepare (papers/, requirements.md, dataset/, env/), how to start / resume / status, config keys, where outputs land, how to add `sjr.csv` / `core.csv`, how to switch to v1-dev later (replace I2 / R1 with `codex exec` steps), known limitations | — |

When finished, print a short summary for the user, in Vietnamese:
- what was built;
- test results;
- anything missing on their machine (for example LaTeX packages, the IEEE Access template, the OpenAlex mailto in config);
- the exact command to start a first real run.
