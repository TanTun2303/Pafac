#!/usr/bin/env python3
"""Verify references and write 01_lit/refs.bib (verified only) and refs_rejected.md (with reasons).
Checks every paper in papers.jsonl: DOI -> Crossref, then OpenAlex (title similarity >= 0.90); arXiv id -> arXiv;
otherwise an OpenAlex title search. --keys limits the set; --bib also checks the entries of a .bib file."""
import argparse, re
from common import read_jsonl, run_dir
import config
import lit_common as L


def verify(p, cfg):
    """(ok, reason, matched record)"""
    why = []
    try:
        if p.get("doi"):
            for name, r in [("Crossref", lambda: L.crossref_doi(p["doi"])), ("OpenAlex", lambda: L.openalex_doi(p["doi"], cfg))]:
                if m := r():
                    s = L.title_sim(p["title"], m["title"])
                    if s >= .9:
                        return True, f"DOI via {name}", m
                    why.append(f"DOI resolves in {name} to another title ({s:.2f}): {m['title'][:80]}")
                else:
                    why.append(f"DOI not found in {name}")
        if p.get("arxiv_id"):
            m = L.arxiv_id(p["arxiv_id"])
            if m and L.title_sim(p["title"], m["title"]) >= .9:
                return True, "arXiv id", m
            why.append("arXiv id not found or title differs")
        if not p.get("doi") and not p.get("arxiv_id"):
            c = [r for r in L.openalex_search(p["title"], None, 5, cfg, title_only=True) if L.title_sim(r["title"], p["title"]) >= .9]
            if c:
                return True, "OpenAlex title search", c[0]
            why.append("no OpenAlex title match")
    except Exception as e:
        why.append(f"lookup error: {type(e).__name__}: {str(e)[:120]}")
    return False, "; ".join(why), None


def tex(s):
    return re.sub(r"(?<!\\)([&%#_$])", r"\\\1", str(s or ""))


def bib(p):
    kind = {"journal": "article", "conference": "inproceedings"}.get(p["venue_type"], "misc")
    f = {"title": "{" + tex(p["title"]) + "}", "author": " and ".join(map(tex, p["authors"])) or "Unknown", "year": p["year"]}
    if kind != "misc":
        f["journal" if kind == "article" else "booktitle"] = tex(p["venue"])
    if p.get("arxiv_id"):
        f.update(eprint=p["arxiv_id"], archivePrefix="arXiv")
        if kind == "misc":
            f["howpublished"] = f"arXiv:{p['arxiv_id']}"
    if p.get("doi"):
        f["doi"] = p["doi"]
    return f"@{kind}{{{p['key']},\n" + ",\n".join(f"  {k} = {{{v}}}" for k, v in f.items()) + "\n}\n"


def parse_bib(path):
    import bibtexparser
    out = []
    for e in bibtexparser.parse_file(str(path)).entries:
        g = lambda k: e.fields_dict[k].value if k in e.fields_dict else None
        out.append({"key": e.key, "title": re.sub(r"[{}]", "", g("title") or ""), "authors": re.split(r"\s+and\s+", g("author") or ""),
                    "year": g("year") or "", "venue": g("journal") or g("booktitle"), "doi": L.clean_doi(g("doi")), "arxiv_id": L.clean_arxiv(g("eprint")),
                    "venue_type": {"article": "journal", "inproceedings": "conference"}.get(e.entry_type, "preprint")})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); ap.add_argument("--keys", nargs="*"); ap.add_argument("--bib")
    a = ap.parse_args()
    run = run_dir(a.run); lit = run / "01_lit"; cfg = config.load_for_run(run)
    papers = [p for p in read_jsonl(lit / "papers.jsonl") if not a.keys or p["key"] in a.keys]
    if a.bib:
        have = {p["key"] for p in papers}
        papers += [p for p in parse_bib(a.bib) if p["key"] not in have]
    good, bad = [], []
    for p in papers:
        ok, why, m = verify(p, cfg)
        if ok:
            p = {**p, "authors": p["authors"] or m["authors"]}
        (good if ok else bad).append((p, why))
    (lit / "refs.bib").write_text("% Verified references only. Written by ref_verify.py.\n\n" + "\n".join(bib(p) for p, _ in good))
    (lit / "refs_rejected.md").write_text("# Rejected references\n\n" + ("".join(f"- `{p['key']}` {p['title']}: {w}\n" for p, w in bad) or "None.\n"))
    print(f"verified {len(good)}, rejected {len(bad)}")


if __name__ == "__main__":
    main()
