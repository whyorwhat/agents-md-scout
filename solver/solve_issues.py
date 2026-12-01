"""Run the coding agent (mini-swe-agent, bash only) on the selected issues, without an instruction file or with the
generated AGENTS.md of each issue (--agents-md); see solver/README.md (Mac) and solver/SOLVER_CLUSTER.md (bre).

Each run is mini's SWE-bench setup (`mini-extra swebench`): the prompt and agent of its swebench.yaml, the
instance's SWE-bench image with the repo at base_commit in /testbed, and the agent's `git diff` as the submitted
patch. On top of it, this runner adds what the experiment needs:
- only the issues of data/selected_issues.csv, read from data/swebench_instances.jsonl, each repeated (--runs)
- Apptainer as well as Docker (bre has no Docker), each image downloaded once for all its runs and evaluations
- the evaluation of each patch right after its run (evaluate.py), unless --no-evaluate
- a check that the container cannot see this project folder (gold patches, tests, repo history)
- resuming: a new invocation skips the runs that ended (RUN.json with final: true) and retries the others
- with --agents-md, the condition with the instruction file: the issue's AGENTS.md copied to /testbed/AGENTS.md
  before the agent starts, and the first step of the prompt's recommended workflow asking to read it (AGENTS_MD_STEP);
  nothing else changes

The models are local and have no price (Qwen3.6-27B served by vLLM on bre, a smaller Qwen in Ollama on the Mac), so
cost tracking is off and runs are bounded by the step limit; their cost is measured in tokens and time.

Outputs, per run: data/solver_runs/MODEL/CONDITION/run_K/INSTANCE/ (CONDITION: no_agents_md, or agents_md with
--agents-md) with trajectory.json, patch.diff, RUN.json (exit status, steps, tokens, time), EVAL.json and
test_output.txt; and run_K/preds.json in SWE-bench's format.

Usage (normally through solve_local.sh on the Mac and solve_cluster.slurm on bre):
  python solver/solve_issues.py --model hosted_vllm/qwen3.5:4b --api-base http://localhost:11434/v1 \
      -c model.model_kwargs.drop_params=false --instances gin-gonic__gin-1805 [--runs 1 2 3] [--agents-md [DIR]]
"""
import argparse
import hashlib
import json
import os
import re
import tempfile
import threading
import time
import traceback
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from itertools import zip_longest
from pathlib import Path

from common import RUNS_DIR, ROOT, Images, container, load_instances, log, project_visible, put_file
from evaluate import EVAL_TIMEOUT, evaluate, port_family

AGENTS_MD_DIR = ROOT / "data/generated_agents_md"  # the generator's outputs: INSTANCE/AGENTS.md
AGENTS_MD_DEST = "/testbed/AGENTS.md"  # the repository root in the SWE-bench images
# The only change to swebench.yaml's prompt in the condition with AGENTS.md: the first step of its recommended workflow
# (WORKFLOW_STEP) becomes AGENTS_MD_STEP, so the agent reads the file first, as agents that load AGENTS.md by themselves
# (Claude Code, Codex) have it from the start. The other steps stay the same.
WORKFLOW_STEP = "1. Analyze the codebase by finding and reading relevant files\n"
AGENTS_MD_STEP = ("1. Read /testbed/AGENTS.md, which describes this repository: how to build it and run its tests, "
                  "where the code and the tests of each behavior are, and pitfalls. Then analyze the codebase by "
                  "finding and reading relevant files\n")
# Exit statuses of a run that ended by itself: a new run would be another sample, not a retry. The others (an error
# of the model server, the container or the runner) are retried by the next invocation.
FINAL = {"Submitted", "LimitsExceeded", "TimeExceeded", "RepeatedFormatError", "ContextWindowExceededError"}
_preds_lock = threading.Lock()
_stop = threading.Event()


def build_config(args) -> dict:
    """mini's swebench.yaml (the benchmark's prompt, agent and environment), with the limits and model of args."""
    from minisweagent.config import get_config_from_spec
    from minisweagent.utils.serialize import recursive_merge

    model_kwargs = {"api_base": args.api_base, "temperature": args.temperature,
                    "reasoning_effort": args.reasoning_effort}
    # No price for local models: without ignore_errors mini would stop at the first call, and no cost cap applies
    overrides = {"agent": {"step_limit": args.step_limit, "cost_limit": 0},
                 "model": {"model_name": args.model, "cost_tracking": "ignore_errors",
                           "model_kwargs": {k: v for k, v in model_kwargs.items() if v is not None}}}
    if args.command_timeout:
        overrides["environment"] = {"timeout": args.command_timeout}
    config = recursive_merge(get_config_from_spec("swebench.yaml"), overrides,
                             *[get_config_from_spec(spec) for spec in args.config])
    if args.agents_md:
        template = config["agent"]["instance_template"]
        if template.count(WORKFLOW_STEP) != 1:
            raise SystemExit(f"The prompt has no single step '{WORKFLOW_STEP.strip()}' to start with AGENTS.md")
        config["agent"]["instance_template"] = template.replace(WORKFLOW_STEP, AGENTS_MD_STEP)
    return config


def usage_totals(messages) -> dict:
    totals = {"prompt_tokens": 0, "completion_tokens": 0}
    for message in messages:
        usage = (message.get("extra", {}).get("response") or {}).get("usage") or {}
        for key in totals:
            totals[key] += usage.get(key) or 0
    return totals


def update_preds(run_dir: Path, name, model, patch):
    with _preds_lock:
        path = run_dir / "preds.json"
        preds = json.loads(path.read_text()) if path.exists() else {}
        preds[name] = {"model_name_or_path": model, "instance_id": name, "model_patch": patch}
        path.write_text(json.dumps(preds, indent=2) + "\n")


def agents_md_file(args, name) -> Path:
    return args.agents_md / name / "AGENTS.md"


def is_done(out: Path) -> bool:
    try:
        return json.loads((out / "RUN.json").read_text())["final"]
    except (OSError, ValueError, KeyError):
        return False


def solve(instance, run, run_dir: Path, config, args, images: Images):
    """One run of the agent on instance, then (unless --no-evaluate) the evaluation of its patch."""
    from minisweagent.agents.default import DefaultAgent
    from minisweagent.models import get_model

    name = instance["instance_id"]
    out = run_dir / name
    out.mkdir(parents=True, exist_ok=True)
    for stale in ("trajectory.json", "patch.diff", "RUN.json", "EVAL.json", "test_output.txt"):
        (out / stale).unlink(missing_ok=True)  # never mix files of different runs
    image = images.get(instance)
    trajectory = out / "trajectory.json"
    agent, exit_status, submission, extra, bash_env = None, None, "", {}, None
    start = time.monotonic()
    try:
        with container(args.runtime, image, config["environment"]) as env:
            if project_visible(env):
                _stop.set()
                raise RuntimeError(f"the container can see {ROOT}, which holds the gold patches: see "
                                   "solver/SOLVER_CLUSTER.md (If something fails)")
            # swebench.yaml sources /root/.bashrc before each command (BASH_ENV) to activate the conda env of the
            # Python images. In the Multilingual images that file activates a conda that is not installed: its error
            # would come first in every output, so mini would never see the submission. Drop it when it fails.
            bash_env = "BASH_ENV" in env.config.env
            if bash_env and env.execute({"command": "true"})["output"].strip():
                env.config.env.pop("BASH_ENV")
                bash_env = False
            if args.agents_md:
                # Untracked, so it stays out of the agent's `git diff`; the evaluation starts from a fresh container
                put_file(env, agents_md_file(args, name), AGENTS_MD_DEST)
                if env.execute({"command": f"test -s {AGENTS_MD_DEST}"})["returncode"] != 0:
                    raise RuntimeError(f"{AGENTS_MD_DEST} is not visible in the container")
            agent = DefaultAgent(get_model(config=config["model"]), env, **config["agent"], output_path=trajectory)
            info = agent.run(instance["problem_statement"])
            exit_status, submission = info.get("exit_status"), info.get("submission") or ""
    except Exception as e:
        exit_status = type(e).__name__
        extra = {"exception_str": str(e), "traceback": traceback.format_exc()}
        if agent is None:  # the container or the model could not start: nothing to record, retried next time
            raise
    finally:
        if agent is not None:
            agent.save(trajectory, {"info": {"exit_status": exit_status, "submission": submission, **extra},
                                    "instance_id": name})
    duration = time.monotonic() - start
    final = exit_status in FINAL
    (out / "patch.diff").write_text(submission)
    agents_md = agents_md_file(args, name) if args.agents_md else None
    summary = {"instance_id": name, "language": instance["language"], "repo": instance["repo"], "run": run,
               "condition": args.condition, "model": args.model,
               "agents_md": str(agents_md.relative_to(ROOT) if agents_md.is_relative_to(ROOT) else agents_md)
               if agents_md else None,
               "agents_md_sha256": hashlib.sha256(agents_md.read_bytes()).hexdigest() if agents_md else None,
               "runtime": args.runtime, "image": instance["image"],
               "exit_status": exit_status, "final": final, "submitted": exit_status == "Submitted",
               "patch_lines": len(submission.splitlines()), "steps": agent.n_calls,
               **usage_totals(agent.messages), "duration_s": round(duration, 1),
               "step_limit": config["agent"]["step_limit"], "bash_env": bash_env}
    (out / "RUN.json").write_text(json.dumps(summary, indent=2) + "\n")
    if not final:
        return f"{exit_status} (not final: retried by the next invocation), {agent.n_calls} steps, {duration:.0f} s"
    update_preds(run_dir, name, args.model, submission)
    result = f"{exit_status}, {agent.n_calls} steps, {len(submission.splitlines())} patch lines, {duration:.0f} s"
    if args.evaluate:
        report = evaluate(instance, submission, args.runtime, image, out, args.eval_timeout)
        result += ", " + ("RESOLVED" if report["resolved"] else "not resolved")
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = p.add_argument_group("issues")
    g.add_argument("--instances", nargs="+", help="instance ids (default: all of data/selected_issues.csv)")
    g.add_argument("--language", nargs="+", choices=["Python", "Go", "C/C++"], help="only these languages")
    g.add_argument("--repo", nargs="+", help="only these repos (owner/name)")
    g.add_argument("--runs", nargs="+", type=int, default=[1], help="run numbers, e.g. 1 2 3 (default: 1)")
    g = p.add_argument_group("condition")
    g.add_argument("--agents-md", nargs="?", type=Path, const=AGENTS_MD_DIR, metavar="DIR",
                   help="run with the generated AGENTS.md of each issue, DIR/INSTANCE/AGENTS.md (DIR defaults to "
                        "data/generated_agents_md): copied to /testbed/AGENTS.md and mentioned in the prompt; outputs "
                        "in agents_md/ instead of no_agents_md/")
    g = p.add_argument_group("model")
    g.add_argument("--model", required=True,
                   help="litellm model name: hosted_vllm/Qwen/Qwen3.6-27B (vLLM, bre) or hosted_vllm/qwen3.5:4b "
                        "(Ollama, Mac)")
    g.add_argument("--api-base", help="URL of the model server's OpenAI-compatible API: vLLM's "
                                      "http://127.0.0.1:PORT/v1 or Ollama's http://localhost:11434/v1")
    g.add_argument("--temperature", type=float)
    g.add_argument("--reasoning-effort")
    g.add_argument("-c", "--config", action="append", default=[],
                   help="extra mini config, as KEY=VALUE or a yaml file, merged last "
                        "(e.g. -c model.model_kwargs.drop_params=false)")
    g = p.add_argument_group("limits")
    g.add_argument("--step-limit", type=int, default=75, help="model calls per run (course template: 75)")
    g.add_argument("--command-timeout", type=int, help="seconds per agent command (default: swebench.yaml's 60)")
    g = p.add_argument_group("execution")
    g.add_argument("--runtime", choices=["docker", "apptainer"], default="docker")
    g.add_argument("--workers", type=int, default=1, help="runs at the same time")
    g.add_argument("--start-deadline", type=int, default=0,
                   help="seconds after which no new run starts, so that a Slurm job ends cleanly (0: none)")
    g.add_argument("--no-evaluate", dest="evaluate", action="store_false", help="do not evaluate the patches")
    g.add_argument("--eval-timeout", type=int, default=EVAL_TIMEOUT, help="seconds for the tests of one patch")
    g.add_argument("--output", type=Path, default=RUNS_DIR, help="root of the outputs (default: data/solver_runs)")
    g.add_argument("--redo", action="store_true", help="also repeat the runs that ended")
    args = p.parse_args()

    instances = load_instances(args.instances, args.language, args.repo)
    args.condition = "agents_md" if args.agents_md else "no_agents_md"
    if args.agents_md:
        args.agents_md = args.agents_md.resolve()  # the runs work from another folder (os.chdir below)
        missing = [i["instance_id"] for i in instances if not agents_md_file(args, i["instance_id"]).is_file()]
        if missing:
            raise SystemExit(f"No AGENTS.md in {args.agents_md} for {len(missing)} issues: {', '.join(missing[:10])}")
    config = build_config(args)
    model_tag = re.sub(r"[^A-Za-z0-9._-]", "_", args.model.split("/")[-1])
    root = args.output.resolve() / model_tag / args.condition
    # Issues interleaved across repos (one of each repo in turn), so that the runs going on at the same time are
    # rarely of the same repo: the agents of two redis or valkey issues could otherwise run their tests together on
    # the same fixed port (evaluate.port_lock). The runs of an issue stay together, so its image is fetched once.
    by_family = defaultdict(list)
    for instance in instances:
        by_family[port_family(instance["repo"])].append(instance)
    interleaved = [i for group in zip_longest(*by_family.values()) for i in group if i is not None]
    items = [(instance, run) for instance in interleaved for run in args.runs]
    todo = [(i, r) for i, r in items if args.redo or not is_done(root / f"run_{r}" / i["instance_id"])]
    log(f"{len(todo)} runs to do ({len(items) - len(todo)} already ended) on {len(instances)} issues, "
        f"{args.condition}" + (f" (files from {args.agents_md})" if args.agents_md else "") + ", "
        f"{args.model}, {args.runtime}, {args.workers} at a time, step limit {args.step_limit}, "
        f"outputs in {root.relative_to(ROOT) if root.is_relative_to(ROOT) else root}")
    # Run from an empty folder: if Apptainer mounts the current folder, the agent sees nothing in it
    os.chdir(tempfile.mkdtemp(prefix="solver-cwd-"))
    images = Images(args.runtime, Counter(i["instance_id"] for i, _ in todo))
    started = time.monotonic()
    counter = iter(range(1, len(todo) + 1))
    counter_lock = threading.Lock()

    def run(item):
        instance, run_number = item
        label = f"{instance['instance_id']} run {run_number}"
        try:
            if _stop.is_set():
                return
            if args.start_deadline and time.monotonic() - started > args.start_deadline:
                log(f"Not started {label}: past --start-deadline")
                return
            with counter_lock:
                position = next(counter)
            log(f"[{position}/{len(todo)}] Start {label}")
            result = solve(instance, run_number, root / f"run_{run_number}", config, args, images)
            log(f"[{position}/{len(todo)}] End {label}: {result}")
        except Exception as e:
            log(f"Failed {label} ({type(e).__name__}: {e}); retried by the next invocation\n{traceback.format_exc()}")
        finally:
            images.release(instance)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(run, todo))
    if _stop.is_set():
        raise SystemExit("Stopped: the container could see the project folder (see the log above)")
    log("Done; summary: python solver/summarize.py")


if __name__ == "__main__":
    main()
