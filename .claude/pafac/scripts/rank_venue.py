#!/usr/bin/env python3
"""Tier venues in 01_lit/papers.jsonl. Journals: data/sjr.csv (SCImago export); conferences: data/core.csv (CORE export).
Without a match, a proxy from OpenAlex source stats. T1 = SJR Q1 / CORE A*-A, T2 = Q2 / B, T3 = the rest."""
import argparse, csv, re
from functools import lru_cache
from common import PAFAC, read_json, read_jsonl, run_dir, write_json, write_jsonl
import config
import lit_common as L

DATA = PAFAC / "data"
issn = lambda s: re.sub(r"[^0-9X]", "", s.upper())


@lru_cache
def sjr():
    out = {}
    if (DATA / "sjr.csv").exists():
        with open(DATA / "sjr.csv", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f, delimiter=";"):
                t = {"Q1": "T1", "Q2": "T2", "Q3": "T3", "Q4": "T3"}.get(r.get("SJR Best Quartile"))
                if t:
                    for k in [issn(x) for x in r.get("Issn", "").split(",")] + [L.norm_title(r["Title"])]:
                        if k:
                            out.setdefault(k, t)
    return out


@lru_cache
def core():
    """The CORE export has no header: id, title, acronym, source, rank, ..."""
    out = {}
    if (DATA / "core.csv").exists():
        with open(DATA / "core.csv", encoding="utf-8-sig") as f:
            for r in csv.reader(f):
                if len(r) > 4 and (t := {"A*": "T1", "A": "T1", "B": "T2", "C": "T3"}.get(r[4].strip())):
                    out.setdefault(L.norm_title(r[1]), t)
                    if r[2].strip():
                        out.setdefault(L.norm_title(r[2]), t)
    return out


def core_tier(venue):
    v = L.norm_title(venue)
    if v in core():
        return core()[v]
    v2 = re.sub(r"^(proceedings of the |proceedings of )?(\d{4} )?(\d+(st|nd|rd|th) )?|( \d{4})$", "", v).strip()
    acr = re.findall(r"\(([A-Za-z&\-]{3,})[^)]*\)", venue)                  # "... (CVPR)"
    return core().get(v2) or next((core()[L.norm_title(a)] for a in acr if L.norm_title(a) in core()), None)


def source_stats(x, cfg, cache):
    if x.get("source_stats") or not x.get("source_id") or L.fixtures():
        return x.get("source_stats")
    if x["source_id"] not in cache:
        try:
            r = L.get(f"https://api.openalex.org/sources/{x['source_id'].rsplit('/', 1)[-1]}", L.mailto(cfg))
            cache[x["source_id"]] = r.json().get("summary_stats") if r else None
        except Exception:
            cache[x["source_id"]] = None
    return cache[x["source_id"]]


def rank(papers, raw, cfg):
    cache = {}
    for p in papers:
        x, v = raw.get(p["key"], {}), p["venue"] or ""
        tier, src = None, "none"
        if p["venue_type"] == "journal":
            tier = next((sjr()[k] for k in [issn(i) for i in x.get("issn") or []] + [L.norm_title(v)] if k in sjr()), None)
            src = "sjr"
        elif p["venue_type"] == "conference":
            tier, src = core_tier(v), "core"
        if not tier and p["venue_type"] != "preprint" and (s := source_stats(x, cfg, cache)):
            x["source_stats"] = s
            m, h = s.get("2yr_mean_citedness") or 0, s.get("h_index") or 0
            tier, src = "T1" if m >= 4 and h >= 50 else "T2" if m >= 2 else "T3", "proxy"
        p["rank_tier"], p["rank_source"] = (tier, src) if tier else ("unknown", "none")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); run = run_dir(ap.parse_args().run); lit = run / "01_lit"
    papers, raw = read_jsonl(lit / "papers.jsonl"), read_json(lit / "papers_raw.json")
    rank(papers, raw, config.load_for_run(run))
    write_jsonl(lit / "papers.jsonl", papers); write_json(lit / "papers_raw.json", raw)
    for p in papers:
        print(p["rank_tier"], p["rank_source"], p["key"], p["venue"], sep="\t")


if __name__ == "__main__":
    main()
