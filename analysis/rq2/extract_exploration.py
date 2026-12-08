"""Exploration measures of RQ2, one row per solver run, read from the trajectories.

For every run (data/solver_runs_cluster/Qwen3.6-27B/CONDITION/run_N/ISSUE/trajectory.json) it reads the bash command of
each step and writes:

- analysis/rq2/exploration.csv, one row per run:
  - reached_gold: 1 if a command names a file changed by the issue's reference patch (field `patch` of
    data/swebench_instances.jsonl), by its path from the repository root; 0 otherwise
  - first_gold_step: the step of the first such command (empty if none), not counting the steps that read AGENTS.md
    (the prompt with the file asks to read it first, so that step is not a search)
  - agents_md_reads: the steps that only read and name AGENTS.md (0 without the file)
  - first_agents_md_step: the first of those steps, counted from the first model call as `steps` (empty if none)
  - read_before_gold: 1 if that step comes before the first command naming a file of the reference patch, or if no
    command names one; 0 if it comes at or after it (empty if AGENTS.md is never read)
  - explore_share: explore_steps / counted_steps, where counted_steps are the steps with a command, without the steps
    that read AGENTS.md, and explore_steps those of them that only explore (read-only commands, see is_exploration)
- analysis/rq2/exploration_check.csv: 100 commands drawn at random (fixed seed), with their class, to check the
  classification by hand (column `correct`, to fill in).

A step is a model call, as `steps` in summary.csv: a call that returned no command (mini-swe-agent then adds a
"Tool call error" message) is a step without a command, and so is the last call of a run that ended with
ContextWindowExceededError.

Usage, from the repo root: python3 analysis/rq2/extract_exploration.py
"""
import csv
import json
import random
import re
import shlex
from pathlib import Path

RUNS = Path("data/solver_runs_cluster/Qwen3.6-27B")
SUMMARY = Path("data/solver_runs_cluster/summary.csv")
INSTANCES = Path("data/swebench_instances.jsonl")
OUT = Path("analysis/rq2/exploration.csv")
CHECK = Path("analysis/rq2/exploration_check.csv")
SUBMIT = "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT"

# Commands that only read the repository or the environment. sed, awk, find, xargs and git are read-only only in some
# forms (see read_only); any redirection to a file makes a command a write.
READ = {"grep", "egrep", "fgrep", "rg", "find", "ls", "cat", "head", "tail", "sed", "awk", "wc", "tree", "nl", "file",
        "stat", "du", "sort", "uniq", "cut", "tr", "diff", "less", "more", "basename", "dirname", "realpath", "readlink",
        "od", "hexdump", "xxd", "strings", "column", "comm", "pwd", "which", "type", "git", "xargs"}
NEUTRAL = {"cd", "echo", "printf", "true", "test", "[", "]", "done", "fi", "esac"}  # allowed, but not exploring alone
KEYWORDS = {"do", "then", "else", "elif", "!", "time", "nohup", "command"}  # dropped before the program
GIT_READ = {"log", "show", "diff", "status", "grep", "blame", "ls-files", "rev-parse", "branch", "shortlog", "describe",
            "ls-tree", "cat-file"}
SEPARATORS = {";", "&", "&&", "|", "||", "\n", "(", ")", "{", "}"}
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1([^\n]*)\n(.*?)\n[ \t]*\2[ \t]*(?=\n|$)", re.S)


def tokens(command):
    """Shell tokens of a command, heredoc bodies removed; None if the command cannot be split."""
    text = HEREDOC.sub(lambda m: "<< " + m.group(2) + " " + m.group(3), command).replace("\\\n", " ")
    lexer = shlex.shlex(text, posix=True, punctuation_chars=";&|<>()\n")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    try:
        return list(lexer)
    except ValueError:  # unbalanced quotes
        return None


def segments(toks):
    """Split the tokens into simple commands; return them and whether a redirection writes to a file."""
    segs, cur, writes, i = [], [], False, 0
    while i < len(toks):
        t = toks[i]
        if t in SEPARATORS or (set(t) <= set(";&|\n()") and t):
            if cur:
                segs.append(cur)
            cur = []
        elif set(t) <= set("<>&|") and ">" in t:  # >, >>, &>, >|, >& (the last one duplicates a descriptor)
            target = toks[i + 1] if i + 1 < len(toks) else ""
            if t != ">&" and target != "/dev/null":
                writes = True
            i += 1
        elif set(t) <= set("<"):  # input redirection or heredoc: skip its word
            i += 1
        else:
            cur.append(t)
        i += 1
    if cur:
        segs.append(cur)
    return segs, writes


def program(seg):
    """The program of a simple command and its arguments, without keywords, variable assignments and timeout/env."""
    while seg:
        t = seg[0]
        if t in KEYWORDS or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", t):
            seg = seg[1:]
        elif t in ("env", "sudo"):
            seg = seg[1:]
        elif t == "timeout":
            seg = seg[1:]
            while seg and (seg[0].startswith("-") or re.match(r"^[0-9.]+[smhd]?$", seg[0])):
                seg = seg[1:]
        else:
            break
    if not seg:
        return "", []
    return seg[0].rsplit("/", 1)[-1] if seg[0].startswith(("/", "./")) else seg[0], seg[1:]


def in_place(args):
    """sed -i / awk -i inplace: an option like -i, -i.bak, -Ei, --in-place."""
    return any(a == "--in-place" or a.startswith("--in-place=") or (re.match(r"^-[A-Za-z]*i", a) is not None)
               for a in args if a.startswith("-") and not a.startswith("--") or a.startswith("--in-place"))


def read_only(prog, args):
    if prog not in READ:
        return False
    if prog in ("sed", "awk"):
        return not in_place(args)
    if prog == "find":
        if "-delete" in args:
            return False
        for k, a in enumerate(args):
            if a in ("-exec", "-execdir", "-ok") and k + 1 < len(args):
                if not read_only(*program(args[k + 1:])):
                    return False
        return True
    if prog == "xargs":
        rest = [a for a in args if not a.startswith("-") and a != "{}" and not a.isdigit()]
        return not rest or read_only(*program(rest))
    if prog == "git":
        k = 0
        while k < len(args) and args[k].startswith("-"):
            k += 2 if args[k] in ("-C", "-c") else 1
        return k < len(args) and args[k] in GIT_READ
    return True


def is_exploration(command):
    """True if the command only reads: every simple command is read-only, at least one reads, nothing is written."""
    if SUBMIT in command:
        return False
    toks = tokens(command)
    if toks is None:
        return False
    segs, writes = segments(toks)
    if writes:
        return False
    reads = False
    for seg in segs:
        prog, args = program(seg)
        if not prog or prog in NEUTRAL or prog in ("for", "while", "if", "case", "in"):
            continue
        if not read_only(prog, args):
            return False
        reads = True
    return reads


def gold_files(patch):
    files = set()
    for a, b in re.findall(r"^diff --git a/(\S+) b/(\S+)", patch, re.M):
        files.update((a, b))
    return files


def gold_pattern(files):
    """A path from the repository root, as a whole path: after a space, quote, = ( : , or after /testbed/ or ./"""
    alternatives = "|".join(re.escape(f) for f in sorted(files, key=len, reverse=True))
    return re.compile(r"(?:(?<=/testbed/)|(?<=\./)|(?<=[\s'\"=(:,])|^)(?:" + alternatives + r")(?![\w.-])", re.M)


def main():
    summary = {(r["condition"], r["run"], r["instance_id"]): r for r in csv.DictReader(SUMMARY.open())}
    patterns = {}
    for line in INSTANCES.open():
        d = json.loads(line)
        patterns[d["instance_id"]] = gold_pattern(gold_files(d["patch"]))

    rows, commands, step_mismatch, unsplit = [], [], 0, 0
    for (condition, run, iid), s in sorted(summary.items()):
        messages = json.loads((RUNS / condition / f"run_{run}" / iid / "trajectory.json").read_text())["messages"]
        step, counted, explore, agents_reads, first_gold = 0, 0, 0, 0, None
        gold_raw, first_read = None, None  # steps counted from the first model call, as `steps`
        for m in messages[2:]:
            if m.get("role") == "user":  # "Tool call error": a model call without a command
                step += 1
                continue
            if m.get("role") != "assistant":
                continue
            step += 1
            cmds = [json.loads(t["function"]["arguments"]).get("command", "") for t in m.get("tool_calls") or []]
            if not cmds:
                continue
            unsplit += sum(tokens(c) is None for c in cmds)
            if first_gold is None and any(patterns[iid].search(c) for c in cmds):
                first_gold = step - agents_reads  # the steps that read AGENTS.md are not counted
                gold_raw = step
            explores = all(is_exploration(c) for c in cmds)
            for c in cmds:
                commands.append((iid, condition, run, step, int(is_exploration(c)), c))
            if explores and any("AGENTS.md" in c for c in cmds):
                agents_reads += 1
                if first_read is None:
                    first_read = step
                continue
            counted += 1
            explore += explores
        if step + (s["exit_status"] == "ContextWindowExceededError") != int(s["steps"]):
            step_mismatch += 1
        rows.append({"condition": condition, "run": run, "language": s["language"], "repo": s["repo"],
                     "instance_id": iid, "steps": s["steps"], "agents_md_reads": agents_reads,
                     "counted_steps": counted, "explore_steps": explore,
                     "explore_share": round(explore / counted, 4) if counted else "",
                     "reached_gold": int(first_gold is not None), "first_gold_step": first_gold or "",
                     "first_agents_md_step": first_read or "",
                     "read_before_gold": "" if first_read is None else int(gold_raw is None or first_read < gold_raw)})

    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    sample = random.Random(0).sample(commands, 100)
    with CHECK.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["instance_id", "condition", "run", "step", "exploration", "correct", "command"])
        for iid, condition, run, step, exploration, c in sample:
            w.writerow([iid, condition, run, step, exploration, "", c[:400].replace("\n", " \\n ")])

    print(f"{len(rows)} runs, {len(commands)} commands -> {OUT}; 100 commands to check -> {CHECK}")
    print(f"runs whose steps differ from summary.csv: {step_mismatch}; commands that could not be split: {unsplit}")


if __name__ == "__main__":
    main()
