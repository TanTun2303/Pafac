#!/usr/bin/env python3
"""Launch 03_exp/code/run_queue.sh detached. Checks the budget first (exit 1 = blocked), then writes pid and
start_time into setup.json and state.json. --only <run> relaunches one failed run."""
import argparse, json, os, subprocess, time
from common import PAFAC, die, read_json, run_dir, write_json
from gpu_ledger import check
from queue_status import start_time, status
import state


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); ap.add_argument("--projected", type=float, required=True, help="projected hours of this launch")
    ap.add_argument("--only")
    a = ap.parse_args()
    run = run_dir(a.run).resolve()
    exp, logs = run / "03_exp", run / "03_exp/logs"
    q = exp / "code/run_queue.sh"
    if not q.exists():
        die(f"missing: {q}")
    if (exp / "setup.json").exists() and status(run)["alive"]:
        die("a queue is already running for this run")
    if why := check(run, a.projected):
        die("BLOCKED by budget:\n" + "\n".join(why))
    (logs / "QUEUE_DONE").unlink(missing_ok=True)
    if a.only:
        with open(logs / f"RETRIED_{a.only}", "a") as f:
            f.write(f"{time.time()}\n")
        (logs / f"FAILED_{a.only}").unlink(missing_ok=True)
    with open(logs / "queue.log", "a") as out:
        p = subprocess.Popen(["bash", str(q), *(["--only", a.only] if a.only else [])], cwd=exp / "code", stdout=out,
                             stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                             env={**os.environ, "PAFAC_RUN": str(run), "PAFAC_SCRIPTS": str(PAFAC / "scripts")})
    info = {"pid": p.pid, "start_time": start_time(p.pid) or 0}
    if (exp / "setup.json").exists():                 # relaunch; on the first launch the agent writes setup.json
        write_json(exp / "setup.json", {**read_json(exp / "setup.json"), **info})
    with state.edit(run) as s:
        s["queue"] = {**info, "status": "running"}
    print(json.dumps(info))


if __name__ == "__main__":
    main()
