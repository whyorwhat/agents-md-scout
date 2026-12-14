"""Where the difference in the duration of the runs comes from (RQ1, descriptive).

The duration of a run depends on the file but also on the cluster: the node and the other jobs running at the same
time. This script reads the solver's job logs (data/solver_runs_cluster/logs/solver-JOB.out), each of which names its
node, its arguments (--agents-md for the condition with the file) and the runs it ended. A run that was run again
(--redo) counts from its last job. For the 804 runs of summary.csv it prints, per condition and run number:
- the nodes that ran them;
- the total time (hours), the mean time of a run (one issue), the mean time of a step;
- the mean input tokens and the seconds per million input tokens.
A last row per condition puts the three runs together.

Usage, from the repo root: python3 analysis/rq1/duration_by_run.py
"""
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

LOGS = Path("data/solver_runs_cluster/logs")
SUMMARY = Path("data/solver_runs_cluster/summary.csv")


def job_id(path):
    return int(re.search(r"solver-(\d+)\.out$", path.name).group(1))


def main():
    # The node of each run, from the last job that ended it (jobs in the order they were submitted)
    node_of = {}
    logs = [p for p in LOGS.glob("solver-*.out") if re.fullmatch(r"solver-\d+\.out", p.name)]  # not solver-eval-*
    for log in sorted(logs, key=job_id):
        text = log.read_text(errors="replace")
        header = re.search(r"Node (node\d+)\S*, job \d+, arguments: (.*)", text)
        if not header:
            continue
        node, args = header.groups()
        condition = "agents_md" if "--agents-md" in args else "no_agents_md"
        for end in re.finditer(r"End (\S+) run (\d+):", text):
            node_of[(condition, end.group(1), end.group(2))] = node

    runs = list(csv.DictReader(SUMMARY.open()))
    missing = [r for r in runs if (r["condition"], r["instance_id"], r["run"]) not in node_of]
    assert not missing, f"{len(missing)} runs not found in the logs"

    nodes = defaultdict(Counter)
    duration, tokens, steps, count = Counter(), Counter(), Counter(), Counter()
    for r in runs:
        for key in [(r["condition"], r["run"]), (r["condition"], "all")]:
            nodes[key][node_of[(r["condition"], r["instance_id"], r["run"])]] += 1
            duration[key] += float(r["duration_s"])
            tokens[key] += int(r["prompt_tokens"])
            steps[key] += int(r["steps"])
            count[key] += 1

    print(f"{'condition':13} {'run':>3} {'runs':>4}  {'nodes':28} {'total (h)':>9} {'s per run':>9} "
          f"{'s per step':>10} {'tokens in':>10} {'s per M tokens in':>17}")
    for key in sorted(count, key=lambda k: (k[1], k[0])):
        condition, run = key
        where = ", ".join(f"{n} {c}" for n, c in sorted(nodes[key].items()))
        print(f"{condition:13} {run:>3} {count[key]:4}  {where:28} {duration[key] / 3600:9.1f} "
              f"{duration[key] / count[key]:9.0f} {duration[key] / steps[key]:10.1f} "
              f"{tokens[key] / count[key]:10.0f} {duration[key] / tokens[key] * 1e6:17.0f}")

if __name__ == "__main__":
    main()
