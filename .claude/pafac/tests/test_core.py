import json, threading
import pytest
from conftest import sh, fx, FX, PAFAC
import config, state, validate

NAMES = sorted(p.name.split(".")[0] for p in (PAFAC / "schemas").glob("*.json"))


@pytest.mark.parametrize("n", NAMES)
def test_schema_fixtures(n):
    assert validate.errors(n, fx(n)) == []
    assert validate.errors(n, fx(n, "invalid"))


def test_config_merge():
    assert config.load(False)["debate"]["max_rounds"] == 10
    d = config.load(True)
    assert d["debate"]["max_rounds"] == 2 and d["debate"]["top_k"] == 5 and d["lit"]["min_verified_papers"] == 3


def test_config_cli():
    assert sh("config.py", "models.critic").stdout.strip() == "claude-fable-5-2"
    assert sh("config.py", "review.rounds", env={"PAFAC_DRYRUN": "1"}).stdout.strip() == "1"
    assert sh("config.py", "nope").returncode


def test_init_layout_and_inputs(tmp_path):
    inp = tmp_path / "in"; (inp / "dataset").mkdir(parents=True); (inp / "requirements.md").write_text("x")
    r = sh("state.py", "--runs-dir", tmp_path / "runs", "init", "--keywords", "A b-c d", "--inputs", inp)
    assert r.returncode == 0, r.stderr
    from pathlib import Path
    run = Path(r.stdout.strip())
    assert run.name.endswith("-a-b-c") and (run / "inputs/dataset").is_symlink() and (run / "inputs/requirements.md").exists()
    assert validate.check_step("S0", run) == []


def test_state_cli(run):
    s = lambda *a: sh("state.py", "--run", run, *a)
    assert s("set-next", "1L").returncode == 0 and s("get", "next").stdout.strip() == "1L"
    assert s("set-next", "9Z").returncode == 1 and s("get", "next").stdout.strip() == "1L"
    assert s("inc", "reexperiments").stdout.strip() == "1" and s("inc", "zzz").returncode
    s("add-gpu", "0.5"); s("add-gpu", "0.25")
    assert s("get", "budget.gpu_hours_used").stdout.strip() == "0.75"
    s("history", "1L", "ok", "--outputs", "a", "b")
    assert json.loads(s("get", "history").stdout)[0]["outputs"] == ["a", "b"]
    assert s("set", "selected_idea", "IDEA-1").returncode == 0 and s("set", "bogus", "1").returncode


def test_state_concurrent(run):
    def w():
        for _ in range(20):
            with state.edit(run) as s:
                s["counters"]["reexperiments"] += 1
    t = [threading.Thread(target=w) for _ in range(4)]
    [x.start() for x in t]; [x.join() for x in t]
    assert state.load(run)["counters"]["reexperiments"] == 80


def test_validate_cli(tmp_path):
    assert sh("validate.py", "paper", FX / "paper.valid.json").returncode == 0
    r = sh("validate.py", "paper", FX / "paper.invalid.json")
    assert r.returncode == 1 and "required" in r.stderr
    f = tmp_path / "p.jsonl"; f.write_text(json.dumps(fx("paper")) + "\n" + json.dumps(fx("paper", "invalid")) + "\n")
    assert ":2:" in sh("validate.py", "paper", f).stderr


def test_validate_steps_missing(run):
    for s in ["1L", "1A", "1Q", "2I", "2R", "2C", "G2", "2T", "G2C", "3S", "3W", "3A", "G3", "3T", "4W", "4R", "DONE", "??"]:
        assert validate.check_step(s, run), s


def test_log_decision(run):
    sh("log_decision.py", "E", "chose\nx", "--run", run)
    assert (run / "decisions.log").read_text().strip().endswith("E\tchose x")


@pytest.mark.parametrize("txt,want", [
    ("# R\nKeywords: ROS2 security, flow", "ROS2 security, flow"), ("**Keywords:** a b, c", "a b, c"), ("- keyword: x", "x"),
    ("## Keywords\n\n- a b\n- c\n\nTopic: z", "a b, c"), ("## Keywords\na, b\n## Next\nc", "a, b"),
    ("Topic: keywords matter", ""), ("<!-- Keywords: old -->\nTopic", "")])
def test_keywords_from_requirements(tmp_path, txt, want):
    (tmp_path / "requirements.md").write_text(txt)
    assert state.keywords_from(tmp_path) == want
    r = sh("state.py", "--runs-dir", tmp_path / "runs", "init", "--inputs", tmp_path)
    assert (r.returncode == 0) == bool(want), r.stderr
