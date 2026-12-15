#!/usr/bin/env python3
"""Record a human gate decision. The only writer of RUN/gates/.
gate.py record RUN <gate> <json>   gate = G2_pick, G2C_confirm, G3_write, G3_more, G3_other, G3_stop"""
import argparse, json, time
from common import die, now, run_dir, write_json

GATES = ["G2_pick", "G2C_confirm", "G3_write", "G3_more", "G3_other", "G3_stop"]


def record(run, gate, data, auto=False):
    out = run / "gates" / f"{gate}.json"
    if out.exists():                                    # keep every earlier decision
        h = run / "gates/history"; h.mkdir(exist_ok=True)
        out.rename(h / f"{gate}.{time.time_ns()}.json")
    write_json(out, {"gate": gate, "ts": now(), "auto": auto, "answer": data})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["record"]); ap.add_argument("run"); ap.add_argument("gate", choices=GATES)
    ap.add_argument("json"); ap.add_argument("--auto", action="store_true", help="dry-run auto gate")
    a = ap.parse_args()
    try:
        data = json.loads(a.json)
    except ValueError as e:
        die(f"invalid JSON: {e}")
    run = run_dir(a.run)
    if a.auto and not json.loads((run / "state.json").read_text())["dryrun"]:
        die("auto gates are allowed only in a dry run")
    print(record(run, a.gate, data, a.auto))


if __name__ == "__main__":
    main()
