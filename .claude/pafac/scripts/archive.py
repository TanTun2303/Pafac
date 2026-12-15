#!/usr/bin/env python3
"""Move the outputs of an earlier pass aside so a loop-back starts clean. archive.py RUN ideas|exp|paper [--to DIR]
ideas: 02_ideas/*; exp: code, logs, figs, results, setup, report (task files stay); paper: 04_paper/*."""
import argparse, shutil
from common import run_dir

DIRS = {"ideas": ("02_ideas", ["debate"]), "exp": ("03_exp", ["code", "logs", "figs"]), "paper": ("04_paper", ["sections"])}


def archive(run, what, to=None):
    base = run / DIRS[what][0]
    items = [p for p in base.iterdir() if p.name != "archive" and not (what == "exp" and p.name.startswith("task_"))]
    if any(p.is_file() or any(p.iterdir()) for p in items):
        if to is None:
            n = 1
            while (to := base / f"archive/{n}").exists():
                n += 1
        to.mkdir(parents=True)
        for p in items:
            shutil.move(str(p), to / p.name)
    for d in DIRS[what][1]:
        (base / d).mkdir(exist_ok=True)
    return to


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); ap.add_argument("what", choices=DIRS)
    a = ap.parse_args()
    print(archive(run_dir(a.run), a.what) or "nothing to archive")


if __name__ == "__main__":
    main()
