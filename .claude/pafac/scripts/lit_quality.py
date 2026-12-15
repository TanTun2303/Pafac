#!/usr/bin/env python3
"""Stage 1 quality check (step 1Q). Writes 01_lit/quality.json. A failed check is a result, not an error: exit code 0."""
import argparse, re
from common import read_jsonl, run_dir, write_json
from cite_audit import bib_keys
import config

HEAD = re.compile(r"^### ([FGNP]\d+)\s*[—–-]\s*(.*)$", re.M)


def items(txt):
    """Yield (id, body); a body ends at the next heading."""
    for m in HEAD.finditer(txt):
        nxt = re.search(r"^#{1,3} ", txt[m.end():], re.M)
        yield m[1], txt[m.end():m.end() + nxt.start() if nxt else len(txt)]


def check(run, cfg):
    lit = run / "01_lit"
    txt = (lit / "literature_review.md").read_text() if (lit / "literature_review.md").exists() else ""
    ev, bib = {e["id"]: e["paper_key"] for e in read_jsonl(lit / "evidence.jsonl")}, bib_keys(lit / "refs.bib")
    n, missing, why, seen = 0, [], [], []
    for i, body in items(txt):
        n += 1; seen.append(i)
        line = re.search(r"\*\*Evidence:\*\*(.*)", body)
        ids = re.findall(r"\bE\d+\b", line[1]) if line else []
        bad = [x for x in ids if x not in ev]
        ghost = [x for x in ids if x in ev and ev[x] not in bib]
        if not ids or bad:
            missing.append(i); why.append(f"{i}: " + (f"unknown evidence {', '.join(bad)}" if bad else "no evidence id"))
        elif len(ghost) == len(ids):
            missing.append(i); why.append(f"{i}: all evidence comes from papers not verified in refs.bib")
        elif ghost:
            why.append(f"note {i}: {', '.join(ghost)} cite unverified papers")
        if not re.search(r"\*\*Explanation:\*\*[ \t]*\S", body):
            missing.append(i); why.append(f"{i}: no explanation")
        if not re.search(r"\*\*Confidence:\*\*\s*(high|medium|low)\b", body, re.I):
            missing.append(i); why.append(f"{i}: no confidence (high/medium/low)")
    for k, name in [("F", "Findings"), ("G", "Research gaps")]:
        if not any(i[0] == k for i in seen):
            missing.append(k); why.append(f"no {name} items found")
    need = cfg["lit"]["min_verified_papers"]
    if len(bib) < need:
        why.append(f"only {len(bib)} verified papers, need {need}")
    return {"pass": not missing and len(bib) >= need, "verified_papers": len(bib), "items_checked": n,
            "items_missing_evidence": sorted(set(missing)), "reasons": why}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); run = run_dir(ap.parse_args().run)
    q = check(run, config.load_for_run(run))
    write_json(run / "01_lit/quality.json", q)
    print("PASS" if q["pass"] else "FAIL", *q["reasons"], sep="\n")


if __name__ == "__main__":
    main()
