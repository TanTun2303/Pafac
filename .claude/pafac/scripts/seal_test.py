#!/usr/bin/env python3
"""Seal held-out data: seal RUN --src <paths...> --protocol <id>. Moves files into RUN/sealed/<protocol>/ (read-only)
and records sha256 in sealed/MANIFEST.json. Files outside the run are the user's originals: they are refused
unless --copy-external, which copies them and records that the original stays readable."""
import argparse, os, shutil
from pathlib import Path
from common import die, now, read_json, run_dir, write_json
from hash_lock import sha
from log_decision import log


def seal(run, srcs, protocol, copy_external=False):
    run = Path(run).resolve()
    dst = run / "sealed" / protocol
    mf = run / "sealed/MANIFEST.json"
    man = read_json(mf) if mf.exists() else {"files": []}
    if any(f["protocol"] == protocol for f in man["files"]):
        die(f"protocol {protocol} is already sealed; reuse it, re-sealing is not allowed")
    srcs = [Path(s) for s in srcs]
    for s in srcs:
        if not s.exists():
            die(f"missing: {s}")
    ext = [s for s in srcs if not s.resolve().is_relative_to(run)]
    if ext and not copy_external:
        die(f"outside the run directory: {', '.join(map(str, ext))}. Write the held-out part inside the run first, "
            "or pass --copy-external.")
    if len({s.name for s in srcs}) != len(srcs):
        die("two sources have the same name")
    dst.mkdir(parents=True)
    for s in srcs:
        if s in ext:
            (shutil.copytree if s.is_dir() else shutil.copy2)(s.resolve(), dst / s.name)
        else:
            shutil.move(str(s), dst / s.name)
    for p in sorted(dst.rglob("*")):
        if p.is_file():
            man["files"].append({"path": str(p.relative_to(run / "sealed")), "sha256": sha(p), "protocol": protocol,
                                 "ts": now(), "external_original": bool(ext)})
            p.chmod(0o444)
    write_json(mf, man)
    log(run, "seal_test", f"sealed {protocol}: {len(srcs)} source(s)" +
        (f"; originals still readable outside the run: {', '.join(map(str, ext))}" if ext else ""))


def check(run):
    """Problems with the sealed files, as a list."""
    d = Path(run) / "sealed"
    if not (d / "MANIFEST.json").exists():
        return ["sealed/MANIFEST.json missing: nothing was sealed"]
    return [f"sealed/{f['path']}: changed or missing" for f in read_json(d / "MANIFEST.json")["files"]
            if not (d / f["path"]).exists() or sha(d / f["path"]) != f["sha256"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", choices=["seal"]); ap.add_argument("run")
    ap.add_argument("--src", nargs="+", required=True); ap.add_argument("--protocol", required=True)
    ap.add_argument("--copy-external", action="store_true")
    a = ap.parse_args()
    seal(run_dir(a.run), a.src, a.protocol, a.copy_external)
    print("sealed")


if __name__ == "__main__":
    main()
