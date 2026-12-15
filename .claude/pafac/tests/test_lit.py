import json
from pathlib import Path
import pytest
from conftest import sh, PAFAC
import lit_common as L, lit_quality, rank_venue, ref_verify, select_papers, validate
from common import read_json, read_jsonl, write_jsonl

TOY = PAFAC.parent.parent / "examples/toy/fixtures"
ENV = {"PAFAC_FIXTURES": str(TOY)}


@pytest.fixture
def lit(run, monkeypatch):
    monkeypatch.setenv("PAFAC_FIXTURES", str(TOY))
    r = sh("lit_search.py", run, "--query", "digits noise"); assert r.returncode == 0, r.stderr + r.stdout
    return run


def test_search_dedup_and_rank(lit):
    ps = {p["key"]: p for p in read_jsonl(lit / "01_lit/papers.jsonl")}
    assert sorted(ps) == ["fixture2026study", "mockman2025gaussian", "sample2024denoising", "toyfield2025noise"]
    t = ps["toyfield2025noise"]
    assert t["citations"] == 26 and (t["rank_tier"], t["rank_source"]) == ("T1", "proxy") and ps["sample2024denoising"]["rank_tier"] == "T2"
    assert t["cites_per_year"] == pytest.approx(26 / 1.79, rel=.01) and ps["fixture2026study"]["rank_tier"] == "unknown"
    assert validate.check_file("paper", lit / "01_lit/papers.jsonl") == []
    assert sh("lit_search.py", lit, "--extend", "--focus", "more noise").returncode == 0
    assert len(read_jsonl(lit / "01_lit/papers.jsonl")) == 4 and "(extend)" in (lit / "01_lit/search_log.md").read_text()


def test_cites_floor(monkeypatch):
    monkeypatch.setenv("PAFAC_FIXTURES", str(TOY))
    assert L.cites_per_year(3, "2026-12-01") == 6.0


def test_select_extract(lit):
    assert sh("select_papers.py", lit).returncode == 0
    ps = {p["key"]: p for p in read_jsonl(lit / "01_lit/papers.jsonl")}
    assert all(p["auto_selected"] for p in ps.values()) and ps["sample2024denoising"]["pdf_path"] is None
    assert sh("pdf_extract.py", lit).returncode == 0
    x = read_json(lit / "01_lit/extracted/toyfield2025noise.json")
    assert x["source"] == "pdf" and x["pages"][1]["tables"][0][1][0] == "RBF SVM" and not x["scanned"]
    assert read_json(lit / "01_lit/extracted/sample2024denoising.json")["source"] == "abstract"


def test_select_rules(monkeypatch):
    monkeypatch.setenv("PAFAC_FIXTURES", str(TOY))
    mk = lambda k, t, c, seed=False: {"key": k, "rank_tier": t, "cites_per_year": c, "seed": seed}
    ps = [mk("a", "T2", 99), mk("b", "T1", 1), mk("c", "T1", 5), mk("old", "T1", 999)]
    raw = {k: {"pub_date": "2025-01-01"} for k in "abc"} | {"old": {"pub_date": "2015-01-01"}}
    cfg = {"lit": {"window_years": 3, "auto_top_k": 2}}
    assert [p["key"] for p in select_papers.select(ps, raw, cfg)] == ["c", "b"]
    assert select_papers.select(ps + [mk("s", "T1", 0, True)], raw, cfg) == [] and not any(p["auto_selected"] for p in ps)


def test_seed_pdfs(run, monkeypatch):
    monkeypatch.setenv("PAFAC_FIXTURES", str(TOY))
    import shutil
    (run / "inputs/papers").mkdir(); shutil.copy(TOY / "pdfs/toyfield2025noise.pdf", run / "inputs/papers/x.pdf")
    r = sh("lit_search.py", run, "--seed", "--query", "q"); assert r.returncode == 0, r.stderr
    p = next(p for p in read_jsonl(run / "01_lit/papers.jsonl") if p["seed"])
    assert p["key"] == "toyfield2025noise" and p["pdf_path"] == "inputs/papers/x.pdf" and p["doi"]


def test_rank_csv(tmp_path, monkeypatch):
    (tmp_path / "sjr.csv").write_text('Rank;Title;Issn;SJR Best Quartile\n1;"Good Journal";"12345678, 8765432X";Q1\n2;"Ok Journal";"11112222";Q2\n')
    (tmp_path / "core.csv").write_text('1,Conference on Toy Vision,CTV,CORE2023,A*\n2,Lesser Conference,LCX,CORE2023,C\n')
    monkeypatch.setattr(rank_venue, "DATA", tmp_path); rank_venue.sjr.cache_clear(); rank_venue.core.cache_clear()
    ps = [{"key": k, "venue": v, "venue_type": t} for k, v, t in [("a", "x", "journal"), ("b", "OK Journal", "journal"), ("c", "2025 Conference on Toy Vision", "conference"),
          ("d", "Something Else (LCX)", "conference"), ("e", "arXiv", "preprint"), ("f", "Nope", "journal")]]
    rank_venue.rank(ps, {"a": {"issn": ["8765-432X"]}}, {"lit": {}})
    assert [(p["rank_tier"], p["rank_source"]) for p in ps] == [("T1", "sjr"), ("T2", "sjr"), ("T1", "core"), ("T3", "core"), ("unknown", "none"), ("unknown", "none")]
    rank_venue.sjr.cache_clear(); rank_venue.core.cache_clear()


def test_ref_verify(lit):
    ps = read_jsonl(lit / "01_lit/papers.jsonl")
    ps += [{**ps[0], "key": "fake2025", "title": "A Paper That Does Not Exist", "doi": None, "arxiv_id": None}, {**ps[0], "key": "wrong2025", "title": "Totally Different Title"}]
    write_jsonl(lit / "01_lit/papers.jsonl", ps)
    assert "verified 4, rejected 2" in sh("ref_verify.py", lit).stdout
    from cite_audit import bib_keys
    assert len(bib_keys(lit / "01_lit/refs.bib")) == 4
    rej = (lit / "01_lit/refs_rejected.md").read_text(); assert "fake2025" in rej and "another title" in rej
    extra = lit / "x.bib"; extra.write_text("@article{mine,\n title={Toy Gaussian Augmentation Improves Small Classifiers}, author={Ben Mockman}, year={2025}, doi={10.9999/toy.2025.002}}\n")
    sh("ref_verify.py", lit, "--bib", extra); assert "mine" in bib_keys(lit / "01_lit/refs.bib")


REVIEW = """# Review
## 3 Findings
### F1 — Accuracy drops
**Evidence:** E1
**Explanation:** The table shows it.
**Confidence:** high
## 4 Research gaps
### G1 — Not tested
**Evidence:** {ev}
**Explanation:** {ex}
**Confidence:** medium
"""


def test_quality(lit):
    write_jsonl(lit / "01_lit/evidence.jsonl", [{"id": "E1", "paper_key": "toyfield2025noise"}, {"id": "E2", "paper_key": "ghost"}])
    sh("ref_verify.py", lit)
    cfg = {"lit": {"min_verified_papers": 3}}
    f = lit / "01_lit/literature_review.md"
    def q(ev="E1", ex="Because.", c=cfg):
        f.write_text(REVIEW.format(ev=ev, ex=ex)); return lit_quality.check(lit, c)
    assert q()["pass"] and q()["items_checked"] == 2
    assert q("E9")["items_missing_evidence"] == ["G1"] and not q("none")["pass"] and not q(ex="")["pass"] and not q("E2")["pass"]
    assert q("E1, E2")["pass"] and not q(c={"lit": {"min_verified_papers": 15}})["pass"]
    assert sh("lit_quality.py", lit).returncode == 0 and validate.check_step("1Q", lit) == []


def test_placeholder_mailto_not_sent():
    assert L.mailto({"lit": {"openalex_mailto": "set-your-email@example.com"}}) == {}
    assert L.mailto({"lit": {"openalex_mailto": "a@b.org"}}) == {"mailto": "a@b.org"}
