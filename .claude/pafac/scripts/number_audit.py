#!/usr/bin/env python3
r"""Audit numbers in 04_paper/**/*.tex. Output JSON {pass, mismatches[], allowed[]}.
(a) Every \Num... macro used must exist in numbers.tex.
(b) In tables, the abstract, and sections titled Results / Experiments / Evaluation, a numeric literal that is not a
macro, year, citation, reference, length or index is a mismatch. A setup constant (e.g. a learning rate) can be
whitelisted with a trailing comment `% audit-ok: <reason>`; those lines go to `allowed` for the reviewer to check."""
import argparse, json, re
from pathlib import Path

SEC = re.compile(r"\\section\*?\s*(?:\[[^\]]*\])?\{([^}]*)\}")
RESULT = re.compile(r"result|experiment|evaluation|ablation", re.I)
ENV = re.compile(r"\\(begin|end)\{(table\*?|tabular[x*]?|longtable|abstract)\}")
DROP = [
    r"\\(?:begin|end)\{tabular[x*]?\}(?:\[[^\]]*\])?(?:\{\\?[a-z]*width\})?(?:\{(?:[^{}]|\{[^{}]*\})*\})?",
    r"\\(?:[a-zA-Z]*cite[a-zA-Z]*|(?:[a-zA-Z]*ref)|label|input|include|includegraphics|url|href|bibliography\w*|setlength|vspace|hspace|cmidrule|cline|resizebox|begin|end|usepackage)\*?(?:\([^)]*\))?(?:\[[^\]]*\])*(?:\{[^{}]*\})?",
    r"\\multi(?:column|row)\{[^}]*\}\{[^}]*\}",
    r"-?\d*\.?\d+\s*\\(?:textwidth|linewidth|columnwidth|textheight)",
    r"-?\d*\.?\d+\s*(?:pt|em|ex|cm|mm|in)\b",
    r"\b(?:Table|Figure|Fig\.|Section|Sec\.|Algorithm|Equation|Eq\.|Appendix|RQ|Step)[~\s]*\(?\d+(?:\.\d+)*\)?",
    r"\b(?:19|20)\d\d\b",
]
NUM = re.compile(r"(?<![A-Za-z_\\\d.])\d+(?:[.,]\d+)*(?![A-Za-z\d])|(?<![A-Za-z\d])\.\d+")


def audit(paper):
    paper = Path(paper)
    macros = set(re.findall(r"\\newcommand\{\\(Num[A-Za-z]+)\}", (paper / "numbers.tex").read_text())) \
        if (paper / "numbers.tex").exists() else set()
    bad, ok = [], []
    for f in sorted(paper.rglob("*.tex")):
        if f.name == "numbers.tex":
            continue
        depth, insec = 0, False
        for i, line in enumerate(f.read_text().splitlines(), 1):
            m = re.search(r"(?<!\\)%(.*)$", line)
            comment, code = (m[1], line[:m.start()]) if m else ("", line)
            where = f"{f.relative_to(paper)}:{i}"
            for u in re.findall(r"\\(Num[A-Za-z]+)", code):
                if u not in macros:
                    bad.append({"where": where, "kind": "unknown_macro", "text": f"\\{u}"})
            if s := SEC.search(code):
                insec = bool(RESULT.search(s[1]))
                code = code.replace(s[0], "")
            envs = [e[0] for e in ENV.findall(code)]
            active = insec or depth > 0 or "begin" in envs
            depth = max(0, depth + envs.count("begin") - envs.count("end"))
            if not active:
                continue
            for d in DROP:
                code = re.sub(d, " ", code)
            for n in NUM.findall(code):
                rec = {"where": where, "kind": "literal", "text": n}
                (ok if "audit-ok:" in comment else bad).append(
                    {**rec, "reason": comment.split("audit-ok:")[1].strip()} if "audit-ok:" in comment else rec)
    return {"pass": not bad, "mismatches": bad, "allowed": ok}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run"); a = ap.parse_args()
    r = audit(Path(a.run) / "04_paper")
    print(json.dumps(r, indent=1)); raise SystemExit(not r["pass"])


if __name__ == "__main__":
    main()
