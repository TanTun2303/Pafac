"""Agents and skills: frontmatter, models, and references to files that exist."""
import re
import pytest, yaml
from conftest import PAFAC, SCRIPTS

C = PAFAC.parent
SK = sorted(C.glob("skills/*/SKILL.md")); AG = sorted(C.glob("agents/pafac-*.md"))
fm = lambda p: yaml.safe_load(p.read_text().split("---\n")[1])


def test_counts():
    assert len(SK) == 25 and len(AG) == 9


@pytest.mark.parametrize("p", SK + AG, ids=lambda p: p.parent.name if p.name == "SKILL.md" else p.stem)
def test_frontmatter_and_refs(p):
    f = fm(p); t = p.read_text()
    assert f["name"] == (p.parent.name if p.name == "SKILL.md" else p.stem) and re.fullmatch(r"[a-z0-9-]+", f["name"]) and f["description"]
    for s in re.findall(r"\b([a-z_]+\.(?:py|sh))\b", t):
        assert (SCRIPTS / s).exists() or (PAFAC / "templates" / s).exists() or s in ("harness.py", "eval_val.py", "eval_test.py", "test_harness.py"), s
    for s in re.findall(r"\.claude/pafac/(templates/[\w/.]+\w)", t):
        assert (PAFAC / s).exists(), s


def test_agent_skills_and_tools():
    names = {p.parent.name for p in SK}
    for p in AG:
        f = fm(p)
        assert set(f["skills"]) <= names and {"pafac-contract", "evidence-citation"} <= set(f["skills"]), p
    used = {s for p in AG for s in fm(p)["skills"]}
    assert names - used == {"pafac"}


def test_models():
    m = {p.stem: fm(p)["model"] for p in AG}
    crit = {"pafac-idea-critic", "pafac-reviewer-lead"}
    assert all(v == ("claude-fable-5-2" if k in crit else "claude-opus-5-5") for k, v in m.items())
