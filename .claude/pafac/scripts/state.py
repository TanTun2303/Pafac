#!/usr/bin/env python3
"""The only writer of state.json. Run = --run RUN, else $PAFAC_RUN, else the latest run in runs/."""
import argparse, fcntl, json, os, re, shutil
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from common import ROOT, now, die, read_json, write_json
import config
from validate import errors


def new_state(slug, keywords, cfg, dryrun):
    return {
        "version": cfg["version"], "slug": slug, "created": now(), "keywords": keywords, "dryrun": dryrun,
        "next": "S0", "history": [],
        "counters": {"lit_extra_search": 0, "debate_round": 0, "idea_changes": 0, "reexperiments": 0,
                     "review_cycle": 1, "review_round": 0, "test_evaluations": 0},
        "budget": {"gpu_hours_used": 0.0, "per_idea": cfg["budget"]["gpu_hours_per_idea"],
                   "run_cap": cfg["budget"]["gpu_hours_run_cap"]},
        "debate": {"started_at": None, "top_history": []},
        "selected_idea": None, "task_version": 0, "venue_template": None,
        "queue": {"pid": None, "start_time": None, "status": None}, "open_issues": [],
    }


def load(run):
    return read_json(Path(run) / "state.json")


@contextmanager
def edit(run):
    """Locked read-modify-write; schema-checked before the atomic rename."""
    run = Path(run)
    with open(run / ".state.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        s = load(run)
        yield s
        errs = errors("state", s)
        if errs:
            die("state.json not written, schema errors:\n" + "\n".join(errs))
        write_json(run / "state.json", s)


def make_slug(keywords, when=None):
    words = re.findall(r"[a-z0-9]+", keywords.lower())[:3] or ["run"]
    return f"{(when or datetime.now()):%Y%m%d-%H%M}-{'-'.join(words)}"


def keywords_from(inputs):
    """Keywords from requirements.md: a `Keywords: a, b` line, or a Keywords heading followed by a line or a list."""
    f = Path(inputs or ROOT) / "requirements.md"
    if not f.exists():
        return ""
    lines = [re.sub(r"[*_`]", "", l).strip() for l in re.sub(r"<!--.*?-->", "", f.read_text(), flags=re.S).splitlines()]
    for i, l in enumerate(lines):
        m = re.match(r"(?:#+\s*|[-+]\s+)?keywords?\s*(?::\s*(.*))?$", l, re.I)
        if not m:
            continue
        if m[1]:
            return m[1].strip()
        out = []
        for x in lines[i + 1:]:
            if x.startswith("#") or (not x and out):
                break
            if x:
                out.append(re.sub(r"^([-+]|\d+\.)\s+", "", x).strip(" ,;"))
        return ", ".join(out)
    return ""


def init(slug, keywords, inputs, dryrun, runs):
    run = runs / slug
    if (run / "state.json").exists():
        die(f"run exists: {run}")
    for d in ["inputs", "gates", "01_lit/pdfs", "01_lit/extracted", "02_ideas/debate", "03_exp/code", "03_exp/logs",
              "03_exp/figs", "sealed", "04_paper/sections", "review"]:
        (run / d).mkdir(parents=True, exist_ok=True)
    found = []
    for name in ["papers", "requirements.md", "dataset", "env"]:
        src = Path(inputs) / name if inputs else None
        if not src or not src.exists():
            continue
        dst = run / "inputs" / name
        if name == "dataset":
            dst.symlink_to(src.resolve())          # may be large
        elif src.is_dir():
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
        found.append(name + (" (symlink)" if name == "dataset" else ""))
    cfg = config.load(dryrun)
    st = new_state(slug, keywords, cfg, dryrun)
    if errors("state", st):
        die("\n".join(errors("state", st)))
    write_json(run / "state.json", st)
    (run / "decisions.log").touch()
    (run / "gpu_hours.tsv").write_text("ts\trun_name\thours\tdevice\ttask_version\n")
    (run / "00_input.md").write_text(
        f"# Run {slug}\n\n- **Keywords:** {keywords}\n- **Dry run:** {dryrun}\n- **Inputs found:** "
        f"{', '.join(found) or 'none'}\n\n## Config snapshot\n```json\n{json.dumps(cfg, indent=2)}\n```\n")
    return run


def latest(runs):
    c = sorted(runs.glob("*/state.json"), key=lambda p: p.stat().st_mtime)
    if not c:
        die("no runs found")
    return c[-1].parent


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run")
    ap.add_argument("--runs-dir", default=os.environ.get("PAFAC_RUNS", str(ROOT / "runs")))
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("init", help="create a run directory; prints its path")
    p.add_argument("slug", nargs="?", help="default: YYYYMMDD-HHMM-<first 3 keywords>")
    p.add_argument("--keywords", help="default: the Keywords line or section of requirements.md in --inputs")
    p.add_argument("--inputs")
    p.add_argument("--dryrun", action="store_true", default=config.is_dryrun())
    p = sp.add_parser("get"); p.add_argument("key", nargs="?", help="dotted key")
    p = sp.add_parser("set", help="set selected_idea, venue_template, queue.*, debate.*, counters.*, ...")
    p.add_argument("key"); p.add_argument("value", help="JSON, or a plain string")
    p = sp.add_parser("set-next"); p.add_argument("step")
    p = sp.add_parser("history"); p.add_argument("step"); p.add_argument("status", choices=["ok", "retry", "failed"])
    p.add_argument("--outputs", nargs="*", default=[]); p.add_argument("--note", default="")
    p = sp.add_parser("inc"); p.add_argument("counter")
    p = sp.add_parser("add-gpu"); p.add_argument("hours", type=float)
    p = sp.add_parser("add-issue", help="append to open_issues"); p.add_argument("issue", help="JSON or text")
    sp.add_parser("show"); sp.add_parser("path", help="print the resolved run directory")
    a = ap.parse_args()
    runs = Path(a.runs_dir)

    def js(v):
        try:
            return json.loads(v)
        except ValueError:
            return v

    if a.cmd == "init":
        kw = a.keywords or keywords_from(a.inputs)
        if not kw:
            die("no keywords: give --keywords, or add a line `Keywords: ...` to requirements.md")
        print(init(a.slug or make_slug(kw), kw, a.inputs, a.dryrun, runs))
        return
    ref = a.run or os.environ.get("PAFAC_RUN")
    run = (Path(ref) if Path(ref).exists() else runs / ref) if ref else latest(runs)
    if not (run / "state.json").exists():
        die(f"no such run: {run}")
    if a.cmd == "path":
        print(run)
    elif a.cmd in ("get", "show"):
        v = load(run)
        for k in (a.key.split(".") if getattr(a, "key", None) else []):
            if k not in v:
                die(f"unknown key: {a.key}")
            v = v[k]
        print(json.dumps(v, indent=2, ensure_ascii=False) if isinstance(v, (dict, list)) or v is None else v)
    else:
        with edit(run) as s:
            if a.cmd == "set-next":
                s["next"] = a.step
            elif a.cmd == "history":
                s["history"].append({"step": a.step, "status": a.status, "ts": now(), "outputs": a.outputs, "note": a.note})
            elif a.cmd == "inc":
                if a.counter not in s["counters"]:
                    die(f"unknown counter: {a.counter}")
                s["counters"][a.counter] += 1
                print(s["counters"][a.counter])
            elif a.cmd == "add-gpu":
                s["budget"]["gpu_hours_used"] = round(s["budget"]["gpu_hours_used"] + a.hours, 6)
            elif a.cmd == "add-issue":
                s["open_issues"].append(js(a.issue))
            elif a.cmd == "set":
                *path, last = a.key.split(".")
                d = s
                for k in path:
                    d = d.get(k) if isinstance(d, dict) else None
                if not isinstance(d, dict) or last not in d:
                    die(f"unknown key: {a.key}")
                d[last] = js(a.value)


if __name__ == "__main__":
    main()
