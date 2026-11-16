"""Results of the solver runs so far: one line per model, condition and language, and the gold-patch check.

Writes data/solver_runs/summary.csv, one row per run (also the runs that are not final or not evaluated), for the
analysis. It only reads files, so on bre it can run on the login node.

Usage: python solver/summarize.py
"""
import csv
import json
from collections import Counter, defaultdict
from statistics import mean

from common import RUNS_DIR, ROOT

COLUMNS = ["model", "condition", "run", "language", "repo", "instance_id", "exit_status", "final", "submitted",
           "patch_lines", "steps", "prompt_tokens", "completion_tokens", "duration_s", "evaluated",
           "patch_applied", "resolved", "eval_duration_s"]


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def main():
    rows = []
    for run_file in sorted(RUNS_DIR.glob("*/*/run_*/*/RUN.json")):
        run = read(run_file)
        if run is None:
            continue
        report = read(run_file.parent / "EVAL.json")
        model, condition = run_file.parts[-5], run_file.parts[-4]
        rows.append({**{k: run.get(k) for k in COLUMNS}, "model": model, "condition": condition,
                     "evaluated": report is not None,
                     "patch_applied": report and report["patch_successfully_applied"],
                     "resolved": report and report["resolved"],
                     "eval_duration_s": report and report.get("eval_duration_s")})
    if rows:
        with open(RUNS_DIR / "summary.csv", "w", newline="") as f:
            writer = csv.DictWriter(f, COLUMNS)
            writer.writeheader()
            writer.writerows(rows)

    groups = defaultdict(list)
    for row in rows:
        groups[(row["model"], row["condition"], row["language"])].append(row)
    print(f"{'model':<20} {'condition':<14} {'language':<8} {'runs':>5} {'not final':>9} {'evaluated':>9} "
          f"{'resolved':>13} {'steps':>6} {'tokens in':>10} {'tokens out':>10} {'minutes':>7}")
    for (model, condition, language), group in sorted(groups.items()):
        final = [r for r in group if r["final"]]
        evaluated = [r for r in final if r["evaluated"]]
        resolved = sum(bool(r["resolved"]) for r in evaluated)
        share = f"{resolved} ({resolved / len(evaluated):.0%})" if evaluated else "-"

        def avg(key):
            return mean(r[key] or 0 for r in final) if final else 0

        print(f"{model:<20} {condition:<14} {language:<8} {len(final):>5} {len(group) - len(final):>9} "
              f"{len(evaluated):>9} {share:>13} {avg('steps'):>6.1f} {avg('prompt_tokens'):>10.0f} "
              f"{avg('completion_tokens'):>10.0f} {avg('duration_s') / 60:>7.1f}")
    if not rows:
        print("(no runs yet)")
    else:  # how the runs ended: many ContextWindowExceededError mean the served context is too short for the steps
        print("\nExit statuses:")
        for (model, condition, language), group in sorted(groups.items()):
            counts = Counter(r["exit_status"] for r in group)
            print(f"  {model} {condition} {language}: " + ", ".join(f"{s} {n}" for s, n in counts.most_common()))

    gold = [r for r in (read(p) for p in sorted((RUNS_DIR / "gold").glob("*/EVAL.json"))) if r]
    if gold:
        failed = [r["instance_id"] for r in gold if not r["resolved"]]
        print(f"\nGold patches: {len(gold) - len(failed)} of {len(gold)} evaluated resolved"
              + (f"; not resolved: {', '.join(failed)}" if failed else ""))
    if rows:
        print(f"\nOne row per run in {(RUNS_DIR / 'summary.csv').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
