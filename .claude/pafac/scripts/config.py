#!/usr/bin/env python3
"""Load pafac config. CLI: config.py [dotted.key]. PAFAC_DRYRUN=1 merges config.dryrun.yaml."""
import argparse, json, os, sys
from pathlib import Path
import yaml

PAFAC = Path(__file__).resolve().parent.parent      # .claude/pafac
ROOT = PAFAC.parent.parent                          # project root


def merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def is_dryrun():
    return os.environ.get("PAFAC_DRYRUN") == "1"


def load(dryrun=None):
    cfg = yaml.safe_load((PAFAC / "config.yaml").read_text())
    if is_dryrun() if dryrun is None else dryrun:
        cfg = merge(cfg, yaml.safe_load((PAFAC / "config.dryrun.yaml").read_text()))
    return cfg


def load_for_run(run):
    """Config for a run: dry-run overrides follow state.json, so a forgotten env var cannot change limits."""
    p = Path(run) / "state.json"
    dry = json.loads(p.read_text()).get("dryrun", False) if p.exists() else False
    return load(dry or is_dryrun())


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("key", nargs="?", help="dotted key, e.g. debate.top_k")
    a = ap.parse_args()
    v = load()
    for part in (a.key.split(".") if a.key else []):
        if not isinstance(v, dict) or part not in v:
            sys.exit(f"unknown config key: {a.key}")
        v = v[part]
    print(json.dumps(v, indent=2) if isinstance(v, (dict, list)) else v)


if __name__ == "__main__":
    main()
