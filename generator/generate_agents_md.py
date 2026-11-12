"""Generate an AGENTS.md for one labeled repo using mini-swe-agent.

The agent gets the repo source at the issue's base_commit plus GRAPH_REPORT.md (it can explore and run commands).
The repo copy is made with `git archive`, so it has no git history (no access to later commits / the fix).

With --image the agent's commands run in a Docker container of that image (e.g. golang:1.12 for gin) that has the
sandbox mounted at /work, so toolchain commands (go build, go test, ...) work and the host is not exposed.
Without --image commands run on the host.

Usage: python generator/generate_agents_md.py gin-gonic__gin-1805 [--image golang:1.12] [--model openai/gpt-6-luna]
"""
import argparse
import csv
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")


def issue_row(instance):
    with open(ROOT / "data/selected_issues.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["instance_id"] == instance:
                return row
    raise SystemExit(f"{instance} not found in data/selected_issues.csv")


def export_repo(row, dest):
    """Copy the repo at base_commit into dest, without .git."""
    clone = ROOT / "repos" / row["repo"].split("/")[1]
    archive = subprocess.run(["git", "-C", str(clone), "archive", row["base_commit"]],
                             check=True, capture_output=True).stdout
    dest.mkdir(parents=True)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=archive, check=True)


def trajectory_stats(path):
    """Cost, model calls and token totals from a mini trajectory file."""
    info = json.loads(path.read_text())
    tokens = {"prompt_tokens": 0, "completion_tokens": 0}

    def walk(o):
        if isinstance(o, dict):
            if "prompt_tokens" in o:
                tokens["prompt_tokens"] += o["prompt_tokens"]
                tokens["completion_tokens"] += o.get("completion_tokens", 0)
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    walk(info["messages"])
    stats = info["info"]["model_stats"]
    return {"cost_usd": stats["instance_cost"], "api_calls": stats["api_calls"],
            "exit_status": info["info"].get("exit_status"), **tokens}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("instance")
    p.add_argument("--model", default="openai/gpt-6-luna")
    p.add_argument("--cost-limit", type=float, default=1.0)
    p.add_argument("--image", help="Docker image to run the agent's commands in (default: run on the host)")
    p.add_argument("--command-timeout", type=int, default=600, help="seconds per command in Docker")
    args = p.parse_args()

    report = ROOT / "data/labeled_graphs" / args.instance / "GRAPH_REPORT.md"
    out_dir = ROOT / "data/generated_agents_md" / args.instance
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in ("AGENTS.md", "trajectory.json", "COMPLETE.json"):  # never mix files of different runs
        (out_dir / stale).unlink(missing_ok=True)
    task = (HERE / "generate_agents_md.md").read_text()

    with tempfile.TemporaryDirectory(prefix="agentsmd_", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        workdir = tmp / "repo"
        export_repo(issue_row(args.instance), workdir)
        shutil.copy(report, tmp / "GRAPH_REPORT.md")  # next to the repo, not inside it
        cmd = ["mini", "-m", args.model, "-t", task, "-y", "--exit-immediately", "-l", str(args.cost_limit),
               "-o", str(out_dir / "trajectory.json")]
        if args.image:
            cmd += ["--environment-class", "docker",
                    "-c", "mini.yaml",  # passing any -c replaces the default config, so re-add it
                    "-c", f"environment.image={json.dumps(args.image)}",
                    "-c", "environment.cwd=\"/work/repo\"",
                    "-c", f"environment.timeout={args.command_timeout}",
                    "-c", f"environment.run_args={json.dumps(['--rm', '-v', f'{tmp}:/work'])}"]
        start = time.monotonic()
        subprocess.run(cmd, cwd=workdir, env=os.environ, check=False)
        duration = time.monotonic() - start
        result = workdir / "AGENTS.md"
        if result.exists():
            shutil.copy(result, out_dir / "AGENTS.md")
            print(f"Wrote {out_dir / 'AGENTS.md'}")
        else:
            print("Agent did not produce AGENTS.md; see trajectory.json")

    trajectory = out_dir / "trajectory.json"
    if trajectory.exists():
        summary = {"instance": args.instance, "model": args.model, "image": args.image,
                   "agents_md_written": (out_dir / "AGENTS.md").exists(),
                   "duration_s": round(duration, 1), **trajectory_stats(trajectory)}
        print(f"Cost ${summary['cost_usd']:.4f} | {summary['api_calls']} model calls | "
              f"tokens in {summary['prompt_tokens']} / out {summary['completion_tokens']} | "
              f"time {summary['duration_s']}s")
        if summary["agents_md_written"]:
            (out_dir / "COMPLETE.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
