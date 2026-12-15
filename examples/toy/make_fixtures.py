#!/usr/bin/env python3
"""Generate the toy fixtures. All papers, authors, venues and numbers here are FICTIONAL test data."""
import json
from pathlib import Path
import pymupdf

D = Path(__file__).parent / "fixtures"
P = [  # title, author, date, venue, type, doi, arxiv, cites, (2yr citedness, h), abstract
    ("Toy Noise Robustness of Support Vector Machines on Small Digit Images", "Ada Toyfield", "2025-03-01", "Toy Journal of Pattern Tests", "journal", "10.9999/toy.2025.001", None, 24, (5.1, 80),
     "We evaluate an RBF support vector machine on the 8x8 digits dataset under additive Gaussian input noise and report accuracy at several noise levels."),
    ("Toy Gaussian Augmentation Improves Small Classifiers", "Ben Mockman", "2025-09-15", "Toy Journal of Pattern Tests", "journal", "10.9999/toy.2025.002", None, 15, (5.1, 80),
     "We train small classifiers with Gaussian noise augmentation and measure accuracy on noisy digits with a fixed split."),
    ("Toy Denoising Projections for Low Resolution Digits", "Cora Sample", "2024-11-20", "Toy Conference on Learning", "conference", "10.9999/toy.2024.003", None, 9, (2.4, 30),
     "PCA projections remove part of the Gaussian noise from 8x8 digits before classification."),
    ("Toy Study of Seeds and Variance in Tiny Benchmarks", "Dan Fixture", "2026-02-10", "arXiv", "preprint", None, "2602.00001", 2, None,
     "We show that tiny benchmarks need several seeds and report mean and standard deviation."),
]
TABLE = {0: [["Method", "sigma=0", "sigma=4"], ["RBF SVM", "0.985", "0.902"], ["Logistic regression", "0.962", "0.871"]],
         1: [["Method", "sigma=0", "sigma=4"], ["MLP", "0.975", "0.861"], ["MLP + noise augmentation", "0.971", "0.893"]]}
KEY = {0: "toyfield2025noise", 1: "mockman2025gaussian"}
BODY = {
    0: ["1 Protocol. We use the sklearn digits dataset (1797 images, pixel range 0 to 16). The split is fixed and stratified:",
        "60% train, 20% validation, 20% test. Gaussian noise with standard deviation sigma is added to the test inputs.",
        "The metric is top-1 accuracy, averaged over 3 seeds. The primary metric is accuracy at sigma=4.",
        "2 Findings. The RBF SVM is the strongest baseline in Table 1, but accuracy drops by 8.3 points at sigma=4.",
        "3 Limitations. We did not test training-time noise augmentation for the SVM. This is left for future work."],
    1: ["1 Protocol. sklearn digits, fixed stratified 60/20/20 split, accuracy at sigma=4, 3 seeds.",
        "2 Findings. Noise augmentation raises MLP accuracy at sigma=4 by 3.2 points and costs 0.4 points on clean data.",
        "3 Limitations. Only one noise level was used for training. Kernel methods were not studied."]}


def oa(i, p):
    t, a, d, v, k, doi, arx, c, st, ab = p
    inv = {}
    for n, w in enumerate(ab.split()):
        inv.setdefault(w, []).append(n)
    return {"id": f"https://openalex.org/W{900 + i}", "title": t, "doi": doi and f"https://doi.org/{doi}", "publication_date": d, "publication_year": int(d[:4]),
            "type": "article", "cited_by_count": c, "authorships": [{"author": {"display_name": a}}], "open_access": {"is_oa": i in KEY}, "abstract_inverted_index": inv,
            "primary_location": {"source": {"id": f"https://openalex.org/S{i}", "display_name": v, "type": k, "issn": []}}, "best_oa_location": None, "locations": [],
            "_source_stats": st and {"2yr_mean_citedness": st[0], "h_index": st[1]}}


(D / "pdfs").mkdir(parents=True, exist_ok=True)
(D / "today.txt").write_text("2026-12-15\n")
(D / "openalex.json").write_text(json.dumps({"results": [oa(i, p) for i, p in enumerate(P) if p[5]]}, indent=1))
(D / "crossref.json").write_text(json.dumps({p[5]: {"message": {"title": [p[0]], "container-title": [p[3]], "issued": {"date-parts": [[int(p[2][:4])]]},
    "author": [dict(zip(("given", "family"), p[1].split()))]}} for p in P if p[5]}, indent=1))
(D / "s2.json").write_text(json.dumps({"data": [{"title": P[0][0] + ".", "authors": [{"name": P[0][1]}], "year": 2025, "publicationDate": P[0][2], "venue": P[0][3],
    "publicationVenue": {"type": "journal"}, "externalIds": {"DOI": P[0][5].upper()}, "citationCount": 26, "isOpenAccess": True, "openAccessPdf": None, "abstract": P[0][9]}]}, indent=1))
x = P[3]
(D / "arxiv.xml").write_text(f"""<?xml version="1.0"?><feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
<entry><id>http://arxiv.org/abs/{x[6]}v1</id><title>{x[0]}</title><published>{x[2]}T00:00:00Z</published><summary>{x[9]}</summary><author><name>{x[1]}</name></author></entry></feed>
""")
for i, k in KEY.items():
    d = pymupdf.open(); pg = d.new_page()
    pg.insert_text((60, 60), P[i][0], fontsize=15); pg.insert_text((60, 80), f"{P[i][1]} (fictional test paper)")
    pg.insert_text((60, 100), "Abstract. " + P[i][9][:95], fontsize=9)
    for n, l in enumerate(BODY[i]):
        pg.insert_text((60, 130 + 18 * n), l, fontsize=9)
    pg = d.new_page(); pg.insert_text((60, 60), "Table 1: Test accuracy (mean over 3 seeds)", fontsize=10)
    for r, row in enumerate(TABLE[i]):
        for c, cell in enumerate(row):
            R = pymupdf.Rect(60 + 150 * c, 75 + 20 * r, 210 + 150 * c, 95 + 20 * r)
            pg.draw_rect(R); pg.insert_text((R.x0 + 4, R.y1 - 6), cell, fontsize=9)
    d.save(D / f"pdfs/{k}.pdf")
