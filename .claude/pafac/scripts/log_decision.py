#!/usr/bin/env python3
"""Append a timestamped line to RUN/decisions.log."""
import argparse, os
from pathlib import Path
from common import ROOT, now
import state


def log(run, who, text):
    with open(Path(run) / "decisions.log", "a") as f:
        f.write(f"{now()}\t{who}\t{' '.join(text.split())}\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("agent"); ap.add_argument("text")
    ap.add_argument("--run", default=os.environ.get("PAFAC_RUN"), help="default: $PAFAC_RUN, else the latest run")
    a = ap.parse_args()
    log(a.run or state.latest(Path(os.environ.get("PAFAC_RUNS", ROOT / "runs"))), a.agent, a.text)


if __name__ == "__main__":
    main()
