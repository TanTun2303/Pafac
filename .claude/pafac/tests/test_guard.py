import json
import pytest
from conftest import sh

S = ".claude/pafac/scripts"
R = "runs/r1"


@pytest.fixture
def root(tmp_path):
    for d in ("sealed/P-1", "gates", "03_exp/code", "02_ideas", "review", "04_paper"):
        (tmp_path / R / d).mkdir(parents=True)
    (tmp_path / R / "sealed/P-1/t.npz").write_text("x")
    (tmp_path / R / "03_exp/code/harness.py").write_text("x"); (tmp_path / R / "03_exp/code/harness.py.sha256").write_text("x")
    return tmp_path


def guard(root, tool, agent=None, **inp):
    h = {"tool_name": tool, "tool_input": inp, "cwd": str(root), **({"agent_type": agent} if agent else {})}
    r = sh("guard.py", stdin=json.dumps(h))
    assert r.returncode in (0, 2), r.stderr
    assert r.returncode == 0 or "pafac guard" in r.stderr
    return r.returncode == 2


@pytest.mark.parametrize("tool,inp", [
    ("Read", {"file_path": f"{R}/sealed/P-1/t.npz"}), ("Read", {"file_path": f"{R}/03_exp/../sealed/P-1/t.npz"}),
    ("Glob", {"pattern": f"{R}/sealed/**"}), ("Glob", {"pattern": "*", "path": f"{R}/sealed"}), ("Grep", {"pattern": "x", "path": f"{R}/sealed"}),
    ("Grep", {"pattern": "x", "path": R}), ("Grep", {"pattern": "x", "path": "runs"}),
    ("Write", {"file_path": f"{R}/gates/G3_write.json"}), ("Edit", {"file_path": f"{R}/03_exp/task_v1.md"}), ("MultiEdit", {"file_path": f"{R}/03_exp/task_v2.json"}),
    ("Write", {"file_path": f"{R}/03_exp/task_v1.sha256"}), ("Edit", {"file_path": f"{R}/03_exp/code/harness.py"}), ("Write", {"file_path": f"{R}/sealed/x"})])
def test_blocked_files(root, tool, inp):
    assert guard(root, tool, **inp)


@pytest.mark.parametrize("cmd", [
    f"cat {R}/sealed/P-1/t.npz", f"cd {R} && ls sealed/", f"cd {R} && ls sealed", f"ls {R}/sealed", f"python x.py --data {R}/sealed/P-1",
    f"bash {S}/pafac_run_test.sh {R} && cat {R}/sealed/P-1/t.npz", f"bash {S}/pafac_run_test.sh {R}/sealed/ extra",
    f"echo '{{}}' > {R}/gates/G3_write.json", f"echo x >> {R}/03_exp/task_v1.md", f"cp a.md {R}/03_exp/task_v1.md", f"mv {R}/gates/a /tmp/b", f"rm {R}/03_exp/task_v1.sha256",
    f"sed -i 's/a/b/' {R}/03_exp/task_v1.json", f"chmod u+w {R}/03_exp/code/harness.py", f"echo x | tee {R}/gates/x.json", f"cd {R}/03_exp/code; rm -f harness.py",
    f"rtk rm {R}/gates/x", f"rm -rf {R}", f"chmod -R u+w {R}/03_exp", f"python {S}/state.py show > {R}/gates/x", f"python {S}/state.py get $(rm {R}/gates/x)",
    f"true\nrm {R}/gates/x", f"python evil/gate.py; rm {R}/gates/x", f"echo \"oops > {R}/gates/x"])
def test_blocked_bash(root, cmd):
    assert guard(root, "Bash", command=cmd)


@pytest.mark.parametrize("cmd", [
    f"bash {S}/pafac_run_test.sh {R}", f"PAFAC_DRYRUN=1 bash {S}/pafac_run_test.sh {R}", f".venv/bin/python {S}/gate.py record {R} G2_pick '{{\"idea_id\":\"IDEA-101\"}}'",
    f".venv/bin/python {S}/hash_lock.py lock {R}/03_exp/code/eval_test.py", f".venv/bin/python {S}/seal_test.py seal {R} --src {R}/03_exp/code/data/test.npz --protocol P-1",
    f".venv/bin/python {S}/state.py --run {R} show", f".venv/bin/python {S}/log_decision.py E 'test split is sealed now' --run {R}", f"cat {R}/03_exp/task_v1.md", f"cp {R}/03_exp/task_v1.md /tmp/x",
    f"ls {R}/gates", f"python {R}/03_exp/code/eval_test.py --sealed /tmp/fake --out /tmp/o.json", f"rm {R}/03_exp/code/tmp.txt", "echo hi > /dev/null 2>&1", f"python x.py > {R}/03_exp/logs/a.log 2>&1",
    f"cat {R}/03_exp/code/harness.py | head", f"sha256sum -c {R}/03_exp/code/harness.py.sha256"])
def test_allowed_bash(root, cmd):
    assert not guard(root, "Bash", command=cmd)


def test_allowed_files(root):
    assert not guard(root, "Read", file_path=f"{R}/03_exp/task_v1.md") and not guard(root, "Read", file_path=f"{R}/gates/G2_pick.json")
    assert not guard(root, "Write", file_path=f"{R}/03_exp/task_draft.md") and not guard(root, "Write", file_path=f"{R}/03_exp/code/run.py")
    assert not guard(root, "Grep", pattern="x", path=f"{R}/03_exp") and not guard(root, "Grep", pattern="x")


def test_agent_scopes(root):
    g = lambda a, p: guard(root, "Write", a, file_path=f"{R}/{p}")
    assert g("pafac-reviewer-lead", "04_paper/main.tex") and not g("pafac-reviewer-lead", "review/cycle_1/round_1/meta.json")
    assert g("pafac-ideator", "03_exp/code/x.py") and not g("pafac-idea-critic", "03_exp/task_draft.md") and not g("pafac-idea-impact", "02_ideas/ideas_ranked.md")
    assert not g("pafac-experimenter", "03_exp/code/x.py") and g("pafac-experimenter", "gates/x.json")
    assert guard(root, "Bash", "pafac-experimenter", command=f"bash {S}/pafac_run_test.sh {R}")


def test_garbage_input_is_ignored():
    assert sh("guard.py", stdin="not json").returncode == 0
