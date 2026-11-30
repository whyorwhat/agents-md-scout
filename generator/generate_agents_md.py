"""Generate an AGENTS.md for one labeled repo using mini-swe-agent.

The agent gets the repo source at the issue's base_commit plus GRAPH_REPORT.md (it can explore and run commands).
The repo copy is made with `git archive`, so it has no git history (no access to later commits / the fix).

With --image the agent's commands run in a Docker container of that image (e.g. golang:1.12 for gin) that has the
sandbox mounted at /work, so toolchain commands (go build, go test, ...) work and the host is not exposed.
Without --image commands run on the host.
With --runtime apptainer (for the bre cluster, which has no Docker) the same is done with Apptainer and a .sif or
docker:// image (see docs/GENERATOR_CLUSTER.md).
With --image swebench the image is the instance's SWE-bench image, which has the repo's toolchain and dependencies.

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
# Set on some clusters for internet access; Apptainer's --cleanenv would otherwise drop them.
PROXY_VARS = ["http_proxy", "https_proxy", "no_proxy", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY"]


def issue_row(instance):
    with open(ROOT / "data/selected_issues.csv", newline="") as f:
        for row in csv.DictReader(f):
            if row["instance_id"] == instance:
                return row
    raise SystemExit(f"{instance} not found in data/selected_issues.csv")


def export_repo(row, dest, clone=None):
    """Copy the repo at base_commit into dest, without .git. clone defaults to repos/<name>."""
    clone = clone or ROOT / "repos" / row["repo"].split("/")[1]
    archive = subprocess.run(["git", "-C", str(clone), "archive", row["base_commit"]],
                             check=True, capture_output=True).stdout
    dest.mkdir(parents=True)
    subprocess.run(["tar", "-x", "-C", str(dest)], input=archive, check=True)


def swebench_image(instance, runtime):
    """The instance's SWE-bench image, named as mini's swebench runner does. It has the repo in /testbed."""
    name = f"docker.io/swebench/sweb.eval.x86_64.{instance.replace('__', '_1776_')}:latest".lower()
    return f"docker://{name}" if runtime == "apptainer" else name


def already_done(out_dir, report):
    """Why the last run in out_dir should not be repeated with report (a path relative to ROOT), or None. That is when
    it used the same report and wrote AGENTS.md, or was stopped by the agent's cost or time limit: a new run would
    most likely stop the same way and cost as much again."""
    for name in ("RUN.json", "COMPLETE.json"):  # runs from before RUN.json existed only have COMPLETE.json
        try:
            run = json.loads((out_dir / name).read_text())
        except (OSError, ValueError):
            continue
        # runs from before the report was recorded used the old labeled report, so they never match
        if run.get("report", f"data/labeled_graphs/{out_dir.name}/GRAPH_REPORT.md") != report:
            return None
        if run.get("agents_md_written"):
            return "AGENTS.md already written"
        if run.get("exit_status") in ("LimitsExceeded", "TimeExceeded"):
            return f"the last run stopped with {run['exit_status']}"
        return None
    return None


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
    p.add_argument("--cost-limit", type=float, default=0.025, help="spending cap in dollars for one run")
    p.add_argument("--image", help="container image to run the agent's commands in (default: run on the host); "
                                   "with --runtime apptainer a .sif file or docker://...; "
                                   "'swebench' for the instance's SWE-bench image")
    p.add_argument("--runtime", choices=["docker", "apptainer"], default="docker",
                   help="container runtime for --image (apptainer on the bre cluster)")
    p.add_argument("--command-timeout", type=int, default=600, help="seconds per command in the container")
    p.add_argument("--report", type=Path,
                   help="graph report given to the agent (default: data/labeled_graphs_cluster/INSTANCE/graphify-out/GRAPH_REPORT.md)")
    p.add_argument("--clone", type=Path, help="git clone of the repo (default: repos/<name>)")
    p.add_argument("--wall-time-limit", type=int, default=0,
                   help="seconds after which the agent stops starting new steps (default 0: no limit)")
    p.add_argument("--skip-done", action="store_true",
                   help="do nothing if a previous run wrote AGENTS.md or was stopped by the cost or time limit")
    args = p.parse_args()

    report = args.report or ROOT / "data/labeled_graphs_cluster" / args.instance / "graphify-out" / "GRAPH_REPORT.md"
    if not report.is_file():
        raise SystemExit(f"{report} not found")
    image = swebench_image(args.instance, args.runtime) if args.image == "swebench" else args.image
    out_dir = ROOT / "data/generated_agents_md" / args.instance
    report_rel = os.path.relpath(report, ROOT)
    if args.skip_done and (reason := already_done(out_dir, report_rel)):
        print(f"Skipped {args.instance}: {reason}")
        return
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in ("AGENTS.md", "trajectory.json", "COMPLETE.json", "RUN.json"):  # never mix files of different runs
        (out_dir / stale).unlink(missing_ok=True)
    task = (HERE / "generate_agents_md.md").read_text()

    with tempfile.TemporaryDirectory(prefix="agentsmd_", ignore_cleanup_errors=True) as tmp:
        sandbox = Path(tmp) / "work"  # all the agent sees: mounted at /work in a container
        workdir = sandbox / "repo"
        export_repo(issue_row(args.instance), workdir, args.clone)
        shutil.copy(report, sandbox / "GRAPH_REPORT.md")  # next to the repo, not inside it
        cmd = ["mini", "-m", args.model, "-t", task, "-y", "--exit-immediately", "-l", str(args.cost_limit),
               "-o", str(out_dir / "trajectory.json")]
        env = os.environ
        mounts = [(sandbox, "/work")]
        if args.image == "swebench":
            # The image has the repo in /testbed, with its dependencies installed for that folder. Mounting the repo
            # copy over it makes them use the copy (at base_commit, without git history) and hides the image's git
            # history.
            mounts.append((workdir, "/testbed"))
        if image or args.wall_time_limit:
            cmd += ["-c", "mini.yaml"]  # passing any -c replaces the default config, so re-add it
        if args.wall_time_limit:
            cmd += ["-c", f"agent.wall_time_limit_seconds={args.wall_time_limit}"]
        if image:
            cmd += ["-c", f"environment.image={json.dumps(image)}",
                    "-c", "environment.cwd=\"/work/repo\"",
                    "-c", f"environment.timeout={args.command_timeout}"]
        if image and args.runtime == "docker":
            run_args = ["--rm"] + [arg for src, dest in mounts for arg in ("-v", f"{src}:{dest}")]
            cmd += ["--environment-class", "docker", "-c", f"environment.run_args={json.dumps(run_args)}"]
        elif image:
            # --workdir keeps the container's /tmp on disk, outside /work, and --home gives it a home folder on disk:
            # with --contain alone both are a small in-memory filesystem (64 MB by default). Without --home, Go's build
            # cache filled the home ("no space left on device") in all 8 gin runs of 28 November 2026, and the agent
            # wrote GOCACHE=/tmp/... into every command of AGENTS.md (the solver had the same fix, commit a9a6d27).
            # --cleanenv keeps the host environment, and so the API key, out of the agent's commands. No --fakeroot
            # (one of mini's defaults): on bre it runs a fakeroot binary inside the container, which fails in old
            # images such as golang:1.12 (missing shared library).
            container_tmp = Path(tmp) / "container"
            (container_tmp / "home").mkdir(parents=True)
            exec_args = ["--contain", "--cleanenv", "--workdir", str(container_tmp),
                         "--home", f"{container_tmp / 'home'}:{Path.home()}"]
            exec_args += [arg for src, dest in mounts for arg in ("--bind", f"{src}:{dest}")]
            cmd += ["--environment-class", "apptainer_env.ApptainerEnvironment",
                    "-c", "environment.executable=\"apptainer\"",
                    "-c", f"environment.exec_args={json.dumps(exec_args)}",
                    "-c", f"environment.forward_env={json.dumps(PROXY_VARS)}"]
            env = {**os.environ, "PYTHONPATH": str(HERE)}  # so that mini can import apptainer_env
        start = time.monotonic()
        subprocess.run(cmd, cwd=workdir, env=env, check=False)
        duration = time.monotonic() - start
        result = workdir / "AGENTS.md"
        if result.exists():
            shutil.copy(result, out_dir / "AGENTS.md")
            print(f"Wrote {out_dir / 'AGENTS.md'}")
        else:
            print("Agent did not produce AGENTS.md; see trajectory.json")
        # Go makes its module cache read-only, which would stop the temporary directory from being deleted
        subprocess.run(["chmod", "-R", "u+w", tmp], check=False, capture_output=True)

    trajectory = out_dir / "trajectory.json"
    if trajectory.exists():
        summary = {"instance": args.instance, "model": args.model, "image": image,
                   "report": report_rel, "cost_limit": args.cost_limit,
                   "agents_md_written": (out_dir / "AGENTS.md").exists(),
                   "duration_s": round(duration, 1), **trajectory_stats(trajectory)}
        print(f"Cost ${summary['cost_usd']:.4f} | {summary['api_calls']} model calls | "
              f"tokens in {summary['prompt_tokens']} / out {summary['completion_tokens']} | "
              f"time {summary['duration_s']}s")
        (out_dir / "RUN.json").write_text(json.dumps(summary, indent=2) + "\n")  # every run that reached the agent
        if summary["agents_md_written"]:
            (out_dir / "COMPLETE.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()
