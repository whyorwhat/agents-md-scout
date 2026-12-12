"""The runs of the issues whose result changes with the file, with what to look for in their trajectories.

For the 20 issues of analysis/qualitative/flipped_issues.csv (run flipped_issues.R first), all their runs (2 conditions x
3 runs), it joins the measures already computed in RQ2 and RQ3, among them the outcome of the commands of the file that
the agent runs (RQ3, analysis/rq3/command_executions.csv: run analysis/rq3/extract_command_outcomes.py first). As in
RQ2 and RQ3, the runs without the file use the same issue's file, as a baseline.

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
  - listed_command_runs: the executions of a listed command (RQ3); ran, tests_fail, error, not_run, timeout: those
    executions per class (RQ3: ran and tests_fail mean that the command worked, not_run and timeout that it did not,
    error that it failed for a reason that may come from the agent)
- analysis/qualitative/flipped_listed_commands.csv: the executions of RQ3 (command_executions.csv) of these issues,
  with the set of the issue.
It also prints, per set and condition and per issue, the runs that read the file, run its commands, and with which
outcome, reach a file of the reference patch, and stop at the step limit.

Usage, from the repo root: python3 analysis/qualitative/flipped_runs.py
"""
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "rq2"))
from extract_exploration import SUMMARY  # noqa: E402

FLIPPED = Path("analysis/qualitative/flipped_issues.csv")
EXECUTIONS = Path("analysis/rq3/command_executions.csv")
OUT = Path("analysis/qualitative/flipped_runs.csv")
COMMANDS = Path("analysis/qualitative/flipped_listed_commands.csv")
CLASSES = ("ran", "tests_fail", "error", "not_run", "timeout")


def read(path):
    return {(r["condition"], r["run"], r["instance_id"]): r for r in csv.DictReader(open(path))}


def main():
    flipped = {r["task_id"]: r["set"] for r in csv.DictReader(open(FLIPPED))}
    summary, exploration, tests, file_use = (read(SUMMARY), read("analysis/rq2/exploration.csv"),
                                             read("analysis/rq2/tests.csv"), read("analysis/rq2/file_use.csv"))
    features = {r["instance_id"]: r for r in csv.DictReader(open("analysis/rq3/file_features.csv"))}
    executions = [{"set": flipped[e["instance_id"]], **e} for e in csv.DictReader(open(EXECUTIONS))
                  if e["instance_id"] in flipped]
    classes = {}
    for e in executions:
        classes.setdefault((e["condition"], e["run"], e["instance_id"]), Counter())[e["class"]] += 1

    rows = []
    for key in sorted(k for k in summary if k[2] in flipped):
        condition, run, iid = key
        s, e, c = summary[key], exploration[key], classes.get(key, Counter())
        rows.append({"set": flipped[iid], "language": s["language"], "repo": s["repo"], "instance_id": iid,
                     "condition": condition, "run": run, "resolved": s["resolved"], "exit_status": s["exit_status"],
                     "steps": s["steps"], "first_agents_md_step": e["first_agents_md_step"],
                     "lists_gold_file": features[iid]["lists_gold_file"], "reached_gold": e["reached_gold"],
                     "first_gold_step": e["first_gold_step"], "read_before_gold": e["read_before_gold"],
                     "ran_tests": tests[key]["ran_tests"], "listed_commands": file_use[key]["listed_commands"],
                     "used_commands": file_use[key]["used_commands"], "listed_command_runs": sum(c.values()),
                     **{k: c[k] for k in CLASSES}})

    rows.sort(key=lambda r: (r["set"], r["language"], r["instance_id"], r["condition"], r["run"]))
    executions.sort(key=lambda r: (r["set"], r["instance_id"], r["condition"], r["run"], int(r["step"])))
    for path, data in ((OUT, rows), (COMMANDS, executions)):
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    print(f"{len(rows)} runs of {len(flipped)} issues -> {OUT}; {len(executions)} executions of a command of the file "
          f"-> {COMMANDS}")

    def counts(runs):
        total = Counter()
        for r in runs:
            total.update({k: r[k] for k in CLASSES})
        return (f"{sum(r['resolved'] == 'True' for r in runs)}/{len(runs)} solved, "
                f"{sum(r['first_agents_md_step'] != '' for r in runs)} read the file, "
                f"{sum(r['listed_command_runs'] > 0 for r in runs)} run its commands "
                f"({sum(r['listed_command_runs'] for r in runs)} times: "
                + ", ".join(f"{total[k]} {k}" for k in CLASSES) + "), "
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
