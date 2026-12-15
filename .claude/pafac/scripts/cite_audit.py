#!/usr/bin/env python3
r"""Every \cite key in 04_paper/**/*.tex must be in the verified 01_lit/refs.bib. Output JSON {pass, unknown_keys[], used}."""
import argparse, json, re
from pathlib import Path


def bib_keys(p):
    return set(re.findall(r"^\s*@(?!comment|string|preamble)\w+\s*\{\s*([^,\s]+)\s*,", Path(p).read_text(), re.M | re.I)) \
        if Path(p).exists() else set()


def audit(run):
    run = Path(run)
    used = set()
    for f in (run / "04_paper").rglob("*.tex"):
        txt = re.sub(r"(?<!\\)%.*", "", f.read_text())
        for g in re.findall(r"\\[a-zA-Z]*cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]*)\}", txt):
            used |= {k.strip() for k in g.split(",") if k.strip()}
    unknown = sorted(used - bib_keys(run / "01_lit/refs.bib"))
    return {"pass": not unknown, "unknown_keys": unknown, "used": len(used)}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); r = audit(ap.parse_args().run)
    print(json.dumps(r)); raise SystemExit(not r["pass"])


if __name__ == "__main__":
    main()
