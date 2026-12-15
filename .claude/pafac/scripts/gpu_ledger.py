#!/usr/bin/env python3
"""GPU-hour ledger (CPU-only machines count device-hours the same way).
add RUN --run-name N --hours H --device D | total RUN | check RUN --projected H (exit 1 = over budget)"""
import argparse
from common import now, run_dir
import state


def rows(run):
    return [l.split("\t") for l in (run / "gpu_hours.tsv").read_text().splitlines()[1:] if l.strip()]


def totals(run):
    """(whole run, current task version)"""
    v = str(state.load(run)["task_version"])
    r = rows(run)
    return sum(float(x[2]) for x in r), sum(float(x[2]) for x in r if x[4] == v)


def check(run, projected):
    b = state.load(run)["budget"]
    used, idea = totals(run)
    why = []
    if used + projected > b["run_cap"]:
        why.append(f"run cap: used {used:.3f} + projected {projected:.3f} > {b['run_cap']} h")
    if idea + projected > b["per_idea"]:
        why.append(f"per-idea cap: used {idea:.3f} + projected {projected:.3f} > {b['per_idea']} h")
    return why


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("add"); p.add_argument("run"); p.add_argument("--run-name", required=True)
    p.add_argument("--hours", type=float, required=True); p.add_argument("--device", default="gpu0")
    p = sp.add_parser("total"); p.add_argument("run")
    p = sp.add_parser("check"); p.add_argument("run"); p.add_argument("--projected", type=float, required=True)
    a = ap.parse_args()
    run = run_dir(a.run)
    if a.cmd == "add":
        if a.hours < 0:
            ap.error("hours must be >= 0")
        with state.edit(run) as s:                    # the state lock also serializes the tsv
            with open(run / "gpu_hours.tsv", "a") as f:
                f.write(f"{now()}\t{a.run_name}\t{a.hours:.6f}\t{a.device}\t{s['task_version']}\n")
            s["budget"]["gpu_hours_used"] = round(s["budget"]["gpu_hours_used"] + a.hours, 6)
    elif a.cmd == "total":
        used, idea = totals(run)
        b = state.load(run)["budget"]
        print(f"used {used:.3f} h of {b['run_cap']} (run); {idea:.3f} h of {b['per_idea']} (current task); "
              f"remaining {min(b['run_cap'] - used, b['per_idea'] - idea):.3f} h")
    else:
        why = check(run, a.projected)
        print("\n".join(why) if why else "OK")
        raise SystemExit(bool(why))


if __name__ == "__main__":
    main()
