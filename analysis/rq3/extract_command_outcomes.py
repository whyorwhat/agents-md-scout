"""Outcome of the commands listed in AGENTS.md when the solver runs them (RQ3), read from the trajectories.

The question: when the solver uses a command of the file, does it work in the task environment? Nothing is run again:
the commands are those the agent ran in its runs, in the issue's SWE-bench image.

An execution is a command of the agent that contains a command listed in the issue's file, as in RQ2
(analysis/rq2/extract_file_use.py: the listed command whole, with the same words). The runs of both conditions are
used: whether a command works depends on the environment, not on the condition (the runs without the file run the
listed commands anyway). The commands that name AGENTS.md are left out, as in RQ2. When an agent's command contains
several listed commands, each one counts, except those contained in another of them (`make check TESTS=tests/jqtest`,
not also `make check`).

Each execution gets a class, from its exit code and its output (rules below, not checked by hand):
- timeout: the command did not finish within the solver's time limit for a command (60 s)
- not_run: the output says the command could not start or could not do its job: a missing program or file, no make
  rule, a failed `configure`, a file the test harness cannot create, the generator's folder /work/repo
- ran: exit code 0 and no error on the last line of the output (`error`, `fail`, `Traceback`, `not found`, `No such
  file`, `No rule to make`, `cannot`, `usage:`; not `without errors`, `0 failed`)
- tests_fail: otherwise, if the output has the summary of a test runner (unittest/Django, pytest, go test, ctest,
  Sympy's bin/test, Redis's runtest, MicroPython's run-tests.py, automake): the runner ran and tests failed
- error: any other failure: a build error, a traceback, a wrong argument. It may come from the command or from what the
  agent changed (its code, its arguments), so it says nothing about the command.
The exit code alone is not enough: most agent commands end with a pipe (`make check 2>&1 | tail`), whose exit code is
that of the last program.

Each listed command gets a status from its executions:
- not used: the solver never runs it
- works: at least one execution `ran` or `tests_fail`
- broken: every execution `not_run`
- timeout: every execution `timeout`
- unclear: any other mix (e.g. only `error`)

Writes:
- analysis/rq3/command_executions.csv, one row per execution: issue, condition, run, step, listed command, agent's
  command, exit code, whether the agent's command has a pipe, last lines of the output, class
- analysis/rq3/command_outcomes.csv, one row per listed command (all those of the 134 files): executions (in all the
  runs, and in the runs with the file), runs that use it, executions per class, status

Usage, from the repo root: python3 analysis/rq3/extract_command_outcomes.py
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rq2"))
from extract_exploration import RUNS, SUMMARY  # noqa: E402
from extract_file_use import FILES, command_pattern, listed_commands, normalize  # noqa: E402

OUT = Path("analysis/rq3/command_executions.csv")
OUTCOMES = Path("analysis/rq3/command_outcomes.csv")
TAIL_LINES = 5
CLASSES = ("ran", "tests_fail", "not_run", "timeout", "error")

ERROR = re.compile(r"(?i)error|fail|traceback|not found|no such file|no rule to make|cannot|usage:")
NO_ERROR = re.compile(r"(?i)without errors|\b0 (failed|failures|errors?)\b")
TIMEOUT = re.compile(r"timed out after \d+ seconds")
NOT_RUN = re.compile(r"command not found|No rule to make target|configure: error|can't open file|"
                     r"No such file or directory|failed to create|/work/repo")
TEST_SUMMARY = re.compile(
    r"^Ran \d+ tests? in |^(OK|FAILED) \(|"                  # unittest, Django's runtests.py
    r"\b\d+ (passed|failed)\b.* in [\d.]+s|short test summary info|"  # pytest
    r"^(ok|FAIL|\?)\s+\S+\s|^--- (PASS|FAIL)|^=== RUN|"      # go test
    r"tests passed, \d+ tests? failed out of|"               # ctest
    r"tests finished: |"                                     # Sympy's bin/test
    r"All tests passed|\[(ok|err)\]:|"                       # Redis's runtest
    r"\d+ tests (performed|passed)|failed tests:|"           # MicroPython's run-tests.py
    r"^# (PASS|FAIL): +\d+",                                 # automake (jq)
    re.M | re.I)


def output_text(content):
    """The output of a command (its tail, if the output was cut)."""
    m = re.search(r"<output_tail>(.*?)</output_tail>", content, re.S) or re.search(r"<output>(.*?)</output>", content, re.S)
    return m.group(1) if m else ""


def last_line(content):
    """The last non-empty line of a command's output."""
    lines = [line.strip() for line in output_text(content).splitlines() if line.strip()]
    return lines[-1][:200] if lines else ""


def output_tail(content, n=TAIL_LINES):
    """The last n non-empty lines of a command's output, on one line."""
    lines = [line.strip() for line in output_text(content).splitlines() if line.strip()]
    return " \\n ".join(lines[-n:])[:600]


def classify(code, content):
    output, last = output_text(content), last_line(content)
    if code == -1 and TIMEOUT.search(content):
        return "timeout"
    if NOT_RUN.search(output):
        return "not_run"
    if code in (0, None) and not (ERROR.search(last) and not NO_ERROR.search(last)):
        return "ran"
    if TEST_SUMMARY.search(output):
        return "tests_fail"
    return "error"


def status(classes):
    if not classes:
        return "not used"
    if any(c in ("ran", "tests_fail") for c in classes):
        return "works"
    if all(c == "not_run" for c in classes):
        return "broken"
    if all(c == "timeout" for c in classes):
        return "timeout"
    return "unclear"


def main():
    summary = {(r["condition"], r["run"], r["instance_id"]): r for r in csv.DictReader(SUMMARY.open())}
    patterns = {}
    for iid in sorted({k[2] for k in summary}):
        patterns[iid] = [(c, command_pattern(c)) for c in listed_commands((FILES / iid / "AGENTS.md").read_text())]

    executions = []
    for (condition, run, iid), s in sorted(summary.items()):
        messages = json.loads((RUNS / condition / f"run_{run}" / iid / "trajectory.json").read_text())["messages"]
        outputs = {m["tool_call_id"]: m["content"] for m in messages if m.get("role") == "tool"}
        step = 0
        for m in messages[2:]:  # steps counted as in RQ2
            if m.get("role") == "user":  # "Tool call error": a model call without a command
                step += 1
                continue
            if m.get("role") != "assistant":
                continue
            step += 1
            for call in m.get("tool_calls") or []:
                command = normalize(json.loads(call["function"]["arguments"]).get("command", ""))
                if "AGENTS.md" in command:
                    continue
                matched = [c for c, pat in patterns[iid] if pat.search(command)]
                matched = [c for c in matched if not any(c != d and c in d for d in matched)]
                if not matched:
                    continue
                content = outputs.get(call["id"], "")
                code = re.search(r"<returncode>(-?\d+)</returncode>", content)
                code = int(code.group(1)) if code else None
                cls = classify(code, content)
                for listed in matched:
                    executions.append({
                        "language": s["language"], "repo": s["repo"], "instance_id": iid, "condition": condition,
                        "run": run, "resolved": s["resolved"], "step": step, "listed_command": listed,
                        "agent_command": command[:400], "returncode": "" if code is None else code,
                        "piped": int("|" in command.replace("||", "")), "output_tail": output_tail(content),
                        "class": cls})

    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(executions[0]))
        w.writeheader()
        w.writerows(executions)

    by_command = {}
    for e in executions:
        by_command.setdefault((e["instance_id"], e["listed_command"]), []).append(e)
    outcomes = []
    for iid, pats in patterns.items():
        s = summary[("agents_md", "1", iid)]
        for listed, _ in pats:
            ex = by_command.get((iid, listed), [])
            classes = Counter(e["class"] for e in ex)
            outcomes.append({
                "language": s["language"], "repo": s["repo"], "instance_id": iid, "listed_command": listed,
                "executions": len(ex), "executions_with_file": sum(e["condition"] == "agents_md" for e in ex),
                "runs_using": len({(e["condition"], e["run"]) for e in ex}),
                **{c: classes[c] for c in CLASSES}, "status": status([e["class"] for e in ex])})
    with OUTCOMES.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(outcomes[0]))
        w.writeheader()
        w.writerows(outcomes)

    print(f"{len(executions)} executions of listed commands -> {OUT}")
    for condition in ("agents_md", "no_agents_md"):
        classes = Counter(e["class"] for e in executions if e["condition"] == condition)
        print(f"  {condition:12}: " + ", ".join(f"{classes[c]} {c}" for c in CLASSES))
    statuses = Counter(o["status"] for o in outcomes)
    print(f"{len(outcomes)} listed commands -> {OUTCOMES}: "
          + ", ".join(f"{statuses[s]} {s}" for s in ("works", "broken", "timeout", "unclear", "not used")))


if __name__ == "__main__":
    main()
