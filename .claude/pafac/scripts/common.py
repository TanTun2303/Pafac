"""Small helpers shared by the pafac scripts (not a CLI)."""
import json, os, sys, tempfile
from datetime import datetime
from pathlib import Path
from config import PAFAC, ROOT

SCHEMAS = PAFAC / "schemas"


def now():
    return datetime.now().isoformat(timespec="seconds")


def die(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def read_json(p):
    return json.loads(Path(p).read_text())


def write_json(p, obj):
    """Atomic: temp file in the same directory, then rename."""
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=p.parent, prefix=f".{p.name}.")
    with os.fdopen(fd, "w") as f:
        json.dump(obj, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.chmod(tmp, 0o664)
    os.replace(tmp, p)


def read_jsonl(p):
    p = Path(p)
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def write_jsonl(p, rows):
    Path(p).write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def run_dir(arg):
    p = Path(arg)
    if not (p / "state.json").exists():
        die(f"not a pafac run (no state.json): {p}")
    return p
