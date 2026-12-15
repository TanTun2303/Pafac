#!/usr/bin/env python3
"""Hash locks. lock <file> writes <file>.sha256 and makes the file read-only. verify <file> checks it.
freeze-task RUN copies task_draft.* to the next task_v<n>.* with one task_v<n>.sha256 covering both files."""
import argparse, hashlib, shutil
from pathlib import Path
from common import die, read_json, run_dir
import state
from validate import check_step


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lockfile(f):
    f = Path(f)
    own = f.with_name(f.name + ".sha256")
    return own if own.exists() else f.with_suffix(".sha256")


def lock(files, out):
    if out.exists():
        die(f"already locked: {out}")
    out.write_text("".join(f"{sha(f)}  {f.name}\n" for f in files))
    for p in [*files, out]:
        p.chmod(0o444)


def verify(f):
    f, lf = Path(f), lockfile(f)
    if not f.exists():
        return f"{f}: missing"
    if not lf.exists():
        return f"{f}: not locked"
    want = dict(reversed(l.split("  ", 1)) for l in lf.read_text().splitlines())
    return None if want.get(f.name) == sha(f) else f"{f}: hash mismatch (file changed after locking)"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", choices=["lock", "verify", "freeze-task"]); ap.add_argument("path")
    a = ap.parse_args()
    f = Path(a.path)
    if a.cmd == "lock":
        if not f.is_file():
            die(f"no such file: {f}")
        lock([f], f.with_name(f.name + ".sha256"))
        print(sha(f))
    elif a.cmd == "verify":
        e = verify(f)
        print(e or "OK")
        raise SystemExit(bool(e))
    else:
        run = run_dir(a.path)
        if errs := check_step("2T", run):
            die("\n".join(errs))
        n, d = state.load(run)["task_version"] + 1, run / "03_exp"
        files = [d / f"task_v{n}.md", d / f"task_v{n}.json"]
        for x in files:
            if x.exists():
                die(f"exists: {x}")
            shutil.copy(d / f"task_draft{x.suffix}", x)
        lock(files, d / f"task_v{n}.sha256")
        with state.edit(run) as s:
            s["task_version"] = n
        print(files[0])


if __name__ == "__main__":
    main()
