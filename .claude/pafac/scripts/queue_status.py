#!/usr/bin/env python3
"""Queue status as JSON {alive, done, failed[], finished[], retryable[]}. Alive = pid exists AND its start time
matches setup.json, which guards against pid reuse."""
import argparse, json
from pathlib import Path
from common import read_json, run_dir
import config


def start_time(pid):
    """Kernel start time in clock ticks, or None when the process is gone or a zombie."""
    try:
        f = Path(f"/proc/{int(pid)}/stat").read_text().rsplit(")", 1)[1].split()
    except (OSError, ValueError, TypeError, IndexError):
        return None
    return None if f[0] == "Z" else int(f[19])


def status(run):
    s, logs = read_json(run / "03_exp/setup.json"), run / "03_exp/logs"
    names = lambda pre: sorted(p.name[len(pre):] for p in logs.glob(pre + "*"))
    st = start_time(s.get("pid"))
    failed = names("FAILED_")
    tries = config.load_for_run(run)["experiment"]["failed_run_retries"]
    count = lambda r: len((logs / f"RETRIED_{r}").read_text().splitlines()) if (logs / f"RETRIED_{r}").exists() else 0
    return {"alive": st is not None and str(st) == str(s.get("start_time")), "done": (logs / "QUEUE_DONE").exists(),
            "failed": failed, "finished": names("DONE_"), "retryable": [r for r in failed if count(r) < tries]}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run")
    print(json.dumps(status(run_dir(ap.parse_args().run))))


if __name__ == "__main__":
    main()
