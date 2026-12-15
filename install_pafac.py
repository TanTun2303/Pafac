#!/usr/bin/env python3
"""Install or update pafac in another workspace: python3 install_pafac.py <folder>

Copies the agents, skills and .claude/pafac, adds the guard hook to .claude/settings.json and creates .venv.
Running it again updates pafac. It keeps the folder's config.yaml, venue data, other settings and runs/."""
import argparse, json, os, shutil, subprocess, sys
from pathlib import Path

SRC = Path(__file__).resolve().parent / ".claude"
DEPS = "requests pyyaml jsonschema pymupdf numpy scipy scikit-learn bibtexparser rapidfuzz pytest matplotlib".split()
IMPORTS = "import requests, yaml, jsonschema, pymupdf, numpy, scipy, sklearn, bibtexparser, rapidfuzz, matplotlib"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", type=Path)
    root = ap.parse_args().folder.expanduser().resolve()
    if not root.is_dir():
        sys.exit(f"no such folder: {root}")
    dst = root / ".claude"
    if dst.resolve() == SRC:
        sys.exit("that is the source folder; pafac is already there")

    # --- all checks before any change
    skills = sorted(p.parent for p in SRC.glob("skills/*/SKILL.md"))
    agents = sorted(SRC.glob("agents/pafac-*.md"))
    clash = [s.name for s in skills if (f := dst / "skills" / s.name / "SKILL.md").exists() and "pafac" not in f.read_text()]
    if clash:
        sys.exit(f"nothing changed: {dst}/skills already has other skills with these names: {', '.join(clash)}")
    sf = dst / "settings.json"
    try:
        settings = json.loads(sf.read_text()) if sf.exists() else {}
    except ValueError as e:
        sys.exit(f"nothing changed: {sf} is not valid JSON: {e}")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}        # ROS packages would hide missing ones
    py = root / ".venv/bin/python"
    own_venv = (root / ".venv").exists()
    if own_venv and subprocess.run([py, "-c", IMPORTS], env=env, capture_output=True).returncode:
        sys.exit(f"nothing changed: {root}/.venv exists but lacks pafac's packages. To add them to it, run:\n"
                 f"  {py} -m pip install {' '.join(DEPS)}\nthen run this again.")

    # --- copy
    (dst / "agents").mkdir(parents=True, exist_ok=True)
    for a in agents:
        shutil.copy2(a, dst / "agents" / a.name)
    for s in skills:
        shutil.copytree(s, dst / "skills" / s.name, dirs_exist_ok=True)
    keep = (dst / "pafac/config.yaml").exists()

    def skip(d, names):
        out = {n for n in names if n in ("__pycache__", "tests")}
        return out | ({"config.yaml"} & set(names) if keep and Path(d) == SRC / "pafac" else set())
    shutil.copytree(SRC / "pafac", dst / "pafac", dirs_exist_ok=True, ignore=skip)

    hook = json.loads((SRC / "settings.json").read_text())["hooks"]["PreToolUse"][0]
    pre = settings.setdefault("hooks", {}).setdefault("PreToolUse", [])
    if "pafac/scripts/guard.py" not in json.dumps(pre):
        if sf.exists():
            shutil.copy2(sf, sf.with_name("settings.json.before-pafac"))
        pre.append(hook)
        sf.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n")

    (root / "runs").mkdir(exist_ok=True)
    gi = root / ".gitignore"
    if gi.exists() or (root / ".git").exists():
        old = gi.read_text() if gi.exists() else ""
        add = [x for x in ("runs/", ".venv/") if x not in old.split()]
        if add:
            gi.write_text(old + ("\n" if old and not old.endswith("\n") else "") + "\n".join(add) + "\n")

    # --- venv
    if not own_venv:
        print("creating .venv and installing packages (takes a while) ...", flush=True)
        subprocess.run([sys.executable, "-m", "venv", root / ".venv"], check=True, env=env)
        subprocess.run([py, "-m", "pip", "install", "-q", *DEPS], check=True, env=env)
    subprocess.run([py, "-c", IMPORTS], check=True, env=env)
    subprocess.run([py, dst / "pafac/scripts/sync_models.py"], check=True, env=env)     # the folder's own config decides the models
    print(f"\npafac installed in {root} (config.yaml {'kept' if keep else 'new'}).\n"
          f"Next: cd {root} && claude, then /pafac start (keywords from requirements.md) or /pafac start <keywords>")


if __name__ == "__main__":
    main()
