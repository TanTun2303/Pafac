#!/usr/bin/env python3
"""Extract every paper with a pdf_path (or --key) into 01_lit/extracted/<key>.json: {key, source, scanned, pages:[{page,
text, tables}]}. Papers without a PDF get an abstract-only record when they are auto_selected, seeds, or named by --key."""
import argparse
from common import read_json, read_jsonl, run_dir, write_json


def extract(pdf):
    import pymupdf
    pages = []
    with pymupdf.open(pdf) as d:
        for i, pg in enumerate(d, 1):
            try:
                tables = [t.extract() for t in pg.find_tables().tables]
            except Exception:                         # table detection is best effort
                tables = []
            pages.append({"page": i, "text": pg.get_text(), "tables": tables})
    return pages


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); ap.add_argument("--key", nargs="*")
    a = ap.parse_args()
    run = run_dir(a.run); lit = run / "01_lit"
    raw = read_json(lit / "papers_raw.json")
    for p in read_jsonl(lit / "papers.jsonl"):
        if p["key"] not in a.key if a.key else not (p["pdf_path"] or p["auto_selected"] or p["seed"]):
            continue
        if p["pdf_path"]:
            pages = extract(run / p["pdf_path"])
            scanned = sum(len(x["text"].strip()) for x in pages) < 100 * max(1, len(pages))
            r = {"key": p["key"], "source": "pdf", "scanned": scanned, "pages": pages}
        else:
            r = {"key": p["key"], "source": "abstract", "scanned": False, "pages": [{"page": None, "text": raw[p["key"]]["abstract"], "tables": []}]}
        write_json(lit / f"extracted/{p['key']}.json", r)
        print(p["key"], r["source"], f"{len(r['pages'])} page(s)", "SCANNED: use the abstract only" if r["scanned"] else "", sep="\t")


if __name__ == "__main__":
    main()
