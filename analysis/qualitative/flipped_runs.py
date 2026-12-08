"""The runs of the issues whose result changes with the file, with what to look for in their trajectories.

For the 20 issues of analysis/qualitative/flipped_issues.csv (run flipped_issues.R first), all their runs (2 conditions x
3 runs), it joins the measures already computed in RQ2 and RQ3 and adds the outcome of the commands of the file that the
agent runs. As in RQ2, the runs without the file use the same issue's file, as a baseline.

Writes:
- analysis/qualitative/flipped_runs.csv, one row per run:
  - resolved, exit_status, steps: from summary.csv
  - first_agents_md_step: the first step that reads AGENTS.md, empty if never (RQ2, exploration.csv)
  - lists_gold_file: the issue's file lists a file of the reference patch (RQ3, file_features.csv)
  - reached_gold, first_gold_step, read_before_gold: whether and when a command names a file of the reference patch,
    and whether the agent read AGENTS.md before it (RQ2, exploration.csv; read_before_gold is 1 also when the agent
    reads the file and never names a gold file)
  - ran_tests (RQ2, tests.csv)
  - listed_commands, used_commands: the commands listed in the file, and those the agent ran (RQ2, file_use.csv)
  - listed_command_runs, listed_command_failures: the agent's commands that contain a listed command, and those that
    fail: an exit code other than 0, or a last line of the output that reports an error or failing tests (ERROR, below)
- analysis/qualitative/flipped_listed_commands.csv, one row per agent command that contains a listed command (the
  longest one it contains, as in RQ2: e.g. `make check TESTS=tests/jqtest` rather than `make check`): step, listed
  command, exit code, last line of the output, whether it fails, and the agent's command.
It also prints, per set and condition and per issue, the runs that read the file, run its commands, see them fail,
reach a file of the reference patch, and stop at the step limit.

The exit code is that of the whole command: with a pipe (`make check 2>&1 | tail`) it is the exit code of the last
program, so a failure can show only in the output; hence the last line. A failure is often a test that fails before
the fix, not a command of the file that does not work: the outputs are to be read. Usage, from the repo root: python3 analysis/qualitative/flipped_runs.py
"""
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rq2"))
from extract_exploration import RUNS, SUMMARY  # noqa: E402
from extract_file_use import FILES, command_pattern, listed_commands, normalize  # noqa: E402

FLIPPED = Path("analysis/qualitative/flipped_issues.csv")
OUT = Path("analysis/qualitative/flipped_runs.csv")
COMMANDS = Path("analysis/qualitative/flipped_listed_commands.csv")
ERROR = re.compile(r"(?i)error|fail|traceback|not found|no such file|no rule to make|cannot|usage:")


def read(path):
    return {(r["condition"], r["run"], r["instance_id"]): r for r in csv.DictReader(open(path))}


def last_line(content):
    """The last non-empty line of a command's output (of its tail, if the output was cut)."""
    m = re.search(r"<output_tail>(.*?)</output_tail>", content, re.S) or re.search(r"<output>(.*?)</output>", content, re.S)
    lines = [line.strip() for line in (m.group(1) if m else "").splitlines() if line.strip()]
    return lines[-1][:200] if lines else ""


def main():
    flipped = {r["task_id"]: r["set"] for r in csv.DictReader(open(FLIPPED))}
    summary, exploration, tests, file_use = (read(SUMMARY), read("analysis/rq2/exploration.csv"),
                                             read("analysis/rq2/tests.csv"), read("analysis/rq2/file_use.csv"))
    features = {r["instance_id"]: r for r in csv.DictReader(open("analysis/rq3/file_features.csv"))}

    rows, executions = [], []
    for key in sorted(k for k in summary if k[2] in flipped):
        condition, run, iid = key
        patterns = [(c, command_pattern(c)) for c in listed_commands((FILES / iid / "AGENTS.md").read_text())]
        messages = json.loads((RUNS / condition / f"run_{run}" / iid / "trajectory.json").read_text())["messages"]
        outputs = {m["tool_call_id"]: m["content"] for m in messages if m.get("role") == "tool"}

        step, runs, failures = 0, 0, 0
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
                matched = [c for c, pat in patterns if pat.search(command)]
                if not matched:
                    continue
                content = outputs.get(call["id"], "")
                code = re.search(r"<returncode>(-?\d+)</returncode>", content)
                code = int(code.group(1)) if code else None
                line = last_line(content)
                failed = int(code not in (0, None) or ERROR.search(line) is not None)
                runs += 1
                failures += failed
                executions.append({"set": flipped[iid], "instance_id": iid, "condition": condition, "run": run,
                                   "resolved": summary[key]["resolved"], "step": step,
                                   "listed_command": max(matched, key=len), "returncode": code,
                                   "last_output_line": line, "failed": failed, "agent_command": command[:300]})

        s, e = summary[key], exploration[key]
        rows.append({"set": flipped[iid], "language": s["language"], "repo": s["repo"], "instance_id": iid,
                     "condition": condition, "run": run, "resolved": s["resolved"], "exit_status": s["exit_status"],
                     "steps": s["steps"], "first_agents_md_step": e["first_agents_md_step"],
                     "lists_gold_file": features[iid]["lists_gold_file"], "reached_gold": e["reached_gold"],
                     "first_gold_step": e["first_gold_step"], "read_before_gold": e["read_before_gold"],
                     "ran_tests": tests[key]["ran_tests"], "listed_commands": file_use[key]["listed_commands"],
                     "used_commands": file_use[key]["used_commands"], "listed_command_runs": runs,
                     "listed_command_failures": failures})

    rows.sort(key=lambda r: (r["set"], r["language"], r["instance_id"], r["condition"], r["run"]))
    for path, data in ((OUT, rows), (COMMANDS, executions)):
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    print(f"{len(rows)} runs of {len(flipped)} issues -> {OUT}; {len(executions)} commands of the file run -> {COMMANDS}")

    def counts(runs):
        return (f"{sum(r['resolved'] == 'True' for r in runs)}/{len(runs)} solved, "
                f"{sum(r['first_agents_md_step'] != '' for r in runs)} read the file, "
                f"{sum(r['listed_command_runs'] > 0 for r in runs)} run its commands "
                f"({sum(r['listed_command_runs'] for r in runs)} times, {sum(r['listed_command_failures'] for r in runs)} failing), "
                f"{sum(r['reached_gold'] == '1' for r in runs)} reach a gold file "
                f"({sum(r['reached_gold'] == '1' and r['read_before_gold'] == '1' for r in runs)} after reading the file), "
                f"{sum(r['exit_status'] == 'LimitsExceeded' for r in runs)} at the step limit")

    print("\nPer set and condition:")
    for s in ("gained", "lost"):
        for condition in ("no_agents_md", "agents_md"):
            print(f"  {s:6} {condition:12}: " + counts([r for r in rows if r["set"] == s and r["condition"] == condition]))
    print("\nPer issue (lists_gold_file: the file lists a file of the reference patch):")
    for iid in sorted(flipped, key=lambda i: (flipped[i], i)):
        print(f"  {flipped[iid]} {iid} (lists_gold_file={features[iid]['lists_gold_file']})")
        for condition in ("no_agents_md", "agents_md"):
            print(f"    {condition:12}: " + counts([r for r in rows if r["instance_id"] == iid and r["condition"] == condition]))


if __name__ == "__main__":
    main()
