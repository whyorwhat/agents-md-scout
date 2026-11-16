"""Write data/swebench_instances.jsonl: the dataset rows of the 134 issues of data/selected_issues.csv (about 2 MB).

The solver and its evaluator read only this file, so they need no access to Hugging Face (on bre the jobs set
HF_HUB_OFFLINE for the model) and every run uses the same version of the dataset. Each row records the dataset and
its revision. Run it on the Mac once, then copy the file to the cluster with the rest (solver/SOLVER_CLUSTER.md).

Usage: python solver/export_instances.py
"""
import csv
import json

from datasets import load_dataset
from huggingface_hub import HfApi

from common import INSTANCES_FILE, ROOT

DATASETS = {"Python": "SWE-bench/SWE-bench_Verified", "Go": "SWE-bench/SWE-bench_Multilingual",
            "C/C++": "SWE-bench/SWE-bench_Multilingual"}


def main():
    with open(ROOT / "data/selected_issues.csv", newline="") as f:
        selected = list(csv.DictReader(f))
    rows = {}
    for name in sorted(set(DATASETS.values())):
        revision = HfApi().dataset_info(name).sha
        ids = {s["instance_id"] for s in selected if DATASETS[s["language"]] == name}
        for row in load_dataset(name, split="test", revision=revision):
            if row["instance_id"] in ids:
                rows[row["instance_id"]] = {**row, "dataset": name, "dataset_revision": revision}
        print(f"{name} at {revision}: {sum(DATASETS[s['language']] == name for s in selected)} issues")
    missing = [s["instance_id"] for s in selected if s["instance_id"] not in rows]
    if missing:
        raise SystemExit(f"Not found in the datasets: {', '.join(missing)}")
    with open(INSTANCES_FILE, "w") as f:
        for s in selected:
            f.write(json.dumps(rows[s["instance_id"]]) + "\n")
    print(f"Wrote {len(selected)} rows to {INSTANCES_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
