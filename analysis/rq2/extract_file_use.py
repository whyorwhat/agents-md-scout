"""Use of the commands and paths listed in AGENTS.md (RQ2), one row per solver run, read from the trajectories.

For each issue it reads the generated file (data/generated_agents_md_cluster/ISSUE/AGENTS.md) and extracts:
- the listed commands: in the sections "Commands" and "Tests", every line of a shell code block (```sh, ```bash) and
  every inline code span that starts like a command (see listed_commands), with at least two words; the bodies of
  heredoc scripts and their first line (e.g. `python3 - <<'PY'`) are left out, and so are code blocks in other
  languages (one ```go block)
- the listed paths: every inline code span of the whole file that contains a `/` and no space, `*` or `://`
  (e.g. `caddyconfig/caddyfile/lexer.go`, `modules/caddyhttp/`), without temporary paths (/tmp) and Go comments
  (`//go:generate`); a symbol or test named after the path is removed (`sympy/core/basic.py:Basic` is
  `sympy/core/basic.py`, `tests/test_intl.py::test_x` is `tests/test_intl.py`)

Then, for every run of both conditions (the runs without the file are the baseline: the commands and paths of the
same issue's file that the agent uses anyway), it writes analysis/rq2/file_use.csv with:
- used_commands / listed_commands, ran_listed_command (1 if at least one): a listed command is used if a command of
  the agent contains it whole, with the same words (spaces normalized), e.g. after `cd /testbed &&` or before `| tail`
- named_paths / listed_paths, path_share: a listed path is named if a command of the agent contains it as a whole
  path (as the reference patch in extract_exploration.py)
The commands that name AGENTS.md are left out (reading the file is not using what it lists).

It also writes analysis/rq2/agents_md_items.csv, the commands and paths extracted from each file, to check the
extraction by hand against the files.

Usage, from the repo root: python3 analysis/rq2/extract_file_use.py
"""
import csv
import json
import re
from pathlib import Path

from extract_exploration import RUNS, SUMMARY

FILES = Path("data/generated_agents_md_cluster")
OUT = Path("analysis/rq2/file_use.csv")
ITEMS = Path("analysis/rq2/agents_md_items.csv")

COMMAND_START = re.compile(r"^(\./|\.\./|/testbed/|[A-Za-z_][A-Za-z0-9_]*=|(make|gmake|go|python[0-9.]*|pytest|tox|ctest|"
                           r"cmake|ninja|meson|timeout|cd|git|gcc|g\+\+|c\+\+|clang\+?\+?|autoreconf|configure|tclsh|"
                           r"bash|sh|env|printf|echo|jq|redis-cli|redis-server|valkey-cli|valkey-server|micropython)\b|"
                           r"(tests?|bin|src|build|ports)/)")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def section(text, name):
    m = re.search(r"^## " + name + r"\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


def normalize(command):
    return " ".join(command.split())


def listed_commands(text):
    body = section(text, "Commands") + "\n" + section(text, "Tests")
    commands = []
    for lang, block in re.findall(r"```([A-Za-z]*)\n(.*?)```", body, re.S):
        if lang not in ("", "sh", "bash", "shell", "console", "zsh"):  # e.g. a ```go block of source code
            continue
        lines, end = block.replace("\\\n", " ").splitlines(), None
        for line in lines:
            if end is not None:  # inside a heredoc body
                if line.strip() == end:
                    end = None
                continue
            m = HEREDOC.search(line)
            if m:
                end = m.group(2)
                continue
            line = normalize(line)
            if line and not line.startswith("#") and len(line.split()) >= 2:
                commands.append(line)
    for span in re.findall(r"`([^`\n]+)`", re.sub(r"```.*?```", "", body, flags=re.S)):
        span = normalize(span)
        if len(span.split()) >= 2 and COMMAND_START.match(span) and not HEREDOC.search(span):
            commands.append(span)
    return list(dict.fromkeys(commands))


def listed_paths(text):
    paths = []
    for span in re.findall(r"`([^`\n]+)`", text):
        p = span.strip()
        if "/" not in p or any(c in p for c in " *${}<>|") or "://" in p or p.startswith(("-", "/tmp", "//")):
            continue
        p = re.sub(r":.*$", "", p)  # a symbol or test after the path: sympy/core/basic.py:Basic, tests/test_x.py::test_y
        p = p.removeprefix("/testbed/").removeprefix("./").rstrip("/")
        if len(p) >= 3 and "/" in p or re.search(r"\.[A-Za-z0-9]+$", p):
            paths.append(p)
    return list(dict.fromkeys(paths))


def command_pattern(command):
    """The listed command as whole words: after the start, a space or a shell operator; before the end, a space or one."""
    return re.compile(r"(?:^|(?<=[\s;&|(]))" + re.escape(command) + r"(?=$|[\s;&|)])", re.M)


def path_pattern(path):
    """As in extract_exploration.gold_pattern: a whole path, after a space, quote, = ( : , or /testbed/ or ./"""
    return re.compile(r"(?:(?<=/testbed/)|(?<=\./)|(?<=[\s'\"=(:,])|^)" + re.escape(path) + r"(?![\w.-])", re.M)


def main():
    summary = {(r["condition"], r["run"], r["instance_id"]): r for r in csv.DictReader(SUMMARY.open())}
    items = {}
    for iid in sorted({k[2] for k in summary}):
        text = (FILES / iid / "AGENTS.md").read_text()
        cmds, paths = listed_commands(text), listed_paths(text)
        items[iid] = ([(c, command_pattern(c)) for c in cmds], [(p, path_pattern(p)) for p in paths])

    rows = []
    for (condition, run, iid), s in sorted(summary.items()):
        messages = json.loads((RUNS / condition / f"run_{run}" / iid / "trajectory.json").read_text())["messages"]
        commands = [normalize(json.loads(t["function"]["arguments"]).get("command", ""))
                    for m in messages if m.get("role") == "assistant" for t in m.get("tool_calls") or []]
        text = "\n".join(c for c in commands if "AGENTS.md" not in c)
        cmds, paths = items[iid]
        used = sum(pat.search(text) is not None for _, pat in cmds)
        named = sum(pat.search(text) is not None for _, pat in paths)
        rows.append({"condition": condition, "run": run, "language": s["language"], "repo": s["repo"],
                     "instance_id": iid, "listed_commands": len(cmds), "used_commands": used,
                     "ran_listed_command": int(used > 0), "listed_paths": len(paths), "named_paths": named,
                     "path_share": round(named / len(paths), 4) if paths else ""})

    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with ITEMS.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["instance_id", "kind", "item"])
        for iid, (cmds, paths) in items.items():
            w.writerows([iid, "command", c] for c, _ in cmds)
            w.writerows([iid, "path", p] for p, _ in paths)

    n_cmds = [len(c) for c, _ in items.values()]
    n_paths = [len(p) for _, p in items.values()]
    print(f"{len(rows)} runs -> {OUT}; items of {len(items)} files -> {ITEMS}")
    print(f"listed commands per file: {min(n_cmds)}-{max(n_cmds)} (files with none: {n_cmds.count(0)}); "
          f"listed paths per file: {min(n_paths)}-{max(n_paths)}")


if __name__ == "__main__":
    main()
