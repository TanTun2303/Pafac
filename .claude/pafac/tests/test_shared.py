import copy, json, os, shutil, subprocess, sys, time
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pytest
from conftest import sh, fx, SCRIPTS
import cite_audit, debate, gpu_ledger, hash_lock, number_audit, queue_status, review_route, seal_test, state, stats, validate
from common import write_json


def w(p, text="x"):
    p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text); return p


# --- gate, locks, seal ---
def test_gate(run):
    assert sh("gate.py", "record", run, "G3_write", '{"venue":"x"}').returncode == 0
    assert sh("gate.py", "record", run, "G3_write", '{"venue":"y"}').returncode == 0
    assert len(list((run / "gates/history").iterdir())) == 1
    assert sh("gate.py", "record", run, "G9", "{}").returncode and sh("gate.py", "record", run, "G2_pick", "{").returncode
    assert sh("gate.py", "record", run, "G2_pick", "{}", "--auto").returncode       # not a dry run


def test_hash_lock(tmp_path):
    f = w(tmp_path / "h.py", "a")
    assert hash_lock.verify(f) and sh("hash_lock.py", "lock", f).returncode == 0
    assert hash_lock.verify(f) is None and not os.stat(f).st_mode & 0o222
    assert sh("hash_lock.py", "lock", f).returncode
    f.chmod(0o644); f.write_text("b")
    assert "mismatch" in hash_lock.verify(f)


def prep_task(run):
    w(run / "03_exp/task_draft.md"); write_json(run / "03_exp/task_draft.json", fx("task"))
    write_json(run / "01_lit/eval_protocols.json", fx("eval_protocols"))
    with state.edit(run) as s:
        s["selected_idea"] = "IDEA-1"


def test_freeze_task(run):
    prep_task(run)
    assert sh("hash_lock.py", "freeze-task", run).returncode == 0
    assert state.load(run)["task_version"] == 1 and validate.check_step("G2C", run) == []
    assert hash_lock.verify(run / "03_exp/task_v1.md") is None and hash_lock.verify(run / "03_exp/task_v1.json") is None
    assert "version must be 2" in sh("hash_lock.py", "freeze-task", run).stderr


def test_seal(run, tmp_path):
    src, ext = w(run / "03_exp/code/test.npz"), w(tmp_path / "orig.csv")
    assert sh("seal_test.py", "seal", run, "--src", src, "--protocol", "P-1").returncode == 0
    assert not src.exists() and seal_test.check(run) == []
    assert "already sealed" in sh("seal_test.py", "seal", run, "--src", ext, "--protocol", "P-1").stderr
    assert "outside the run" in sh("seal_test.py", "seal", run, "--src", ext, "--protocol", "P-2").stderr and ext.exists()
    assert sh("seal_test.py", "seal", run, "--src", ext, "--protocol", "P-2", "--copy-external").returncode == 0 and ext.exists()
    f = run / "sealed/P-1/test.npz"; f.chmod(0o644); f.write_text("tampered")
    assert seal_test.check(run)


# --- one-shot test wrapper ---
@pytest.fixture
def ready(run):
    res = {**fx("results"), "split": "test"}
    write_json(run / "03_exp/results.json", fx("results"))
    code = run / "03_exp/code"
    w(code / "eval_test.py", "import argparse,json\np=argparse.ArgumentParser();p.add_argument('--sealed');p.add_argument('--out')\n"
      f"a=p.parse_args();open(a.out,'w').write({json.dumps(json.dumps(res))})\n")
    w(code / "PYTHON", sys.executable)
    hash_lock.lock([code / "eval_test.py"], code / "eval_test.py.sha256")
    write_json(run / "03_exp/setup.json", {**fx("setup"), "harness": {**fx("setup")["harness"], "path": "03_exp/code/eval_test.py"}})
    seal_test.seal(run, [w(code / "test.npz")], "P-1")
    time.sleep(0.02)
    sh("gate.py", "record", run, "G3_write", "{}")
    return run


def test_run_test_ok_then_refused(ready):
    r = sh("pafac_run_test.sh", ready)
    assert r.returncode == 0, r.stderr
    assert state.load(ready)["counters"]["test_evaluations"] == 1 and validate.check_step("3T", ready) == []
    r = sh("pafac_run_test.sh", ready)
    assert r.returncode == 1 and "already evaluated" in r.stderr
    with state.edit(ready) as s:
        s["counters"]["reexperiments"] = 1
    assert sh("pafac_run_test.sh", ready).returncode == 0 and (ready / "03_exp/results_test_1.json").exists()


def test_run_test_refuses_without_gate(ready):
    (ready / "gates/G3_write.json").unlink()
    r = sh("pafac_run_test.sh", ready)
    assert r.returncode == 1 and "G3_write" in r.stderr and state.load(ready)["counters"]["test_evaluations"] == 0


def test_run_test_refuses_stale_gate(ready):
    time.sleep(0.02); write_json(ready / "03_exp/results.json", fx("results"))
    assert "older than" in sh("pafac_run_test.sh", ready).stderr


def test_run_test_refuses_changed_harness(ready):
    f = ready / "03_exp/code/eval_test.py"; f.chmod(0o644); f.write_text(f.read_text() + "#")
    assert "mismatch" in sh("pafac_run_test.sh", ready).stderr


def test_run_test_crash_not_counted(ready):
    code = ready / "03_exp/code"
    (code / "eval_test.py.sha256").unlink(); (code / "eval_test.py").chmod(0o644)
    w(code / "eval_test.py", "raise SystemExit(3)"); hash_lock.lock([code / "eval_test.py"], code / "eval_test.py.sha256")
    assert sh("pafac_run_test.sh", ready).returncode == 1
    assert state.load(ready)["counters"]["test_evaluations"] == 0
    assert "exit=3" in (ready / "03_exp/logs/TEST_EVALUATED").read_text()


# --- ledger, queue ---
def test_ledger(run):
    assert sh("gpu_ledger.py", "add", run, "--run-name", "a", "--hours", "20").returncode == 0
    assert state.load(run)["budget"]["gpu_hours_used"] == 20
    assert sh("gpu_ledger.py", "check", run, "--projected", "3").returncode == 0
    assert "per-idea" in sh("gpu_ledger.py", "check", run, "--projected", "5").stdout
    with state.edit(run) as s:
        s["task_version"] = 1                                   # new task: per-idea budget restarts, run cap does not
    assert gpu_ledger.check(run, 23) == [] and "run cap" in gpu_ledger.check(run, 29)[0]


def test_queue_status(run):
    p = subprocess.Popen(["sleep", "30"])
    try:
        su = {**fx("setup"), "pid": p.pid, "start_time": queue_status.start_time(p.pid)}
        write_json(run / "03_exp/setup.json", su); w(run / "03_exp/logs/FAILED_m_s1")
        s = queue_status.status(run)
        assert s["alive"] and not s["done"] and s["failed"] == s["retryable"] == ["m_s1"]
        write_json(run / "03_exp/setup.json", {**su, "start_time": 1})     # same pid, other process
        assert not queue_status.status(run)["alive"]
    finally:
        p.kill(); p.wait()
    write_json(run / "03_exp/setup.json", su)
    assert not queue_status.status(run)["alive"]


def test_launch_queue_template(run):
    code = run / "03_exp/code"
    shutil.copy(SCRIPTS.parent / "templates/run_queue.sh", code)
    w(code / "PYTHON", sys.executable)
    w(code / "queue.tsv", "ok_s0\ttrue\nbad_s0\ttest -e flag\n")
    write_json(run / "03_exp/setup.json", fx("setup"))

    def go(*a):
        r = sh("launch_queue.py", run, "--projected", "0.01", *a); assert r.returncode == 0, r.stderr
        for _ in range(100):
            if (run / "03_exp/logs/QUEUE_DONE").exists(): break
            time.sleep(0.1)
        time.sleep(0.2)
        return queue_status.status(run)
    s = go()
    assert s["done"] and s["finished"] == ["ok_s0"] and s["failed"] == s["retryable"] == ["bad_s0"]
    w(code / "flag")
    s = go("--only", "bad_s0")
    assert s["finished"] == ["bad_s0", "ok_s0"] and s["failed"] == []
    assert len(gpu_ledger.rows(run)) == 3
    assert "BLOCKED" in sh("launch_queue.py", run, "--projected", "100").stderr


# --- stats, numbers, audits ---
def test_stats():
    per = {"baseline": {"0": {"acc": .80}, "1": {"acc": .82}, "2": {"acc": .81}}, "method": {"0": {"acc": .85}, "1": {"acc": .88}, "2": {"acc": .86}},
           "ablation_x": {"0": {"acc": .85}, "1": {"acc": .88}, "2": {"acc": .86}}}
    r = stats.build(per, "val"); m = r["summary"]["method"]["acc"]
    assert validate.errors("results", r) == []
    assert m["mean"] == pytest.approx(.863333, 1e-4) and m["std"] == pytest.approx(np.std([.85, .88, .86], ddof=1))
    assert m["ci95_low"] >= .85 - 1e-9 and m["ci95_high"] <= .88 + 1e-9 and r == stats.build(per, "val")
    t = {x["comparison"]: x for x in r["tests"]}
    assert t["method vs baseline"]["effect"] == pytest.approx(.0533, 1e-2) and t["method vs ablation_x"]["p_raw"] == 1.0
    assert [round(x, 4) for x in stats.holm([.01, .04, .03])] == [.03, .06, .06]
    assert stats.paired([1, 2, 3], [0, 1, 2])[1] is None


def test_make_numbers_and_audit(run):
    prep_task(run); sh("hash_lock.py", "freeze-task", run)
    write_json(run / "03_exp/results.json", fx("results"))
    assert "3T" in sh("make_numbers.py", run).stderr
    write_json(run / "03_exp/results_test.json", {**fx("results"), "split": "test"})
    r = sh("make_numbers.py", run); assert r.returncode == 0, r.stderr
    n = (run / "04_paper/numbers.tex").read_text()
    for k in (r"\NumMethodPrimaryMean}{0.9000}", r"\NumBaselineReported}{0.9500}", r"\NumValBaselineAccuracyStd}", r"\NumVsBaselinePrimaryPHolm}"):
        assert k in n
    tex = w(run / "04_paper/main.tex", "\n".join([
        r"\section{Introduction}", "We use 42 things.", r"\section{Results}",
        r"Method gets \NumMethodPrimaryMean{} in 2024, see Table~1 and \cite{a2024}.", r"\vspace{2mm} \includegraphics[width=0.5\textwidth]{f1}",
        r"noise 0.5 % audit-ok: task setting", r"\section{Conclusion}", "About 7 things."]))
    r = number_audit.audit(run / "04_paper")
    assert r["pass"] and len(r["allowed"]) == 1, r
    tex.write_text(tex.read_text() + "\n\\begin{table}\n\\begin{tabular}{l@{\\hspace{2pt}}c}\nM & 0.913 \\\\\n\\end{tabular}\\end{table}\n\\NumNope\n\\begin{abstract}\n95\\% ok\n\\end{abstract}\n5")
    assert [m["text"] for m in number_audit.audit(run / "04_paper")["mismatches"]] == ["0.913", r"\NumNope", "95"]


def test_cite_audit(run):
    w(run / "01_lit/refs.bib", "@article{a2024,\n title={x}}\n")
    t = w(run / "04_paper/main.tex", "\\cite{a2024} \\citep[p.~3]{a2024, zz} % \\cite{hidden}")
    assert cite_audit.audit(run)["unknown_keys"] == ["zz"]
    t.write_text("\\cite{a2024}"); assert cite_audit.audit(run)["pass"]


# --- routing ---
CFG = {"loops": {"max_idea_changes": 1, "max_reexperiments": 2}, "review": {"rounds": 3, "restart_after_loop": True}}


@pytest.mark.parametrize("levels,idea,exp,rnd,action,nxt", [
    ([("idea", "major")], 0, 0, 1, "idea_change", "1L"), ([("literature", "critical")], 0, 0, 1, "idea_change", "1L"),
    ([("idea", "major"), ("experiment", "major")], 1, 0, 1, "reexperiment", "3S"), ([("experiment", "major")], 0, 1, 3, "reexperiment", "3S"),
    ([("experiment", "major")], 0, 2, 1, "revise", "4W"), ([("experiment", "minor")], 0, 0, 2, "revise", "4W"),
    ([("writing", "major")], 0, 0, 3, "finish", "DONE"), ([("idea", "major"), ("experiment", "major")], 1, 2, 3, "finish", "DONE"),
    ([], 0, 0, 1, "revise", "4W"), ([], 0, 0, 3, "finish", "DONE")])
def test_route(levels, idea, exp, rnd, action, nxt):
    meta = {"issues": [{"id": str(i), "level": l, "severity": s} for i, (l, s) in enumerate(levels)]}
    d = review_route.decide(meta, {"idea_changes": idea, "reexperiments": exp, "review_round": rnd}, CFG)
    assert (d["action"], d["next"]) == (action, nxt)
    if action == "finish":
        assert len(d["focus"]) == len(levels)


def set_review(run, level, severity="major", dry=False, rnd=1):
    with state.edit(run) as s:
        s["counters"]["review_round"], s["dryrun"] = rnd, dry
    m = fx("review_meta"); m["issues"][0].update(level=level, severity=severity)
    write_json(run / f"review/cycle_1/round_{rnd}/meta.json", m)


def test_route_apply_idea(run):
    set_review(run, "idea"); w(run / "04_paper/main.tex"); w(run / "02_ideas/ideas_state.json")
    assert sh("review_route.py", run, "--apply").returncode == 0
    s = state.load(run)
    assert s["next"] == "1L" and s["counters"]["idea_changes"] == 1 and s["counters"]["review_cycle"] == 2 and s["counters"]["review_round"] == 0
    assert (run / "review/cycle_1/paper_snapshot/main.tex").exists() and not (run / "04_paper/main.tex").exists()
    assert (run / "02_ideas/archive/1/ideas_state.json").exists() and (run / "02_ideas/debate").is_dir()


def test_route_open_issues_and_force(run):
    set_review(run, "writing", rnd=3)
    sh("review_route.py", run, "--apply")
    assert state.load(run)["next"] == "DONE" and len(state.load(run)["open_issues"]) == 1
    assert sh("review_route.py", run, "--force-loop", "experiment").returncode          # not a dry run
    set_review(run, "writing", "minor", dry=True)
    assert json.loads(sh("review_route.py", run, "--force-loop", "experiment").stdout)["action"] == "reexperiment"


# --- debate ---
def turn(run, agent, r, new=(), scores=(), attacks=(), **k):
    ideas = [{**fx("idea"), "id": i, "title": i} for i in new]
    t = {"agent": agent, "round": r, "new_ideas": ideas, "merges": [], "withdrawals": [], "attacks": [{"idea_id": i, "point": "p"} for i in attacks],
         "scores": [{"idea_id": i, "feasibility": v, "novelty": v, "significance": v, "rationale": "r"} for i, v in scores], **k}
    f = run / f"02_ideas/debate/round_{r:02d}_{agent}.json"; write_json(f, t); w(f.with_suffix(".md"), f"{agent} r{r}")
    return debate.register(run, f)


def round0(run):
    assert sh("debate.py", "start", run).returncode == 0
    for a, i, v in [("I1", "IDEA-101", 8), ("I2", "IDEA-201", 6), ("I3", "IDEA-301", 4)]:
        assert turn(run, a, 0, [i], [(i, v)]) == []
    return debate.aggregate(run, 0)


ALL = [("IDEA-101", 5), ("IDEA-201", 7), ("IDEA-301", 6)]


def test_debate_flow(run):
    assert round0(run) == ["IDEA-101", "IDEA-201", "IDEA-301"]
    assert turn(run, "I1", 1, scores=ALL, attacks=["IDEA-201"]) == []
    assert turn(run, "I2", 1, scores=ALL, attacks=["IDEA-101", "IDEA-201", "IDEA-301"]) == []
    assert turn(run, "I3", 1, scores=[(i, v + 3) for i, v in ALL], attacks=["IDEA-101"]) == []
    assert debate.aggregate(run, 1) == ["IDEA-201", "IDEA-301", "IDEA-101"]
    i = next(x for x in debate.load(run)["ideas"] if x["id"] == "IDEA-201")["aggregate"]
    assert i["composite"] == pytest.approx(8) and i["n_scores"] == 3
    assert validate.check_step("2R", run) == []
    assert debate.concat(run).read_text().index("I3 r0") < debate.concat(run).read_text().index("I1 r1")


def test_debate_rejections(run):
    round0(run); before = debate.load(run)
    has = lambda e, s: any(s in x for x in e)
    assert has(turn(run, "I1", 1, scores=ALL[:2], attacks=["IDEA-201"]), "missing score for active idea IDEA-301")
    assert has(turn(run, "I1", 1, scores=ALL, attacks=["IDEA-101"]), "attack on another")
    assert has(turn(run, "I2", 1, scores=ALL, attacks=["IDEA-101"]), "must attack top idea")
    assert has(turn(run, "I1", 1, ["IDEA-250"], ALL + [("IDEA-250", 5)], ["IDEA-201"]), "must use ids")
    assert has(turn(run, "I1", 1, scores=ALL, attacks=["IDEA-201"], withdrawals=["IDEA-201"]), "not an idea of I1")
    assert has(turn(run, "I1", 1, scores=ALL, attacks=["IDEA-999"]), "unknown idea")
    assert debate.load(run) == before


def test_debate_merge_withdraw(run):
    round0(run)
    assert turn(run, "I1", 1, scores=ALL[:2], attacks=["IDEA-201"], merges=[{"from": ["IDEA-301"], "into": "IDEA-101"}]) == []
    assert turn(run, "I2", 1, scores=ALL[:1], attacks=["IDEA-101"], withdrawals=["IDEA-201"]) == []
    assert turn(run, "I3", 1, scores=ALL[:1], attacks=["IDEA-101"]) == []
    assert debate.aggregate(run, 1) == ["IDEA-101"]
    d = {i["id"]: i for i in debate.load(run)["ideas"]}
    assert d["IDEA-301"]["status"] == "merged" and d["IDEA-201"]["status"] == "withdrawn" and "IDEA-301" in d["IDEA-101"]["parents"]


def test_should_stop(run):
    sh("debate.py", "start", run)
    def put(h, r):
        with state.edit(run) as s:
            s["debate"]["top_history"], s["counters"]["debate_round"] = h, r
    A, B = ["IDEA-1", "IDEA-2"], ["IDEA-3"]
    late = lambda m: (lambda: datetime.now() + timedelta(minutes=m))
    put([A], 0); assert debate.should_stop(run) == "continue"
    put([B, A, A], 2); assert debate.should_stop(run) == "continue"
    put([B, A, A[::-1], A], 3); assert debate.should_stop(run).startswith("stop:stable")
    put([A, B], 1); assert debate.should_stop(run, late(59)) == "continue" and debate.should_stop(run, late(61)).startswith("stop:time_cap")
    put([A, B], 10); assert debate.should_stop(run).startswith("stop:max_rounds")


# --- report, latex ---
def test_final_report(run):
    write_json(run / "review/cycle_1/round_1/meta.json", fx("review_meta"))
    r = sh("final_report.py", run); assert r.returncode == 0, r.stderr
    assert validate.check_step("DONE", run) == []


def test_final_report_without_paper(run):
    assert sh("final_report.py", run).returncode == 0 and validate.check_step("DONE", run) == []


@pytest.mark.skipif(not shutil.which("latexmk"), reason="no latexmk")
def test_latex_build(tmp_path):
    w(tmp_path / "main.tex", "\\documentclass{article}\\begin{document}hi\\end{document}")
    r = sh("latex_build.sh", tmp_path, "--check"); assert r.returncode == 0, r.stderr
    assert not (tmp_path / "main.pdf").exists()
    assert sh("latex_build.sh", tmp_path).returncode == 0 and (tmp_path / "main.pdf").exists()
    w(tmp_path / "main.tex", "\\documentclass{article}\\begin{document}\\nope\\end{document}")
    r = sh("latex_build.sh", tmp_path); assert r.returncode == 1 and "Undefined control sequence" in r.stderr


def test_sync_models_matches_config():
    import sync_models, config
    m = config.load(False)["models"]
    for f in (SCRIPTS.parent.parent / "agents").glob("pafac-*.md"):
        assert f"\nmodel: {m['critic' if f.stem in sync_models.CRITICS else 'producer']}\n" in f.read_text()


def test_all_scripts_have_help():
    for f in sorted(SCRIPTS.iterdir()):
        if f.suffix in (".py", ".sh") and f.name not in ("common.py", "guard.py", "lit_common.py"):
            r = sh(f.name, "--help"); assert r.returncode == 0 and r.stdout, f.name
