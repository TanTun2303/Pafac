# Venue rankings (optional)

Without these files, venues are tiered by a proxy from OpenAlex (`rank_source: proxy`).

| File | Where to get it | Format expected |
|---|---|---|
| `sjr.csv` | https://www.scimagojr.com/journalrank.php, "Download data" | As exported: `;` separated, with `Title`, `Issn`, `SJR Best Quartile` |
| `core.csv` | https://portal.core.edu.au/conf-ranks/, "Export" | As exported: no header, comma separated, columns id, title, acronym, source, rank |

Tiers: `T1` = SJR Q1 or CORE A*/A, `T2` = Q2 or B, `T3` = the rest. Proxy: `T1` if 2-year mean citedness >= 4 and h-index >= 50, `T2` if citedness >= 2, else `T3`.
