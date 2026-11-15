"""Status and OpenAI cost of the generator runs in data/generated_agents_md, one line per instance, and the totals.

Counts every run that left a trajectory.json, including those that did not write AGENTS.md (they cost money too).

Usage: python generator/summarize_runs.py [INSTANCE ...]   (default: all the instances)
"""
import json
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data/generated_agents_md"


def report_kind(out_dir):
    """labeled or unlabeled: the report the agent got, from the run summary (runs without one used the labeled)."""
    for name in ("RUN.json", "COMPLETE.json"):
        try:
            report = json.loads((out_dir / name).read_text()).get("report", "data/labeled_graphs")
        except (OSError, ValueError):
            continue
        return "labeled" if report.startswith("data/labeled_graphs") else "unlabeled"
    return "?"


def main():
    names = sys.argv[1:]
    if not names and OUT.is_dir():
        names = sorted(p.name for p in OUT.iterdir() if p.is_dir())
    total, written, runs = 0.0, 0, 0
    for name in names:
        trajectory = OUT / name / "trajectory.json"
        if not trajectory.is_file():
            print(f"{name:45} no run")
            continue
        info = json.loads(trajectory.read_text())["info"]
        cost, calls = info["model_stats"]["instance_cost"], info["model_stats"]["api_calls"]
        has_agents_md = (OUT / name / "AGENTS.md").is_file()
        print(f"{name:45} {report_kind(OUT / name):9} {'AGENTS.md' if has_agents_md else 'no AGENTS.md':12} "
              f"{info.get('exit_status') or '':18} ${cost:.4f} {calls:3} calls")
        total, written, runs = total + cost, written + has_agents_md, runs + 1
    print(f"{runs} runs, {written} with AGENTS.md, total ${total:.4f}")


if __name__ == "__main__":
    main()
