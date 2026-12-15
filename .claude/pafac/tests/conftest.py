import json, os, subprocess, sys
from pathlib import Path
import pytest

PAFAC = Path(__file__).resolve().parent.parent
SCRIPTS = PAFAC / "scripts"
FX = Path(__file__).parent / "fixtures"
sys.path.insert(0, str(SCRIPTS))


def sh(script, *args, env=None, stdin=None):
    cmd = ["bash"] if script.endswith(".sh") else [sys.executable]
    return subprocess.run([*cmd, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True,
                          input=stdin, env={**os.environ, **(env or {})})


def fx(name, kind="valid"):
    return json.loads((FX / f"{name}.{kind}.json").read_text())


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for k in ("PAFAC_DRYRUN", "PAFAC_FIXTURES", "PAFAC_RUN", "PAFAC_RUNS"):
        monkeypatch.delenv(k, raising=False)


@pytest.fixture
def run(tmp_path):
    import state
    return state.init("r1", "toy noise digits", None, False, tmp_path / "runs")
