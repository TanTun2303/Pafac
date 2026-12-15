#!/usr/bin/env python3
"""Debate bookkeeping. start RUN | register RUN <turn.json> | aggregate RUN <round> | should-stop RUN | concat RUN
Idea ids: I1 uses IDEA-101.., I2 IDEA-201.., I3 IDEA-301.., so parallel turns cannot collide."""
import argparse, json
from datetime import datetime
from common import die, now, read_json, run_dir, write_json
from validate import check_file
import config, state

AG = ("I1", "I2", "I3")
KEYS = ("feasibility", "novelty", "significance")
ZERO = {**{k: 0 for k in KEYS}, "composite": 0, "n_scores": 0}


def path(run):
    return run / "02_ideas/ideas_state.json"


def load(run):
    return read_json(path(run)) if path(run).exists() else {"round": 0, "ideas": [], "top_k": []}


def owner(i):
    return f"I{int(i.split('-')[1]) // 100}"


def register(run, f):
    """Apply one turn. All checks run before anything is written. Registering the same turn twice is harmless."""
    if e := check_file("debate_turn", f):
        return e
    t, st = read_json(f), load(run)
    ideas = {i["id"]: i for i in st["ideas"]}
    me, e = t["agent"], []
    active0 = {k for k, i in ideas.items() if i["status"] == "active"}
    for n in t["new_ideas"]:
        if owner(n["id"]) != me:
            e.append(f"{n['id']}: {me} must use ids IDEA-{me[1]}01..{me[1]}99")
        elif n["id"] in ideas and ideas[n["id"]]["title"] != n["title"]:
            e.append(f"{n['id']}: id already used")
    known = set(ideas) | {n["id"] for n in t["new_ideas"]}
    for m in t["merges"]:
        e += [f"merge: unknown idea {x}" for x in [*m["from"], m["into"]] if x not in known]
        if m["into"] in m["from"]:
            e.append(f"merge: {m['into']} merged into itself")
        elif m["into"] in ideas and ideas[m["into"]]["status"] != "active":
            e.append(f"merge: target {m['into']} is not active")
    e += [f"withdrawal: {w} is not an idea of {me}" for w in t["withdrawals"] if w not in known or owner(w) != me]
    e += [f"score/attack: unknown idea {x['idea_id']}" for x in t["scores"] + t["attacks"] if x["idea_id"] not in known]
    gone = {x for m in t["merges"] for x in m["from"]} | set(t["withdrawals"])
    scored, attacked = {x["idea_id"] for x in t["scores"]}, {x["idea_id"] for x in t["attacks"]}
    if len(scored) != len(t["scores"]):
        e.append("an idea is scored twice")
    e += [f"missing score for own new idea {n['id']}" for n in t["new_ideas"] if n["id"] not in scored | gone and n["status"] == "active"]
    if t["round"] >= 1:
        # ideas first registered in this same round were not visible to the other agents
        visible = {k for k in active0 if ideas[k]["aggregate"]["n_scores"]}
        e += [f"missing score for active idea {k}" for k in sorted(visible - scored - gone)]
        others = {k for k in visible if owner(k) != me}
        if others and not any(owner(k) != me for k in attacked):
            e.append("at least one attack on another agent's idea is required")
        if me == "I2":
            e += [f"I2 must attack top idea {k}" for k in st["top_k"] if k in visible and k not in attacked | gone]
    if e:
        return e
    for n in t["new_ideas"]:
        if n["id"] not in ideas:
            ideas[n["id"]] = {**n, "aggregate": dict(ZERO)}
    for m in t["merges"]:
        for x in m["from"]:
            ideas[x]["status"] = "merged"
            if x not in ideas[m["into"]]["parents"]:
                ideas[m["into"]]["parents"].append(x)
    for w in t["withdrawals"]:
        ideas[w]["status"] = "withdrawn"
    st["ideas"] = list(ideas.values())
    write_json(path(run), st)
    return []


def aggregate(run, r):
    cfg, st = config.load_for_run(run)["debate"], load(run)
    w = cfg["score_weights"]
    got = {}
    for a in AG:
        f = run / f"02_ideas/debate/round_{r:02d}_{a}.json"
        if not f.exists():
            die(f"missing turn: {f}")
        for s in read_json(f)["scores"]:
            got.setdefault(s["idea_id"], []).append(s)
    for i in st["ideas"]:
        if sc := got.get(i["id"]):                    # no score this round: keep the previous aggregate
            m = {k: round(sum(s[k] for s in sc) / len(sc), 4) for k in KEYS}
            i["aggregate"] = {**m, "composite": round(sum(w[k] * m[k] for k in KEYS) / sum(w.values()), 4), "n_scores": len(sc)}
    act = sorted((i for i in st["ideas"] if i["status"] == "active"), key=lambda i: (-i["aggregate"]["composite"], i["id"]))
    if not act:
        die("no active idea left")
    st["top_k"], st["round"] = [i["id"] for i in act[:cfg["top_k"]]], r
    write_json(path(run), st)
    with state.edit(run) as s:
        h = s["debate"]["top_history"]
        s["debate"]["top_history"] = h[:r] + [st["top_k"]]      # re-running a round replaces its entry
        s["counters"]["debate_round"] = r
    return st["top_k"]


def should_stop(run, clock=datetime.now):
    cfg, s = config.load_for_run(run)["debate"], state.load(run)
    if not s["debate"]["started_at"]:
        die("debate not started")
    mins = (clock() - datetime.fromisoformat(s["debate"]["started_at"])).total_seconds() / 60
    if mins >= cfg["time_cap_min"]:
        return f"stop:time_cap ({mins:.0f} min)"
    h, k = s["debate"]["top_history"], cfg["stable_rounds"] + 1      # k equal lists = unchanged for k-1 rounds
    if len(h) >= k and len({frozenset(x) for x in h[-k:]}) == 1:
        return f"stop:stable ({cfg['stable_rounds']} rounds)"
    if s["counters"]["debate_round"] >= cfg["max_rounds"]:
        return f"stop:max_rounds ({cfg['max_rounds']})"
    return "continue"


def concat(run):
    d = run / "02_ideas"
    out = [f"<!-- {f.name} -->\n{f.read_text().strip()}\n" for f in sorted((d / "debate").glob("round_*_I?.md"))]
    (d / "debate_log.md").write_text("# Debate log\n\n" + "\n---\n\n".join(out))
    return d / "debate_log.md"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["start", "register", "aggregate", "should-stop", "concat"])
    ap.add_argument("run"); ap.add_argument("arg", nargs="?", help="turn file, or round number")
    a = ap.parse_args()
    run = run_dir(a.run)
    if a.cmd in ("register", "aggregate") and a.arg is None:
        ap.error(f"{a.cmd} needs an argument")
    if a.cmd == "start":
        if path(run).exists():
            die("ideas_state.json exists: run archive.py RUN ideas first")
        with state.edit(run) as s:
            s["debate"] = {"started_at": now(), "top_history": []}
            s["counters"]["debate_round"] = 0
    elif a.cmd == "register":
        if e := register(run, a.arg):
            die("turn rejected:\n" + "\n".join(e))
        print("OK")
    elif a.cmd == "aggregate":
        print(json.dumps(aggregate(run, int(a.arg))))
    elif a.cmd == "should-stop":
        print(should_stop(run))
    else:
        print(concat(run))


if __name__ == "__main__":
    main()
