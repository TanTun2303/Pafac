#!/usr/bin/env python3
"""Assemble FINAL_REPORT.md, review/scorecard.json, review/review_history.md and review/venue.md from the run files."""
import argparse
from common import read_json, run_dir, write_json
import state

CR = ("novelty", "soundness", "clarity", "significance", "reproducibility", "overall")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run"); run = run_dir(ap.parse_args().run)
    s, rev = state.load(run), run / "review"
    metas = sorted((read_json(p) for p in rev.glob("cycle_*/round_*/meta.json")), key=lambda m: (m["cycle"], m["round"]))
    last = metas[-1] if metas else None
    write_json(rev / "scorecard.json", {
        "rounds": [{k: m[k] for k in ("cycle", "round", "scores", "decision")} for m in metas],
        "final_decision": last and last["decision"], "test_evaluations": s["counters"]["test_evaluations"],
        "gpu_hours_used": s["budget"]["gpu_hours_used"]})
    table = "| Cycle | Round | " + " | ".join(CR) + " | decision |\n|" + "---|" * 9 + "\n" + "".join(
        f"| {m['cycle']} | {m['round']} | " + " | ".join(str(m["scores"][k]) for k in CR) + f" | {m['decision']} |\n" for m in metas)
    hist = ["# Review history\n", table if metas else "No review rounds were run.\n"]
    for m in metas:
        hist.append(f"\n## Cycle {m['cycle']}, round {m['round']}: {m['decision']}\n")
        hist += [f"- **{i['id']}** [{i['level']}/{i['severity']}, {i['source']}] {i['location']}: {i['description']} "
                 f"Action: {i['required_action']}\n" for i in m["issues"]] or ["No issues.\n"]
    (rev / "review_history.md").write_text("".join(hist))
    ven = ["# Venue suggestions (advisory)\n\nBased on scope fit only. They say nothing about the chance of acceptance.\n\n"]
    ven += [f"- **{v['venue']}** ({v['type']}{', ' + v['tier'] if v.get('tier') else ''}): {v['fit_reason']}\n"
            for v in (last["venue_suggestions"] if last else [])] or ["None.\n"]
    (rev / "venue.md").write_text("".join(ven))
    c = s["counters"]
    issues = [f"- {i if isinstance(i, str) else i['id'] + ' [' + i['level'] + '/' + i['severity'] + ']: ' + i['description']}\n"
              for i in s["open_issues"]] or ["None.\n"]
    art = [p for p in ("04_paper/main.pdf", "01_lit/literature_review.md", "02_ideas/ideas_ranked.md", "03_exp/report.md",
                       "review/review_history.md", "review/venue.md", "review/scorecard.json") if (run / p).exists()]
    (run / "FINAL_REPORT.md").write_text(
        f"# Final report: {s['slug']}\n\n- **Keywords:** {s['keywords']}\n- **Dry run:** {s['dryrun']}\n"
        f"- **Idea:** {s['selected_idea']} (task v{s['task_version']})\n"
        f"- **Final decision (internal review):** {last['decision'] if last else 'no paper written'}\n"
        f"- **GPU-h used:** {s['budget']['gpu_hours_used']:.3f} of {s['budget']['run_cap']}\n"
        f"- **Test evaluations:** {c['test_evaluations']}\n- **Loop-backs:** {c['idea_changes']} idea change(s), "
        f"{c['reexperiments']} re-experiment(s)\n\n## Scores\n{table if metas else 'None.'}\n## Open issues\n{''.join(issues)}\n"
        f"## Files\n" + "".join(f"- `{p}`\n" for p in art))
    print(run / "FINAL_REPORT.md")


if __name__ == "__main__":
    main()
