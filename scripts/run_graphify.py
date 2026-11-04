"""
Build the Graphify graph of each cloned repo from its code only (no model is called), and write
the time and the size of the result to data/graphify_results.csv.

For each repo in data/selected_issues.csv (cloned in repos/) it:
    1. deletes <repo>/graphify-out/ if it exists;
    2. checks out the oldest `base_commit` among the selected issues of the repo
       (the commit the graph and the instruction file are built from, see docs/GENERATOR.md);
    3. runs, inside the repo:
           graphify extract . --code-only
           graphify cluster-only . --no-label
The results stay in <repo>/graphify-out/ (graph.json, GRAPH_REPORT.md, graph.html).

The repo is left on that commit (detached HEAD). A repo with changes to tracked files is skipped.
graphify-out/ is left inside the repo: remove it before an agent works in the repo.

Requires graphifyy and tiktoken (pip install graphifyy tiktoken).

Usage:
    python3 scripts/run_graphify.py                 # all repos, writes data/graphify_results.csv
    python3 scripts/run_graphify.py gin-gonic/gin   # only the listed repos, prints the result only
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
COLUMNS = ["repo", "status", "commit", "commit_date", "seconds_extract", "seconds_cluster", "nodes", "edges",
           "communities", "tokens_code", "tokens_report", "tokens_graph_json", "mb_graph_json"]


def git(repo_dir, *args):
    return subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, text=True)


def oldest_commit(repo_dir, commits):
    """The commit with the earliest commit date among the given ones, and its date."""
    dated = []
    for sha in commits:
        out = git(repo_dir, "log", "-1", "--format=%ct", sha)
        if out.returncode != 0:
            raise RuntimeError(f"commit {sha} not found in {repo_dir}")
        dated.append((int(out.stdout), sha))
    ts, sha = min(dated)
    return sha, time.strftime("%Y-%m-%d", time.gmtime(ts))


def run(args, cwd):
    start = time.time()
    proc = subprocess.run([GRAPHIFY, *args], cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    return proc, round(time.time() - start, 1)


def n_tokens(enc, path):
    return len(enc.encode_ordinary(path.read_text(errors="ignore")))


def build(repo, repo_dir, commits, enc, code_tokens, row):
    # 1. clean
    shutil.rmtree(repo_dir / "graphify-out", ignore_errors=True)

    # 2. checkout
    if git(repo_dir, "status", "--porcelain", "--untracked-files=no").stdout.strip():
        row["status"] = "skipped: tracked files modified"
        return
    row["commit"], row["commit_date"] = oldest_commit(repo_dir, commits)
    out = git(repo_dir, "checkout", "-q", row["commit"])
    if out.returncode != 0:
        row["status"] = f"checkout failed: {out.stderr.strip()[-200:]}"
        return

    # 3. graph
    proc, row["seconds_extract"] = run(["extract", ".", "--code-only"], repo_dir)
    if proc.returncode != 0:
        row["status"] = f"extract failed ({proc.returncode}): {proc.stderr.strip()[-200:]}"
        return
    m = re.search(r"graph\.json: (\d+) nodes, (\d+) edges, (\d+) communities", proc.stdout + proc.stderr)
    proc, row["seconds_cluster"] = run(["cluster-only", ".", "--no-label"], repo_dir)
    if proc.returncode != 0:
        row["status"] = f"cluster failed ({proc.returncode}): {proc.stderr.strip()[-200:]}"
        return
    graph, report = repo_dir / "graphify-out" / "graph.json", repo_dir / "graphify-out" / "GRAPH_REPORT.md"
    row.update(status="ok", tokens_code=code_tokens.get(repo, ""),
               tokens_report=n_tokens(enc, report), tokens_graph_json=n_tokens(enc, graph),
               mb_graph_json=round(graph.stat().st_size / 1e6, 1))
    if m:
        row.update(nodes=int(m[1]), edges=int(m[2]), communities=int(m[3]))


def main():
    only = set(sys.argv[1:])
    commits = {}  # repo -> set of base_commit of its selected issues
    with open(ISSUES) as f:
        for r in csv.DictReader(f):
            commits.setdefault(r["repo"], set()).add(r["base_commit"])
    with open(TOKENS) as f:
        code_tokens = {row["repo"]: int(row["tokens_code"]) for row in csv.DictReader(f)}
    enc = tiktoken.get_encoding(ENCODING)

    unknown = only - set(commits)
    if unknown:
        sys.exit(f"Unknown repo(s): {', '.join(sorted(unknown))}")

    rows = []
    for repo in sorted(only or commits):
        repo_dir = ROOT / "repos" / repo.split("/")[1]
        row = dict.fromkeys(COLUMNS, "")
        row["repo"] = repo
        if not repo_dir.exists():
            row["status"] = "not cloned"
            print(f"[SKIP] {repo}: not cloned")
        else:
            print(f"[RUN]  {repo}", flush=True)
            try:
                build(repo, repo_dir, commits[repo], enc, code_tokens, row)
            except subprocess.TimeoutExpired:
                row["status"] = f"timeout after {TIMEOUT}s"
            except RuntimeError as e:
                row["status"] = str(e)
            print(f"       {row['status']}  commit {row['commit'][:9]} ({row['commit_date']})  "
                  f"{row['seconds_extract']}s + {row['seconds_cluster']}s  report {row['tokens_report']} tokens",
                  flush=True)
        rows.append(row)

    if only:
        print("\nOnly some repos were run: data/graphify_results.csv was not written.")
        return
    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nWrote {len(rows)} repos to {OUT}")


if __name__ == "__main__":
    main()
