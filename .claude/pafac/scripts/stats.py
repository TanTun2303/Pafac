#!/usr/bin/env python3
"""Per-seed results -> summary (mean, sample std, bootstrap 95% CI), paired tests, Holm. Writes the results schema.
Input: a directory of run files {"config","seed","metrics":{name:value}}, or one JSON {config:{seed:{metric:value}}}.
Config names: `baseline`, `method`, `ablation_<name>`. The method is tested against every other config."""
import argparse
from pathlib import Path
import numpy as np
from scipy import stats as st
from common import die, read_json, write_json
from validate import errors


def collect(src):
    src = Path(src)
    if src.is_file():
        return read_json(src)
    out = {}
    for f in sorted(src.glob("*.json")):
        r = read_json(f)
        seeds = out.setdefault(r["config"], {})
        if str(r["seed"]) in seeds:
            die(f"duplicate result for {r['config']} seed {r['seed']}: {f}")
        seeds[str(r["seed"])] = r["metrics"]
    return out


def ci(x, B=10_000):
    rng = np.random.default_rng(0)
    return np.percentile(rng.choice(x, (B, len(x))).mean(1), [2.5, 97.5])


def paired(a, b):
    """(test name, p). t-test by default; Wilcoxon when Shapiro rejects normality and n >= 6
    (below 6 pairs a two-sided Wilcoxon cannot reach p < 0.05)."""
    d = np.asarray(a) - np.asarray(b)                 # (n_seeds,)
    if len(d) < 2:
        return "none (n < 2)", None
    if np.ptp(d) < 1e-12:
        return ("none (identical)", 1.0) if abs(d[0]) < 1e-12 else ("none (constant difference)", None)
    if len(d) >= 6 and st.shapiro(d).pvalue < 0.05:
        return "wilcoxon", float(st.wilcoxon(d).pvalue)
    return "paired t-test", float(st.ttest_rel(a, b).pvalue)


def holm(ps):
    out, idx, run = [None] * len(ps), sorted((i for i, p in enumerate(ps) if p is not None), key=lambda i: ps[i]), 0.0
    for k, i in enumerate(idx):
        run = max(run, min(1.0, (len(idx) - k) * ps[i]))
        out[i] = run
    return out


def build(per_seed, split, method="method", paper_reported=None):
    summary, tests = {}, []
    for c, seeds in per_seed.items():
        names = sorted({m for v in seeds.values() for m in v})
        summary[c] = {}
        for m in names:
            x = np.array([v[m] for v in seeds.values() if m in v], float)
            if not np.isfinite(x).all():
                die(f"non-finite value: {c} / {m}")
            lo, hi = ci(x)
            summary[c][m] = {"mean": float(x.mean()), "std": float(x.std(ddof=1)) if len(x) > 1 else 0.0,
                             "ci95_low": float(lo), "ci95_high": float(hi), "n": len(x)}
    for c in per_seed:
        if c == method or method not in per_seed:
            continue
        for m in sorted(set(summary[method]) & set(summary[c])):
            s = [k for k in per_seed[method] if m in per_seed[method][k] and m in per_seed[c].get(k, {})]
            a, b = [per_seed[method][k][m] for k in s], [per_seed[c][k][m] for k in s]
            name, p = paired(a, b)
            tests.append({"metric": m, "comparison": f"{method} vs {c}", "test": name, "n_pairs": len(s), "p_raw": p,
                          "effect": float(np.mean(a) - np.mean(b)) if s else None})
    for t, p in zip(tests, holm([t["p_raw"] for t in tests])):
        t["p_holm"] = p
    r = {"split": split, "configs": list(per_seed), "per_seed": per_seed, "summary": summary, "tests": tests}
    if paper_reported:
        r["paper_reported"] = paper_reported
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in", dest="src", required=True); ap.add_argument("--split", choices=["val", "test"], required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--method", default="method")
    ap.add_argument("--paper-reported", help='JSON file {"metric": value} from the baseline paper')
    a = ap.parse_args()
    per = collect(a.src)
    if not per:
        die(f"no results in {a.src}")
    r = build(per, a.split, a.method, read_json(a.paper_reported) if a.paper_reported else None)
    if e := errors("results", r):
        die("\n".join(e))
    write_json(a.out, r)


if __name__ == "__main__":
    main()
