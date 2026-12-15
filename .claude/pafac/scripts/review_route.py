#!/usr/bin/env python3
"""Routing after a review round (step 4D). Prints JSON {action, next, mode, levels, focus[]}. With --apply it also
updates counters, archives what the loop replaces, logs the decision and sets the next step."""
import argparse, json
from common import read_json, run_dir
from archive import archive
from log_decision import log
from validate import review_dir
import config, state


def decide(meta, counters, cfg):
    big = [i for i in meta["issues"] if i["severity"] in ("major", "critical")]
    L = {i["level"] for i in big}
    pick = lambda *lv: [i for i in big if i["level"] in lv]
    if L & {"idea", "literature"} and counters["idea_changes"] < cfg["loops"]["max_idea_changes"]:
        r = ("idea_change", "1L", "extend", pick("idea", "literature"))
    elif "experiment" in L and counters["reexperiments"] < cfg["loops"]["max_reexperiments"]:
        r = ("reexperiment", "3S", "extend", pick("experiment"))
    elif counters["review_round"] < cfg["review"]["rounds"]:
        r = ("revise", "4W", "revise", meta["issues"])
    else:
        r = ("finish", "DONE", None, big)
    return dict(zip(("action", "next", "mode", "focus"), r), levels=sorted(L))


def apply(run, d, cfg):
    with state.edit(run) as s:
        c = s["counters"]
        cyc = c["review_cycle"]
        if d["action"] in ("idea_change", "reexperiment"):
            c["idea_changes" if d["action"] == "idea_change" else "reexperiments"] += 1
            c["review_cycle"] += 1
            if cfg["review"]["restart_after_loop"]:
                c["review_round"] = 0
        elif d["action"] == "finish":
            s["open_issues"] = d["focus"]
        s["next"] = d["next"]
    if d["action"] == "idea_change":
        archive(run, "paper", run / f"review/cycle_{cyc}/paper_snapshot")
        archive(run, "ideas")
    log(run, "orchestrator", f"4D route: {d['action']} -> {d['next']}; levels={d['levels']}; "
        f"issues={[i['id'] for i in d['focus']]}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); ap.add_argument("--apply", action="store_true")
    ap.add_argument("--force-loop", choices=["experiment", "idea"], help="dry run only: synthetic issue in cycle 1 round 1")
    a = ap.parse_args()
    run = run_dir(a.run); s = state.load(run); cfg = config.load_for_run(run); c = s["counters"]
    meta = read_json(review_dir(run, s) / "meta.json")
    if a.force_loop:
        if not s["dryrun"]:
            ap.error("--force-loop is allowed only in a dry run")
        if c["review_cycle"] == 1 and c["review_round"] == 1:
            meta["issues"].append({"id": "SYNTH-1", "level": a.force_loop, "severity": "major", "location": "-", "source": "audit",
                                   "description": "synthetic issue (--force-loop)", "required_action": f"exercise the {a.force_loop} loop"})
    d = decide(meta, c, cfg)
    if a.apply:
        apply(run, d, cfg)
    print(json.dumps(d, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
