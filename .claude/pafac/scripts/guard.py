#!/usr/bin/env python3
"""PreToolUse hook. Exit 2 blocks the call; stderr tells Claude why.
Protects runs/*/sealed, runs/*/gates, frozen tasks, *.sha256 and hash-locked files; limits where reviewers and idea agents write.
It prevents accidents. It is not a security boundary: an agent that tries hard can get around a command check."""
import json, os, re, shlex, sys
from pathlib import Path

TRUSTED = {"gate.py", "hash_lock.py", "seal_test.py", "state.py"}
MUTATE_ALL = {"mv", "rm", "chmod", "chown", "tee", "truncate", "touch", "unlink", "shred", "rmdir", "ln"}
MUTATE_LAST = {"cp", "install", "rsync"}
WRITE_ONLY = {  # agent -> allowed paths inside a run
    "pafac-reviewer-lead": r"review/", "pafac-reviewer": r"review/",
    **{a: r"(02_ideas/|03_exp/task_draft\.)" for a in ("pafac-ideator", "pafac-idea-critic", "pafac-idea-impact")}}
SEALED = re.compile(r"(^|/)runs/[^/]+/sealed(/|$)")
PROTECTED = re.compile(r"(^|/)runs/[^/]+/(gates(/|$)|03_exp/task_v[^/]*\.(md|json)$)|\.sha256$")


def block(msg):
    print(f"pafac guard: {msg}", file=sys.stderr)
    sys.exit(2)


def norm(p, cwd):
    return os.path.normpath(os.path.join(cwd, os.path.expanduser(str(p))))


def protected(p):
    if PROTECTED.search(p):
        return "gates/, frozen tasks and *.sha256 are written only by the pafac scripts"
    if os.path.exists(p + ".sha256"):
        return "this file is hash-locked"


def check_write(p, agent):
    if SEALED.search(p):
        block(f"sealed/ is off limits ({p}). Only pafac_run_test.sh may use it, after G3.")
    if why := protected(p):
        block(f"cannot write {p}: {why}.")
    m = re.search(r"(?:^|/)runs/[^/]+/(.*)$", p)
    if agent in WRITE_ONLY and m and not re.match(WRITE_ONLY[agent], m[1]):
        block(f"{agent} may not write {p}.")


def segments(cmd):
    """Split a command line into [(argv, redirect targets)]. Raises ValueError on unbalanced quotes."""
    lex = shlex.shlex(cmd, posix=True, punctuation_chars=";&|()<>\n")
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t", True, ""
    out, argv, red, want = [], [], [], None
    for t in lex:
        if t and set(t) <= set(";&|()<>\n"):
            if ">" in t:
                want = True
            elif "<" in t:
                want = False
            else:
                out.append((argv, red)); argv, red, want = [], [], None
        elif want is not None:
            if want and not t.isdigit() and t != "-":
                red.append(t)
            want = None
        else:
            argv.append(t)
    return [s for s in out + [(argv, red)] if s[0] or s[1]]


def program(argv):
    """argv without env assignments, rtk/nohup/env-style prefixes and the interpreter."""
    a = list(argv)
    while a and (re.match(r"^\w+=", a[0]) or os.path.basename(a[0]) in ("env", "nohup", "setsid", "time", "command", "rtk", "proxy", "sudo")):
        a.pop(0)
    if len(a) > 1 and re.fullmatch(r"(python[\d.]*|bash|sh)", os.path.basename(a[0])) and not a[1].startswith("-"):
        a.pop(0)
    return a


def check_bash(cmd, cwd, agent):
    subst = "$(" in cmd or "`" in cmd
    try:
        segs = segments(cmd)
    except ValueError:
        segs = None
    ours = lambda p: re.search(r"(^|/)\.claude/pafac/scripts/[^/]+$", norm(p, cwd))
    if segs and len(segs) == 1 and not segs[0][1] and not subst:
        a = program(segs[0][0])
        if len(a) == 2 and os.path.basename(a[0]) == "pafac_run_test.sh" and ours(a[0]):
            if agent:
                block("only the orchestrator runs the test evaluation.")
            return
    if re.search(r"pafac_run_test\.sh\s+\S*runs/", cmd) and agent:
        block("only the orchestrator runs the test evaluation.")
    if re.search(r"(?<![\w-])sealed/|runs/[^\s/'\"]+/sealed\b", cmd):
        block("the command touches sealed/. Only pafac_run_test.sh may use it, after G3. To write a file that mentions the path, use the Write tool.")
    if segs is None:                                              # cannot parse: fall back to text
        if re.search(r"(>|\b(mv|cp|rm|sed\s+-i|chmod|tee)\b)[^\n;|&]*(/gates/|task_v\d|\.sha256)", cmd):
            block("the command seems to write to a protected path, and its quoting cannot be parsed.")
        return
    for argv, red in segs:
        for t in red:
            if t != "/dev/null":
                check_write(norm(t, cwd), agent)
        a = program(argv)
        if not a:
            continue
        name = os.path.basename(a[0])
        if name == "cd" and len(a) > 1:
            cwd = norm(a[1], cwd)
            if SEALED.search(cwd):
                block("sealed/ is off limits.")
            continue
        if name in TRUSTED and ours(a[0]) and not subst:
            continue
        args = [x for x in a[1:] if not x.startswith("-")]
        if any(SEALED.search(norm(x, cwd)) for x in args):
            block("the command touches sealed/.")
        if name in MUTATE_ALL or name == "sed" and any(re.match(r"-\w*i|--in-place", x) for x in a[1:]):
            targets = args
        elif name in MUTATE_LAST:
            targets = args[-1:]
        else:
            continue
        recursive = any(re.match(r"-\w*[rR]|--recursive", x) for x in a[1:]) or name == "mv"
        for t in targets:
            p = norm(t, cwd)
            check_write(p, agent)
            if recursive and name in MUTATE_ALL and re.search(r"(^|/)runs/[^/]+(/03_exp)?$", p):
                block(f"{name} on {p} would also change gates, frozen tasks or sealed data. If the user wants this, they can run it themselves.")


def main():
    if "--help" in sys.argv:
        print(__doc__); return
    try:
        h = json.load(sys.stdin)
    except ValueError:
        return                                                    # not a hook call
    tool, inp, cwd, agent = h.get("tool_name", ""), h.get("tool_input") or {}, h.get("cwd") or os.getcwd(), h.get("agent_type") or ""
    if tool == "Bash":
        check_bash(inp.get("command", ""), cwd, agent)
    elif tool in ("Write", "Edit", "MultiEdit"):
        check_write(os.path.realpath(norm(inp.get("file_path", ""), cwd)), agent)
    elif tool in ("Read", "Glob", "Grep"):
        p = norm(inp.get("file_path") or inp.get("path") or ".", cwd)
        cand = [p, os.path.realpath(p)]
        if tool == "Glob":
            cand.append(norm(inp.get("pattern", ""), p))
        if any(SEALED.search(c) for c in cand):
            block("sealed/ is off limits. Only pafac_run_test.sh may use it, after G3.")
        if tool == "Grep" and re.search(r"(^|/)runs(/[^/]+)?$", p) and any(
                d.is_file() for s in ([Path(p) / "sealed"] if not p.endswith("/runs") else Path(p).glob("*/sealed")) if s.is_dir() for d in s.rglob("*")):
            block("this search would include sealed/. Search a subdirectory of the run, e.g. 03_exp/.")


if __name__ == "__main__":
    main()
