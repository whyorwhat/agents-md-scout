"""
Build one Graphify graph per issue, from the code of the repo at the issue's `base_commit` only
(no model is called), and write the time and the size of each graph to data/graphify_results.csv.

For each issue in data/selected_issues.csv (its repo cloned in repos/) it:
    1. deletes <repo>/graphify-out/ if it exists;
    2. checks out the issue's `base_commit` (the commit the graph and the instruction file are
       built from, see section 3 of docs/GENERATOR.md);
    3. runs, inside the repo:
           graphify extract . --code-only
           graphify cluster-only . --no-label
    4. keeps GRAPH_REPORT.md and a gzipped graph.json in data/graphs/<instance_id>/, and deletes
       <repo>/graphify-out/ (graph.html and the cache are not kept).

After the issues of a repo, the clone is checked out back on the commit or branch it was on, and has
no graphify-out/. A repo with changes to tracked files is skipped.

data/graphify_results.csv is written after every issue, so an interrupted run can be resumed:
issues already built (status ok and files in data/graphs/) are skipped, unless --force is given.
To use graph.json with `graphify query/path/explain --graph`, unzip it first (gunzip -k).

Requires graphifyy and tiktoken (pip install graphifyy tiktoken).

Usage:
    python3 scripts/run_graphify.py                          # all issues
    python3 scripts/run_graphify.py gin-gonic/gin            # only the issues of the listed repos
    python3 scripts/run_graphify.py django__django-14404     # only the listed issues
    python3 scripts/run_graphify.py --force gin-gonic/gin    # rebuild even if already built
"""
import csv
import gzip
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import tiktoken

ROOT = Path(__file__).resolve().parent.parent
ISSUES = ROOT / "data" / "selected_issues.csv"
OUT = ROOT / "data" / "graphify_results.csv"
GRAPHS = ROOT / "data" / "graphs"
ENCODING = "o200k_base"  # same estimate as count_repo_tokens.py
TIMEOUT = 3600  # seconds per command
GRAPHIFY = shutil.which("graphify") or str(Path(sys.executable).parent / "graphify")
COLUMNS = ["repo", "instance_id", "status", "commit", "commit_date", "seconds_extract", "seconds_cluster",
           "nodes", "edges", "communities", "tokens_report", "mb_graph_json", "mb_graph_json_gz"]


def git(repo_dir, *args):
    return subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, text=True)


def run(args, cwd):
    start = time.time()
    proc = subprocess.run([GRAPHIFY, *args], cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT)
    return proc, round(time.time() - start, 1)


def build(issue, repo_dir, enc, row):
    """Build the graph of one issue and fill `row`. graphify-out/ is always removed at the end."""
    out_dir = repo_dir / "graphify-out"
    shutil.rmtree(out_dir, ignore_errors=True)
    try:
        row["commit"] = issue["base_commit"]
        out = git(repo_dir, "checkout", "-q", row["commit"])
        if out.returncode != 0:
            row["status"] = f"checkout failed: {out.stderr.strip()[-200:]}"
            return
        ts = int(git(repo_dir, "log", "-1", "--format=%ct").stdout)
        row["commit_date"] = time.strftime("%Y-%m-%d", time.gmtime(ts))

        proc, row["seconds_extract"] = run(["extract", ".", "--code-only"], repo_dir)
        if proc.returncode != 0:
            row["status"] = f"extract failed ({proc.returncode}): {proc.stderr.strip()[-200:]}"
            return
        m = re.search(r"graph\.json: (\d+) nodes, (\d+) edges, (\d+) communities", proc.stdout + proc.stderr)
        proc, row["seconds_cluster"] = run(["cluster-only", ".", "--no-label"], repo_dir)
        if proc.returncode != 0:
            row["status"] = f"cluster failed ({proc.returncode}): {proc.stderr.strip()[-200:]}"
            return

        dest = GRAPHS / issue["instance_id"]
        shutil.rmtree(dest, ignore_errors=True)
        dest.mkdir(parents=True)
        report, graph = out_dir / "GRAPH_REPORT.md", out_dir / "graph.json"
        shutil.copy2(report, dest / "GRAPH_REPORT.md")
        with open(graph, "rb") as src, gzip.open(dest / "graph.json.gz", "wb", compresslevel=6) as dst:
            shutil.copyfileobj(src, dst)
        row.update(status="ok", tokens_report=len(enc.encode_ordinary(report.read_text(errors="ignore"))),
                   mb_graph_json=round(graph.stat().st_size / 1e6, 1),
                   mb_graph_json_gz=round((dest / "graph.json.gz").stat().st_size / 1e6, 1))
        if m:
            row.update(nodes=int(m[1]), edges=int(m[2]), communities=int(m[3]))
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)


def built(row):
    d = GRAPHS / row["instance_id"]
    return row["status"] == "ok" and (d / "GRAPH_REPORT.md").exists() and (d / "graph.json.gz").exists()


def save(results):
    with open(OUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(sorted(results.values(), key=lambda r: (r["repo"], r["commit_date"], r["instance_id"])))


def main():
    args = sys.argv[1:]
    force = "--force" in args
    only = {a for a in args if a != "--force"}
    with open(ISSUES) as f:
        issues = list(csv.DictReader(f))
    unknown = only - {r["repo"] for r in issues} - {r["instance_id"] for r in issues}
    if unknown:
        sys.exit(f"Unknown repo(s) or issue(s): {', '.join(sorted(unknown))}")
    todo = [r for r in issues if not only or r["repo"] in only or r["instance_id"] in only]

    results = {}  # instance_id -> row, starting from the previous runs
    if OUT.exists():
        with open(OUT) as f:
            results = {r["instance_id"]: r for r in csv.DictReader(f) if r.get("instance_id")}
    enc = tiktoken.get_encoding(ENCODING)

    by_repo = {}
    for r in todo:
        by_repo.setdefault(r["repo"], []).append(r)
    for repo, repo_issues in sorted(by_repo.items()):
        repo_dir = ROOT / "repos" / repo.split("/")[1]
        if not force:
            repo_issues = [r for r in repo_issues if not (r["instance_id"] in results and built(results[r["instance_id"]]))]
        if not repo_issues:
            print(f"[DONE] {repo}: all issues already built")
            continue
        if not repo_dir.exists():
            print(f"[SKIP] {repo}: not cloned")
            continue
        if git(repo_dir, "status", "--porcelain", "--untracked-files=no").stdout.strip():
            print(f"[SKIP] {repo}: tracked files modified")
            continue

        branch = git(repo_dir, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        start = branch if branch != "HEAD" else git(repo_dir, "rev-parse", "HEAD").stdout.strip()
        print(f"[RUN]  {repo}: {len(repo_issues)} issues", flush=True)
        try:
            for issue in repo_issues:
                row = dict.fromkeys(COLUMNS, "")
                row.update(repo=repo, instance_id=issue["instance_id"])
                try:
                    build(issue, repo_dir, enc, row)
                except subprocess.TimeoutExpired:
                    row["status"] = f"timeout after {TIMEOUT}s"
                print(f"       {issue['instance_id']:32} {row['status']}  {row['commit'][:9]} ({row['commit_date']})  "
                      f"{row['seconds_extract']}s + {row['seconds_cluster']}s  report {row['tokens_report']} tokens  "
                      f"graph.json.gz {row['mb_graph_json_gz']} MB", flush=True)
                results[issue["instance_id"]] = row
                save(results)
        finally:
            git(repo_dir, "checkout", "-q", start)

    print(f"\n{sum(built(r) for r in results.values())} of {len(issues)} issues built, results in {OUT}")


if __name__ == "__main__":
    main()
