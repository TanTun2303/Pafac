#!/usr/bin/env python3
"""Write models.producer / models.critic from config.yaml into the agent files' `model:` line."""
import argparse, re
from common import PAFAC, die
import config

CRITICS = {"pafac-idea-critic", "pafac-reviewer-lead"}


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    m = config.load(False)["models"]
    for f in sorted((PAFAC.parent / "agents").glob("pafac-*.md")):
        want = m["critic" if f.stem in CRITICS else "producer"]
        new, n = re.subn(r"^model:.*$", f"model: {want}", f.read_text(), count=1, flags=re.M)
        if not n:
            die(f"no model line: {f}")
        f.write_text(new)
        print(f"{f.stem}: {want}")


if __name__ == "__main__":
    main()
