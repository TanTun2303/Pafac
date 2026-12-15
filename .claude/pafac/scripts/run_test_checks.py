#!/usr/bin/env python3
"""Checks and bookkeeping for pafac_run_test.sh: pre RUN (exit 1 = refuse) | post RUN <exit code>."""
import argparse, shutil
from common import die, now, read_json, run_dir
from hash_lock import verify
import seal_test, state
from validate import check_file


def pre(run):
    exp, why = run / "03_exp", []
    gate, res = run / "gates/G3_write.json", exp / "results.json"
    if not gate.exists():
        why.append('gates/G3_write.json missing: the user has not chosen "write paper"')
    elif not res.exists():
        why.append("03_exp/results.json missing")
    elif gate.stat().st_mtime_ns <= res.stat().st_mtime_ns:
        why.append("G3_write.json is older than results.json: ask G3 again")
    setup = exp / "setup.json"
    files = [exp / "code/eval_test.py"]
    if setup.exists() and (h := read_json(setup)["harness"]["path"]):
        files.append(next((b / h for b in (run, exp, run.parent.parent) if (b / h).exists()), exp / h))
    why += [e for f in {p.resolve() for p in files} if (e := verify(f))]
    why += seal_test.check(run)
    c = state.load(run)["counters"]
    if c["test_evaluations"] >= 1 + c["reexperiments"] + c["idea_changes"]:
        why.append(f"test already evaluated {c['test_evaluations']} time(s); no loop-back allows another one")
    return why


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", choices=["pre", "post"]); ap.add_argument("run"); ap.add_argument("code", nargs="?", type=int, default=0)
    a = ap.parse_args()
    run = run_dir(a.run)
    out, logf = run / "03_exp/results_test.json", run / "03_exp/logs/TEST_EVALUATED"
    if a.cmd == "pre":
        if why := pre(run):
            die("REFUSED:\n- " + "\n- ".join(why))
        if out.exists():                              # result of an earlier cycle
            n = state.load(run)["counters"]["test_evaluations"]
            shutil.move(out, out.with_name(f"results_test_{n}.json"))
        return
    # Any output means the test set was seen, so it counts even if it is invalid.
    counted = out.exists()
    if counted:
        with state.edit(run) as s:
            s["counters"]["test_evaluations"] += 1
    with open(logf, "a") as f:
        f.write(f"{now()}\texit={a.code}\tcounted={counted}\n")
    errs = check_file("results", out)
    if not errs and read_json(out)["split"] != "test":
        errs = ["results_test.json: split must be test"]
    if a.code or errs:
        die(f"test evaluation failed (exit {a.code}, counted={counted})\n" + "\n".join(errs))
    print(out)


if __name__ == "__main__":
    main()
