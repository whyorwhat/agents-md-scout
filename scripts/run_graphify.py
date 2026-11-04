"""
Build the Graphify graph of each cloned repo from its code only (no model is called), and write
the time and the size of the result to data/graphify_results.csv.

For each repo in data/selected_issues.csv (cloned in repos/) it runs, inside the repo:
    graphify extract . --code-only
    graphify cluster-only . --no-label
The results stay in <repo>/graphify-out/ (graph.json, GRAPH_REPORT.md, graph.html).

The graph is built from the files at the current checkout, not at each issue's base_commit.
graphify-out/ is left inside the repo: remove it (or ignore it) before an agent works in the repo.
"""
import csv
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import tiktoken

ROOT = Path(__file__).resolve().parent.parent
ISSUES = ROOT / "data" / "selected_issues.csv"
TOKENS = ROOT / "data" / "repo_tokens.csv"
OUT = ROOT / "data" / "graphify_results.csv"
ENCODING = "o200k_base"  # same estimate as count_repo_tokens.py
TIMEOUT = 3600  # seconds per command
GRAPHIFY = shutil.which("graphify") or str(Path(sys.executable).parent / "graphify")
COLUMNS = ["repo", "status", "seconds_extract", "seconds_cluster", "nodes", "edges", "communities",
           "tokens_code", "tokens_report", "tokens_graph_json", "mb_graph_json"]


def run(args, cwd):
    start = time.time()
    proc = subprocess.run([GRAPHIFY, *args], cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    return proc, round(time.time() - start, 1)


def n_tokens(enc, path):
    return len(enc.encode_ordinary(path.read_text(errors="ignore")))


def main():
    with open(ISSUES) as f:
        repos = sorted({row["repo"] for row in csv.DictReader(f)})
    with open(TOKENS) as f:
        code_tokens = {row["repo"]: int(row["tokens_code"]) for row in csv.DictReader(f)}
    enc = tiktoken.get_encoding(ENCODING)

    rows = []
    for repo in repos:
        repo_dir = ROOT / "repos" / repo.split("/")[1]
        row = dict.fromkeys(COLUMNS, "")
        row["repo"] = repo
        if not repo_dir.exists():
            row["status"] = "not cloned"
            rows.append(row)
            print(f"[SKIP] {repo}: not cloned")
            continue
        print(f"[RUN]  {repo}", flush=True)
        try:
            proc, row["seconds_extract"] = run(["extract", ".", "--code-only"], repo_dir)
            if proc.returncode != 0:
                row["status"] = f"extract failed ({proc.returncode}): {proc.stderr.strip()[-200:]}"
            else:
                m = re.search(r"graph\.json: (\d+) nodes, (\d+) edges, (\d+) communities", proc.stdout + proc.stderr)
                proc, row["seconds_cluster"] = run(["cluster-only", ".", "--no-label"], repo_dir)
                if proc.returncode != 0:
                    row["status"] = f"cluster failed ({proc.returncode}): {proc.stderr.strip()[-200:]}"
                else:
                    graph, report = repo_dir / "graphify-out" / "graph.json", repo_dir / "graphify-out" / "GRAPH_REPORT.md"
                    row.update(status="ok", tokens_code=code_tokens.get(repo, ""),
                               tokens_report=n_tokens(enc, report), tokens_graph_json=n_tokens(enc, graph),
                               mb_graph_json=round(graph.stat().st_size / 1e6, 1))
                    if m:
                        row.update(nodes=int(m[1]), edges=int(m[2]), communities=int(m[3]))
        except subprocess.TimeoutExpired:
            row["status"] = f"timeout after {TIMEOUT}s"
        rows.append(row)
        print(f"       {row['status']}  {row['seconds_extract']}s + {row['seconds_cluster']}s  "
              f"report {row['tokens_report']} tokens", flush=True)

    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {len(rows)} repos to {OUT}")


if __name__ == "__main__":
    main()
