#!/usr/bin/env python3
"""Search OpenAlex, arXiv and Semantic Scholar; normalize, dedup (DOI, arXiv id, title >= 95) and write
01_lit/papers.jsonl. Raw details (abstract, pdf url) go to 01_lit/papers_raw.json. Queries are logged to search_log.md.
--seed registers the PDFs in inputs/papers/ as seed papers."""
import argparse, re, sys
from datetime import timedelta
from pathlib import Path
from rapidfuzz import fuzz
from common import now, read_json, read_jsonl, run_dir, write_json, write_jsonl
import config
import lit_common as L
from rank_venue import rank


def find(papers, r):
    for p in papers:
        if r["doi"] and p.get("doi") == r["doi"] or r["arxiv_id"] and p.get("arxiv_id") == r["arxiv_id"]:
            return p
    t = L.norm_title(r["title"])
    return next((p for p in papers if t and fuzz.ratio(t, L.norm_title(p["title"])) >= 95), None)


def make_key(r, taken):
    last = re.sub(r"[^a-z]", "", (r["authors"] or ["anon"])[0].split()[-1].lower()) or "anon"
    word = next((w for w in L.norm_title(r["title"]).split() if len(w) > 3), "paper")
    base = f"{last}{r['pub_date'][:4]}{word}"
    k, n = base, 0
    while k in taken:
        n += 1
        k = f"{base}{chr(96 + n)}"
    return k


def add(papers, raw, r, seed=False):
    """Merge one raw record. Returns True when the paper is new."""
    p = find(papers, r)
    new = p is None
    if new:
        p = {"key": make_key(r, {q["key"] for q in papers}), "title": r["title"], "authors": r["authors"], "year": int(r["pub_date"][:4]),
             "venue": r["venue"], "venue_type": r["venue_type"], "doi": None, "arxiv_id": None, "openalex_id": None, "citations": 0,
             "cites_per_year": 0.0, "rank_source": "none", "rank_tier": "unknown", "seed": seed, "auto_selected": False,
             "pdf_path": None, "oa": False}
        papers.append(p)
        raw[p["key"]] = {"pub_date": r["pub_date"], "abstract": "", "pdf_url": None, "issn": [], "source_id": None, "source_stats": None}
    x = raw.setdefault(p["key"], {"pub_date": r["pub_date"]})
    for k in ("doi", "arxiv_id", "openalex_id"):
        p[k] = p[k] or r[k]
    if p["venue_type"] == "preprint" and r["venue_type"] != "preprint":       # prefer the published version
        p.update(venue=r["venue"], venue_type=r["venue_type"])
    for k in ("abstract", "pdf_url", "issn", "source_id", "source_stats"):
        x[k] = x.get(k) or r[k]
    p["oa"] = p["oa"] or r["oa"]
    p["citations"] = max(p["citations"], r["citations"])
    p["cites_per_year"] = L.cites_per_year(p["citations"], x["pub_date"])
    return new


def add_seeds(run, papers, raw, cfg):
    import pymupdf
    log = []
    for f in sorted((run / "inputs/papers").glob("*.pdf")):
        with pymupdf.open(f) as d:
            first = d[0].get_text() if len(d) else ""
            spans = [s for b in (d[0].get_text("dict")["blocks"] if len(d) else []) for l in b.get("lines", []) for s in l["spans"] if s["text"].strip()]
            meta = (d.metadata or {}).get("title") or ""
        big = max((s["size"] for s in spans), default=0)
        title = " ".join(s["text"].strip() for s in spans if s["size"] > big - 0.5)[:300]
        title = meta if len(meta) > 15 else title or f.stem
        doi, arx = re.search(r"10\.\d{4,9}/[^\s\"<>]+", first), re.search(r"arXiv:(\d{4}\.\d{4,5})", first)
        rec = None
        try:
            rec = (doi and L.openalex_doi(L.clean_doi(doi[0].rstrip(".,;)")), cfg)) or (arx and L.arxiv_id(arx[1])) \
                or next((r for r in L.openalex_search(title, None, 5, cfg, title_only=True) if L.title_sim(r["title"], title) >= .9), None)
        except Exception as e:
            log.append(f"seed lookup failed for {f.name}: {e}")
        rec = rec or dict(title=title, authors=[], pub_date=f"{L.today().year}-01-01", venue=None, venue_type="preprint", issn=[], source_id=None,
                          doi=None, arxiv_id=None, openalex_id=None, citations=0, oa=False, pdf_url=None, abstract="", source_stats=None)
        add(papers, raw, rec, seed=True)
        p = find(papers, rec)
        p.update(seed=True, pdf_path=f"inputs/papers/{f.name}")
        log.append(f"seed {f.name} -> {p['key']}" + ("" if rec["doi"] or rec["arxiv_id"] or rec["openalex_id"] else " (no metadata match: fix title/authors/year by hand)"))
    return log


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); ap.add_argument("--query", action="append", default=[], help="repeatable")
    ap.add_argument("--limit", type=int, default=40, help="per query and source")
    ap.add_argument("--extend", action="store_true", help="add to the existing papers.jsonl"); ap.add_argument("--focus", default="")
    ap.add_argument("--seed", action="store_true", help="register inputs/papers/*.pdf first")
    a = ap.parse_args()
    run = run_dir(a.run); cfg = config.load_for_run(run); lit = run / "01_lit"
    keep = a.extend or a.seed                                   # --seed must not wipe an earlier search either
    papers = read_jsonl(lit / "papers.jsonl") if keep else []
    raw = read_json(lit / "papers_raw.json") if keep and (lit / "papers_raw.json").exists() else {}
    queries = a.query + ([a.focus] if a.focus else [])
    if not queries and not a.seed:
        ap.error("give --query, --focus or --seed")
    since = (L.today() - timedelta(days=round(365.25 * cfg["lit"]["window_years"]))).isoformat()
    log = [f"\n## {now()}{' (extend)' if a.extend else ''}", f"- window: from {since}; limit {a.limit}"]
    if a.seed:
        log += [f"- {x}" for x in add_seeds(run, papers, raw, cfg)]
    okay = not queries
    for q in queries:
        for s in cfg["lit"]["sources"]:
            try:
                rs = [r for r in L.SOURCES[s](q, since, a.limit, cfg) if r["title"] and r["pub_date"] >= since]
                n = sum(add(papers, raw, r) for r in rs)
                log.append(f"- {s} | `{q}` | {len(rs)} results, {n} new"); okay = True
            except Exception as e:
                log.append(f"- {s} | `{q}` | FAILED: {type(e).__name__}: {str(e)[:200]}")
    rank(papers, raw, cfg)
    write_jsonl(lit / "papers.jsonl", papers); write_json(lit / "papers_raw.json", raw)
    sl = lit / "search_log.md"
    with open(sl, "a") as f:
        f.write(("" if sl.stat().st_size else "# Search log\n") if sl.exists() else "# Search log\n"); f.write("\n".join(log) + f"\n- total papers: {len(papers)}\n")
    print("\n".join(log[1:]), f"\ntotal papers: {len(papers)}")
    if not okay:
        sys.exit("every source failed")


if __name__ == "__main__":
    main()
