---
name: pafac
description: Run the pafac research pipeline (literature, idea debate, experiments, reviewed paper) with 9 subagents and 2 human gates. Use for "/pafac start [keywords]", "/pafac resume [slug]", "/pafac status [slug]", "/pafac stage <step> [slug]".
argument-hint: start [keywords] [--inputs <dir>] [--dry-run] | resume [slug] | status [slug] | stage <step> [slug]
disable-model-invocation: true
---

# pafac orchestrator (v1-test)

You, the main session, are the orchestrator. Subagents do the work and cannot talk to the user. You call them with the Agent tool, run the scripts, validate every output, keep `state.json` through `state.py`, and own every human gate.

Arguments: `$ARGUMENTS`

**Shorthand** (always write the full commands; run from the project root):
- `PY` = `.venv/bin/python`, `S` = `.claude/pafac/scripts`, `RUN` = `runs/<slug>`.
- State: `PY S/state.py --run RUN <cmd>`.
- Dry run: put `PAFAC_DRYRUN=1` (and `PAFAC_FIXTURES=<dir>` if the user set it) in front of every script command, and tell each agent to do the same.

## 1. Commands
| Command | Do |
|---|---|
| `start [<keywords>] [--inputs <dir>]` | Step S0, then the main loop. Without keywords, they come from `requirements.md` (see S0). Default inputs directory: the project root, for whichever of `papers/`, `requirements.md`, `dataset/`, `env/` exist |
| `resume [<slug>]` | Latest run if no slug. Read `next` and enter the main loop. If `next` is `3W`, check the queue first. If `2R`, finish the round that is missing turns |
| `status [<slug>]` | `state.py show`, summarized: next step, counters, GPU-h used, queue, open issues. Do nothing else |
| `stage <step> [<slug>]` | Ask the user to confirm (it overwrites that step's outputs), `set-next <step>`, run that one step, validate, and stop |

`--auto-gates` and `--force-loop experiment|idea` are accepted **only** together with `--dry-run`. Otherwise refuse.
After `init`, log the flags: `PY S/log_decision.py orchestrator "flags: <flags or none>" --run RUN`. On `resume`, read that line in `decisions.log` and apply the same flags.

## 2. Main loop
Repeat until `DONE` or stopped:
1. `next = state.py get next`.
2. Run that step (§3).
3. `PY S/validate.py step <step> RUN`. **If it fails:** record `history <step> retry --note "<errors>"`, run the same step **once** more with the errors included in the call, and validate again. A second failure: `history <step> failed`, report to the user, and stop. Never write or repair an agent's output yourself, and never fake one.
4. `state.py history <step> ok --outputs ...`.
5. `state.py set-next <next>`.

**Calling an agent:** Agent tool, `subagent_type` = the agent name, prompt = `RUN=runs/<slug> MODE=<mode>` + the step context + "end with the JSON status line". Do not pass a `model`: the agent file sets it. `status: blocked` counts as a failed attempt; if the note asks for a decision that belongs to the user, ask the user.

**Keep your own context small:** read the agents' JSON status lines and the validation results, not whole documents, except to build a gate question. One short progress line to the user per step.

## 3. Steps
| Step | Actor and call | Then | Next |
|---|---|---|---|
| `S0` | `PY S/state.py init [--keywords "<keywords>"] --inputs <dir, default .> [--dryrun]` prints RUN | No keywords given: leave out `--keywords`, and the script reads the Keywords line or section of `requirements.md`. If it finds none but the file states a topic, derive 3–8 keywords from it, pass them, and log them. No file and no keywords: ask the user. Tell the user which keywords are used. If the OpenAlex mailto in config is still the placeholder, mention it once | `1L` |
| `1L` | `pafac-lit-reader`, `MODE=initial`, or `extend` + focus text | | `1A` |
| `1A` | `pafac-lit-analyst`, `MODE=analyze`, or `reanalyze` if `literature_review.md` exists | Keep the focus text from its note | `1Q` |
| `1Q` | `PY S/lit_quality.py RUN` | Fail and `lit_extra_search` < `lit.max_extra_search_rounds`: `state.py inc lit_extra_search`, next `1L` (extend). Fail otherwise: log "quality check failed, continuing" with the reasons and tell the user | `1L` or `2I` |
| `2I` | §4 | | `2R` or `2C` |
| `2R` | §4 | | `2R` or `2C` |
| `2C` | `debate.py concat`, then `pafac-idea-impact` `MODE=compile` + the stop reason | | `G2` |
| `G2` | Gate, §5 | `set selected_idea`, `gate.py` | `2T` |
| `2T` | `pafac-idea-critic` `MODE=taskspec` + idea id, the requested change or E's reason | | `G2C` |
| `G2C` | Gate, §5 | `hash_lock.py freeze-task RUN` | `3S` |
| `3S` | §6 | | `3W`, `2T` or `G3` |
| `3W` | §6 | | `3A` |
| `3A` | `pafac-experimenter` `MODE=analyze` | | `G3` |
| `G3` | Gate, §5 | `gate.py` | `3T`, `3S`, `G2` or `DONE` |
| `3T` | `bash S/pafac_run_test.sh RUN` as the whole command | If it refuses or fails: report the reason and **stop**. No retry | `4W` |
| `4W` | `pafac-writer`, `MODE=write` if there is no `04_paper/main.tex`, else `revise` + the path of the latest `meta.json` | | `4R` |
| `4R` | §7 | | `4D` |
| `4D` | `PY S/review_route.py RUN --apply [--force-loop <x>]` (§7) | It sets `next` itself | per §7 |
| `DONE` | `PY S/final_report.py RUN` | Show: paths (PDF, report, review history), final scores and decision, GPU-h used, number of test evaluations, open issues | stop |

`4D` and `DONE` need no `set-next`.

## 4. Debate (`2I`, `2R`, `2C`)
**`2I`:**
1. `PY S/debate.py start RUN` (sets `debate.started_at`). It refuses if an old `ideas_state.json` is there: on a loop-back it has already been archived, otherwise ask the user before running `archive.py RUN ideas`.
2. Call `pafac-ideator`, `pafac-idea-critic` and `pafac-idea-impact` with `MODE=propose ROUND=0`, **all three Agent calls in one message**.
3. `PY S/debate.py register RUN RUN/02_ideas/debate/round_00_I1.json`, then I2, then I3. A rejected turn: call that agent again with the errors (its one retry).
4. `PY S/debate.py aggregate RUN 0`, then `should-stop` as below.

**`2R`, round r = `debate_round` + 1:**
1. `PY S/debate.py concat RUN`.
2. Call the three agents in parallel with `MODE=debate ROUND=<r>`, the current `top_k`, and the path of `debate_log.md`.
3. Register the turns (I1, I2, I3), then `aggregate RUN <r>`. This sets the `debate_round` counter.
4. `PY S/debate.py should-stop RUN`: `continue` → next `2R`; `stop:<reason>` → log the reason, next `2C`.

Never start a round once `should-stop` says stop.

## 5. Gates (AskUserQuestion; each question must stand on its own)
Put all that the user needs in the question and the options: they may not see earlier text. Record every answer with `gate.py`, and log it.

**G2, pick an idea.** Read `ideas_ranked.md`. One option per top idea, at most 4: label = `IDEA-n: short title`, description = one-line summary, scores (feasibility / novelty / significance), GPU-h and the strongest argument against. Say that another IDEA id can be typed. Then:
`PY S/gate.py record RUN G2_pick '{"idea_id":"IDEA-n"}'` and `state.py set selected_idea IDEA-n`.

**G2C, confirm the task.** Read `task_draft.json`. Show: the protocol and why it is the strongest, the alternative, the baseline (reported value; public code yes/no), metrics, seeds, budget, sealed part and success criterion. Options:
- "Approve and freeze" → `gate.py record RUN G2C_confirm '{"choice":"approve"}'`, `hash_lock.py freeze-task RUN`, log it → `3S`
- "Use the alternative protocol" → `2T` with that request (I2 rewrites, then ask again)
- "Pick another idea" → `G2`
- "Edit" (free text) → `2T` with the text

Before `3S` for a **new idea** (not a new version of the same one): if `03_exp/setup.json` exists, run `PY S/archive.py RUN exp`.

**G3, results.** Show the primary metric mean ± std (validation) for baseline and method, the hypothesis verdict, failed runs, and GPU-h used / cap. Options:
- "Write paper" → ask for the template (IEEE Access / IEEEtran journal / elsarticle), `state.py set venue_template <ieee_access|ieeetran_journal|elsarticle>`, `gate.py record RUN G3_write '{"template":"..."}'` → `3T`
- "More experiments (validation only)" → free text for what to add; `G3_more` → `3S` with `MODE=extend`
- "Try another idea" → `G3_other` → `G2`
- "Stop" → `G3_stop` → `DONE`

If there are no results (budget block), leave out "Write paper". The test set is evaluated only after "Write paper". Never offer to look at it earlier.

**Auto gates (dry run only):** take the first option every time, and record with `gate.py ... --auto`.

## 6. Experiments (`3S`, `3W`)
**`3S`:**
1. `PY S/gpu_ledger.py total RUN`.
2. Call `pafac-experimenter` with `MODE=setup`, or `MODE=extend` (after G3 "More experiments", or a re-experiment from review; pass the text or the issues), and the remaining budget.
3. Read `status` in `setup.json`:
   - `launched` → `3W`
   - `not_launched` with `changes_hypothesis: true` → explain to the user what and why, then `2T` with E's reason. `G2C` then freezes the next task version.
   - `not_launched` for budget → tell the user → `G3`
   - `not_launched` for anything else → a failed step (§2)

**`3W`:** tell the user **once**: long runs need this session open, or `/pafac resume` picks them up later. Then repeat:
`sleep 300 && PY S/queue_status.py RUN` (Bash timeout 600000; in a dry run `sleep 5`). If the harness blocks a foreground sleep, run it as a background command and continue when it ends.
- `alive: true` → keep waiting.
- `done: true` with `retryable` runs → for each one: `PY S/launch_queue.py RUN --projected <hours of one run> --only <run>`, and wait for it. A run that fails again stays failed: log it and continue.
- `done: true`, nothing retryable → `3A`.
- `alive: false` and `done: false` → the queue died (e.g. a reboot). Relaunch once with `launch_queue.py RUN --projected <remaining hours>`: finished runs are skipped. If it dies again, report and stop.

If every run of `baseline` or `method` failed, do not go to `3A`: show the log tails and treat `3S` as failed.

## 7. Review (`4R`, `4D`)
**`4R`:**
1. `state.py inc review_round`. Skip this when you retry the step.
2. `DIR = RUN/review/cycle_<review_cycle>/round_<review_round>`; create it.
3. Call `pafac-reviewer` with `MODE=review DIR=<DIR>`. Wait for it.
4. Call `pafac-reviewer-lead` with `MODE=review DIR=<DIR>`.

R2 goes first and alone, so that its review is independent.

**`4D`:** with `L` = the levels of major and critical issues, `review_route.py` applies:
| Condition | Action | Next |
|---|---|---|
| `idea` or `literature` in `L`, and `idea_changes` < max | `idea_changes`+1, new review cycle, round 0; paper moved to `review/cycle_<c>/paper_snapshot/`, old debate archived | `1L`, `MODE=extend`, focus = the issues |
| else `experiment` in `L`, and `reexperiments` < max | `reexperiments`+1, new review cycle, round 0 | `3S`, `MODE=extend`, with the issues |
| else `review_round` < `review.rounds` | | `4W`, `MODE=revise` |
| else | major and critical issues copied to `open_issues` | `DONE` |

Use the `focus` list that it prints as context for the next call, and tell the user in one line when a loop starts.
- After a re-experiment the path is `3S → 3W → 3A → G3 → 3T → 4W (revise) → 4R`. G3 is asked again, because the results are new. This second test evaluation is counted, and the paper must disclose it.
- After an idea change the path is `1L (extend) → 1A (reanalyze) → 1Q → 2I → … → G2 → …`.

## 8. Errors and rules
- One retry per failed step, then stop and report with the exact error. Network errors in scripts count as failures.
- Never read `sealed/`, never edit `gates/`, `task_v*` or `*.sha256`. A hook blocks this. If it blocks a legitimate command, report it instead of working around it.
- Never kill a process that the pipeline did not start.
- Log every routing decision, gate answer and deviation: `PY S/log_decision.py orchestrator "<text>" --run RUN`.
