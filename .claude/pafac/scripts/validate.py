#!/usr/bin/env python3
"""validate.py <schema> <file>   |   validate.py step <step> RUN   (exit 1 with readable errors)"""
import argparse, json, re, sys
from pathlib import Path
from jsonschema import Draft202012Validator
from common import SCHEMAS, read_json, read_jsonl


def errors(schema, obj):
    v = Draft202012Validator(read_json(SCHEMAS / f"{schema}.schema.json"))
    return [f"{'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message[:300]}"
            for e in sorted(v.iter_errors(obj), key=lambda e: [str(x) for x in e.absolute_path])]


def check_file(schema, path):
    path = Path(path)
    if not path.exists():
        return [f"{path}: missing"]
    out = []
    try:
        if path.suffix == ".jsonl":
            rows = path.read_text().splitlines()
            if not any(r.strip() for r in rows):
                return [f"{path}: empty"]
            for i, row in enumerate(rows, 1):
                if row.strip():
                    out += [f"{path}:{i}: {e}" for e in errors(schema, json.loads(row))]
        else:
            out = [f"{path}: {e}" for e in errors(schema, json.loads(path.read_text()))]
    except ValueError as e:
        out.append(f"{path}: invalid JSON: {e}")
    return out


def need(run, *rels):
    """Exists and is non-empty (file or directory)."""
    out = []
    for r in rels:
        p = run / r
        if not p.exists():
            out.append(f"{p}: missing")
        elif not (any(p.iterdir()) if p.is_dir() else p.stat().st_size):
            out.append(f"{p}: empty")
    return out


def turns(run, r):
    e = []
    for a in ("I1", "I2", "I3"):
        base = f"02_ideas/debate/round_{r:02d}_{a}"
        e += need(run, base + ".md") + check_file("debate_turn", run / (base + ".json"))
    return e


def review_dir(run, st):
    c = st["counters"]
    return run / "review" / f"cycle_{c['review_cycle']}" / f"round_{c['review_round']}"


def check_step(step, run):
    run = Path(run)
    st = read_json(run / "state.json")
    j = lambda schema, rel: check_file(schema, run / rel)
    if step == "S0":
        return need(run, "00_input.md") + j("state", "state.json")
    if step == "1L":
        e = j("paper", "01_lit/papers.jsonl") + j("evidence", "01_lit/evidence.jsonl") \
            + need(run, "01_lit/extracted", "01_lit/search_log.md")
        if not e:
            keys = {p["key"] for p in read_jsonl(run / "01_lit/papers.jsonl")}
            ids = [x["id"] for x in read_jsonl(run / "01_lit/evidence.jsonl")]
            e += [f"evidence.jsonl: duplicate id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
            e += [f"evidence {x['id']}: unknown paper_key {x['paper_key']}"
                  for x in read_jsonl(run / "01_lit/evidence.jsonl") if x["paper_key"] not in keys]
        return e
    if step == "1A":
        return need(run, "01_lit/literature_review.md", "01_lit/domain_pack.md", "01_lit/refs.bib",
                    "01_lit/refs_rejected.md") + j("eval_protocols", "01_lit/eval_protocols.json")
    if step == "1Q":
        return j("quality", "01_lit/quality.json")
    if step == "2I":
        return turns(run, 0)
    if step == "2R":
        return turns(run, st["counters"]["debate_round"]) + j("ideas_state", "02_ideas/ideas_state.json")
    if step == "2C":
        e = need(run, "02_ideas/ideas_ranked.md", "02_ideas/debate_log.md") + j("ideas_state", "02_ideas/ideas_state.json")
        if not e:
            txt = (run / "02_ideas/ideas_ranked.md").read_text()
            pos = [txt.find(i) for i in read_json(run / "02_ideas/ideas_state.json")["top_k"]]
            if -1 in pos:
                e.append("ideas_ranked.md: a top_k idea is missing")
            elif pos != sorted(pos):
                e.append("ideas_ranked.md: order differs from the aggregate ranking in ideas_state.json")
        return e
    if step == "G2":
        return need(run, "gates/G2_pick.json") + ([] if st["selected_idea"] else ["state: selected_idea not set"])
    if step == "2T":
        e = need(run, "03_exp/task_draft.md") + j("task", "03_exp/task_draft.json")
        if not e:
            t = read_json(run / "03_exp/task_draft.json")
            if t["idea_id"] != st["selected_idea"]:
                e.append(f"task_draft: idea_id {t['idea_id']} != selected idea {st['selected_idea']}")
            if t["protocol"]["id"] not in {p["id"] for p in read_json(run / "01_lit/eval_protocols.json")}:
                e.append(f"task_draft: unknown protocol {t['protocol']['id']}")
            if t["version"] != st["task_version"] + 1:
                e.append(f"task_draft: version must be {st['task_version'] + 1}")
        return e
    if step == "G2C":
        n = st["task_version"]
        return need(run, f"03_exp/task_v{n}.md", f"03_exp/task_v{n}.sha256") + j("task", f"03_exp/task_v{n}.json")
    if step == "3S":
        return j("setup", "03_exp/setup.json")
    if step == "3W":
        return [] if (run / "03_exp/logs/QUEUE_DONE").exists() else ["03_exp/logs/QUEUE_DONE: missing"]
    if step == "3A":
        e = j("results", "03_exp/results.json") + need(run, "03_exp/report.md", "03_exp/figs")
        if not e:
            if read_json(run / "03_exp/results.json")["split"] != "val":
                e.append("results.json: split must be val")
            if not re.search(r"choices and rationale|lựa chọn và lý do", (run / "03_exp/report.md").read_text(), re.I):
                e.append('report.md: section "Choices and rationale" missing')
        return e
    if step == "G3":
        return [] if any((run / "gates").glob("G3_*.json")) else ["gates/G3_<choice>.json: missing"]
    if step == "3T":
        e = j("results", "03_exp/results_test.json")
        if not e and read_json(run / "03_exp/results_test.json")["split"] != "test":
            e.append("results_test.json: split must be test")
        return e
    if step == "4W":
        e = need(run, "04_paper/main.tex", "04_paper/numbers.tex", "04_paper/refs.bib", "04_paper/main.pdf")
        if not e:
            pdf = (run / "04_paper/main.pdf").stat().st_mtime
            e += [f"main.pdf is older than {p.name}; rebuild" for p in (run / "04_paper").rglob("*.tex")
                  if p.stat().st_mtime > pdf]
        return e
    if step == "4R":
        d = review_dir(run, st)
        return need(d, "r2.md", "r1.json") + check_file("review_r2", d / "r2.json") + check_file("review_meta", d / "meta.json")
    if step == "4D":
        return j("state", "state.json")
    if step == "DONE":
        return need(run, "FINAL_REPORT.md", "review/venue.md", "review/review_history.md") + j("scorecard", "review/scorecard.json")
    return [f"unknown step: {step}"]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("schema", help="schema name, or 'step'")
    ap.add_argument("target", help="file, or step id")
    ap.add_argument("run", nargs="?")
    a = ap.parse_args()
    if a.schema == "step":
        if not a.run:
            ap.error("validate.py step <step> RUN")
        errs = check_step(a.target, a.run)
    else:
        if not (SCHEMAS / f"{a.schema}.schema.json").exists():
            sys.exit(f"unknown schema: {a.schema}")
        errs = check_file(a.schema, a.target)
    print("\n".join(errs) if errs else "OK", file=sys.stderr if errs else sys.stdout)
    sys.exit(bool(errs))


if __name__ == "__main__":
    main()
