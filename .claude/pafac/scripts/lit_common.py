"""HTTP and normalization helpers for the literature scripts (not a CLI).
PAFAC_FIXTURES=<dir> serves canned responses: openalex.json, arxiv.xml, s2.json, crossref.json ({doi: response}),
pdfs/<key>.pdf, today.txt (fixed date)."""
import json, os, re, time
from datetime import date
from pathlib import Path
import xml.etree.ElementTree as ET
from rapidfuzz import fuzz

UA = {"User-Agent": "pafac-research-pipeline"}


def fixtures():
    d = os.environ.get("PAFAC_FIXTURES")
    return Path(d) if d else None


def today():
    f = fixtures()
    return date.fromisoformat((f / "today.txt").read_text().strip()) if f and (f / "today.txt").exists() else date.today()


def get(url, params=None, headers=None, tries=4):
    import requests
    for k in range(tries):
        r = requests.get(url, params=params, headers={**UA, **(headers or {})}, timeout=40)
        if r.status_code not in (429, 500, 502, 503) or k == tries - 1:
            break
        time.sleep(min(30, float(r.headers.get("Retry-After") or 2 ** (k + 1))))
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r


def mailto(cfg):
    m = cfg["lit"].get("openalex_mailto") or ""
    return {} if not m or m.endswith("@example.com") else {"mailto": m}     # never send the placeholder


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def title_sim(a, b):
    return fuzz.ratio(norm_title(a), norm_title(b)) / 100


def clean_doi(d):
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", d.strip(), flags=re.I).lower() if d else None


def clean_arxiv(a):
    m = re.search(r"(\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?", a or "")
    return m[1] if m else None


def cites_per_year(c, pub):
    """pub: ISO date. Age floor is 0.5 years."""
    return round((c or 0) / max(0.5, (today() - date.fromisoformat(pub)).days / 365.25), 3)


# --- sources: each returns a list of raw records
# {title, authors, pub_date, venue, venue_type, issn[], source_stats, doi, arxiv_id, openalex_id, citations, oa, pdf_url, abstract}
def openalex_record(w):
    loc = w.get("primary_location") or {}
    src, best = loc.get("source") or {}, w.get("best_oa_location") or {}
    kind = {"journal": "journal", "conference": "conference"}.get(src.get("type"), "preprint")
    if kind == "preprint" and w.get("type") in ("proceedings-article", "conference-paper"):
        kind = "conference"
    inv = w.get("abstract_inverted_index") or {}
    words = sorted((p, t) for t, ps in inv.items() for p in ps)
    arx = next((clean_arxiv(l.get("landing_page_url")) for l in w.get("locations") or []
                if "arxiv.org" in (l.get("landing_page_url") or "")), None)
    return dict(title=w.get("title") or "", authors=[a["author"]["display_name"] for a in w.get("authorships") or []],
                pub_date=w.get("publication_date") or f"{w.get('publication_year') or 1900}-07-01",
                venue=src.get("display_name"), venue_type=kind, issn=src.get("issn") or [], source_id=src.get("id"),
                doi=clean_doi(w.get("doi")), arxiv_id=arx, openalex_id=(w.get("id") or "").rsplit("/", 1)[-1] or None,
                citations=w.get("cited_by_count") or 0, oa=bool((w.get("open_access") or {}).get("is_oa")),
                pdf_url=best.get("pdf_url"), abstract=" ".join(t for _, t in words), source_stats=w.get("_source_stats"))


def openalex_search(query, since, n, cfg, title_only=False):
    if f := fixtures():
        return [openalex_record(w) for w in json.loads((f / "openalex.json").read_text())["results"]]
    p = {"per-page": min(n, 100), **mailto(cfg)}
    if title_only:
        p["filter"] = "title.search:" + re.sub(r"[,:|!]", " ", query)
    else:
        p.update(search=query, filter=f"from_publication_date:{since}")
    return [openalex_record(w) for w in get("https://api.openalex.org/works", p).json()["results"]][:n]


def openalex_doi(doi, cfg):
    if f := fixtures():
        return next((r for r in openalex_search("", None, 0, cfg) if r["doi"] == doi), None)
    r = get(f"https://api.openalex.org/works/https://doi.org/{doi}", mailto(cfg))
    return openalex_record(r.json()) if r else None


def parse_arxiv(xml):
    ns = {"a": "http://www.w3.org/2005/Atom", "x": "http://arxiv.org/schemas/atom"}
    out = []
    for e in ET.fromstring(xml).findall("a:entry", ns):
        i = clean_arxiv(e.findtext("a:id", "", ns))
        if not i:
            continue
        out.append(dict(title=" ".join(e.findtext("a:title", "", ns).split()), authors=[a.findtext("a:name", "", ns) for a in e.findall("a:author", ns)],
                        pub_date=e.findtext("a:published", "", ns)[:10], venue="arXiv", venue_type="preprint", issn=[], source_id=None,
                        doi=clean_doi(e.findtext("x:doi", None, ns)), arxiv_id=i, openalex_id=None, citations=0, oa=True,
                        pdf_url=f"https://arxiv.org/pdf/{i}", abstract=" ".join(e.findtext("a:summary", "", ns).split()), source_stats=None))
    return out


def arxiv_search(query, since, n, cfg):
    if f := fixtures():
        return parse_arxiv((f / "arxiv.xml").read_text())
    q = " AND ".join(f"all:{w}" for w in re.findall(r"[\w\-]+", query))
    time.sleep(3)                                               # arXiv asks for one request every 3 s
    r = get("https://export.arxiv.org/api/query", {"search_query": q, "max_results": n, "sortBy": "relevance"})
    return [x for x in parse_arxiv(r.text) if x["pub_date"] >= since]


def arxiv_id(i):
    if f := fixtures():
        return next((r for r in parse_arxiv((f / "arxiv.xml").read_text()) if r["arxiv_id"] == i), None)
    time.sleep(3)
    return next(iter(parse_arxiv(get("https://export.arxiv.org/api/query", {"id_list": i}).text)), None)


def s2_search(query, since, n, cfg):
    if f := fixtures():
        data = json.loads((f / "s2.json").read_text()).get("data") or []
    else:
        key = os.environ.get("S2_API_KEY")
        r = get("https://api.semanticscholar.org/graph/v1/paper/search", {
            "query": query, "limit": min(n, 100), "publicationDateOrYear": f"{since}:",
            "fields": "title,authors,year,publicationDate,venue,publicationVenue,externalIds,citationCount,isOpenAccess,openAccessPdf,abstract"},
            {"x-api-key": key} if key else None)
        data = r.json().get("data") or [] if r else []
    out = []
    for p in data:
        ids, pv = p.get("externalIds") or {}, p.get("publicationVenue") or {}
        out.append(dict(title=p.get("title") or "", authors=[a["name"] for a in p.get("authors") or []],
                        pub_date=p.get("publicationDate") or f"{p.get('year') or 1900}-07-01", venue=p.get("venue") or None,
                        venue_type={"journal": "journal", "conference": "conference"}.get(pv.get("type"), "preprint"),
                        issn=[pv["issn"]] if pv.get("issn") else [], source_id=None, doi=clean_doi(ids.get("DOI")),
                        arxiv_id=clean_arxiv(ids.get("ArXiv")), openalex_id=None, citations=p.get("citationCount") or 0,
                        oa=bool(p.get("isOpenAccess")), pdf_url=(p.get("openAccessPdf") or {}).get("url") or None,
                        abstract=p.get("abstract") or "", source_stats=None))
    return out


def crossref_doi(doi):
    """{title, year, authors, venue} or None"""
    if f := fixtures():
        m = json.loads((f / "crossref.json").read_text()).get(doi)
    else:
        r = get(f"https://api.crossref.org/works/{doi}")
        m = r.json() if r else None
    if not m:
        return None
    m = m["message"]
    return dict(title=(m.get("title") or [""])[0], venue=(m.get("container-title") or [None])[0],
                year=((m.get("issued") or {}).get("date-parts") or [[None]])[0][0],
                authors=[" ".join(filter(None, [a.get("given"), a.get("family")])) for a in m.get("author") or []])


SOURCES = {"openalex": openalex_search, "arxiv": arxiv_search, "semantic_scholar": s2_search}
