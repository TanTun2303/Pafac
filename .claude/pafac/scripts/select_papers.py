#!/usr/bin/env python3
"""Auto-select papers when there are no seed PDFs: last window_years only, by tier, then citations per year.
Sets auto_selected on the top auto_top_k and downloads their open-access PDFs. --also adds PDFs for extra keys."""
import argparse, shutil
from datetime import timedelta
from common import read_json, read_jsonl, run_dir, write_jsonl
import config
import lit_common as L

ORDER = {"T1": 0, "T2": 1, "T3": 2, "unknown": 3}


def select(papers, raw, cfg):
    """With seeds, seeds are the basis and nothing is auto-selected."""
    for p in papers:
        p["auto_selected"] = False
    if any(p["seed"] for p in papers):
        return []
    since = (L.today() - timedelta(days=round(365.25 * cfg["lit"]["window_years"]))).isoformat()
    c = [p for p in papers if raw[p["key"]]["pub_date"] >= since]
    c.sort(key=lambda p: (ORDER[p["rank_tier"]], -p["cites_per_year"], p["key"]))
    for p in c[:cfg["lit"]["auto_top_k"]]:
        p["auto_selected"] = True
    return c[:cfg["lit"]["auto_top_k"]]


def download(p, x, pdfs):
    """Relative pdf path, or None when no open-access PDF could be fetched (the paper stays abstract-only)."""
    out = pdfs / f"{p['key']}.pdf"
    if out.exists():
        return f"01_lit/pdfs/{out.name}"
    if f := L.fixtures():
        if (src := f / f"pdfs/{p['key']}.pdf").exists():
            shutil.copy(src, out)
            return f"01_lit/pdfs/{out.name}"
        return None
    for url in filter(None, [x.get("pdf_url"), p.get("arxiv_id") and f"https://arxiv.org/pdf/{p['arxiv_id']}"]):
        try:
            r = L.get(url, tries=2)
            if r and r.content[:5] == b"%PDF-":
                out.write_bytes(r.content)
                return f"01_lit/pdfs/{out.name}"
        except Exception as e:
            print(f"{p['key']}: {type(e).__name__} for {url}")
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); ap.add_argument("--also", nargs="*", default=[], help="more keys to download (not auto_selected)")
    a = ap.parse_args()
    run = run_dir(a.run); lit = run / "01_lit"
    papers, raw = read_jsonl(lit / "papers.jsonl"), read_json(lit / "papers_raw.json")
    sel = select(papers, raw, config.load_for_run(run))
    for p in sel + [p for p in papers if p["key"] in a.also and p not in sel]:
        p["pdf_path"] = p["pdf_path"] or download(p, raw[p["key"]], lit / "pdfs")
        print(p["key"], p["rank_tier"], p["cites_per_year"], p["pdf_path"] or "ABSTRACT-ONLY", sep="\t")
    write_jsonl(lit / "papers.jsonl", papers)
    if not sel:
        print("seed papers present: nothing auto-selected")


if __name__ == "__main__":
    main()
