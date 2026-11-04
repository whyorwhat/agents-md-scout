"""
Build the list of issues used in the experiment and write it to data/selected_issues.csv.

- Python (SWE-Bench Verified): for each of the top repos chosen in select_py_repos.py, a random
  sample of issues per difficulty bin (easy / medium / hard), with a fixed seed.
- Go and C/C++ (SWE-Bench Multilingual): every issue of the selected repos (42 per language).

The CSV has one row per issue, identified by `instance_id`.
"""
import csv
import json
import random
from pathlib import Path

from select_py_repos import BIN, DATASET, fetch, plan

SEED = 0
MULTILINGUAL = "SWE-bench/SWE-bench_Multilingual"
LANG_REPOS = {
    "Go": ["caddyserver/caddy", "gin-gonic/gin", "gohugoio/hugo",
           "prometheus/prometheus", "hashicorp/terraform"],
    "C/C++": ["jqlang/jq", "micropython/micropython", "redis/redis", "valkey-io/valkey",
              "fmtlib/fmt", "nlohmann/json"],
}
BIN_NAMES = ["easy", "medium", "hard"]
OUT = Path(__file__).resolve().parent.parent / "data" / "selected_issues.csv"
COLUMNS = ["language", "repo", "instance_id", "difficulty", "difficulty_label", "base_commit",
           "created_at", "version", "n_fail_to_pass", "n_pass_to_pass", "pr_url"]


def n_tests(value):
    return len(json.loads(value) if isinstance(value, str) else value)


def to_row(r, language):
    label = r.get("difficulty")  # only Verified has it
    return {
        "language": language,
        "repo": r["repo"],
        "instance_id": r["instance_id"],
        "difficulty": BIN_NAMES[BIN[label]] if label else "",
        "difficulty_label": label or "",
        "base_commit": r["base_commit"],
        "created_at": r["created_at"],
        "version": r["version"],
        "n_fail_to_pass": n_tests(r["FAIL_TO_PASS"]),
        "n_pass_to_pass": n_tests(r["PASS_TO_PASS"]),
        "pr_url": f"https://github.com/{r['repo']}/pull/{r['instance_id'].rsplit('-', 1)[1]}",
    }


def main():
    rng = random.Random(SEED)
    rows = []

    verified = sorted(fetch(DATASET), key=lambda r: r["instance_id"])  # sorted: same sample on every run
    _, top, quotas = plan(verified)
    for repo in top:
        for b, quota in enumerate(quotas[repo]):
            pool = [r for r in verified if r["repo"] == repo and BIN[r["difficulty"]] == b]
            rows += [to_row(r, "Python") for r in rng.sample(pool, quota)]

    multilingual = fetch(MULTILINGUAL)
    for language, repos in LANG_REPOS.items():
        pool = sorted((r for r in multilingual if r["repo"] in repos), key=lambda r: r["instance_id"])
        rows += [to_row(r, language) for r in pool]

    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} issues to {OUT}")


if __name__ == "__main__":
    main()
