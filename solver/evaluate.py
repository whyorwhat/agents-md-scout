"""Evaluate patches as SWE-bench does, in Docker (Mac) or Apptainer (bre, which has no Docker); see solver/README.md.

For each patch: a fresh container of the instance's SWE-bench image, the patch applied with the official harness's
commands, then the instance's eval script from the dataset (it applies the test patch and runs the tests), graded with
SWE-bench's own code (swebench.harness.grading). The issue is resolved when all its FAIL_TO_PASS and PASS_TO_PASS
tests pass. solve_issues.py calls evaluate() right after each agent run; this script (re)evaluates saved runs, or the
gold patches with --gold, to check that the evaluation works where it runs.

Usage:
  python solver/evaluate.py data/solver_runs/MODEL/no_agents_md/run_1 [RUN_DIR ...] [--runtime apptainer]
  python solver/evaluate.py --gold [--language Go] [--instances ID ...]
"""
import argparse
import contextlib
import json
import tempfile
import threading
import time
import traceback
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from common import RUNS_DIR, ROOT, Images, container, load_instances, log, put_file

GOLD_DIR = RUNS_DIR / "gold"
EVAL_TIMEOUT = 1800  # seconds for the eval script, as the official harness (--timeout)
# The test suites of redis and valkey (a fork of redis) always listen on port 21079. Apptainer's containers share the
# node's network, unlike Docker's, so two of them at the same time collide ("couldn't open socket: address already in
# use") and the patch counts as not resolved: on bre the gold patches of redis-10095 and redis-11279 failed so (job
# 34057). Their evaluations take turns.
_port_locks = {"redis": threading.Lock()}


def port_family(repo) -> str:
    """The repos whose tests use the same fixed port; elsewhere the repo itself."""
    return "redis" if repo in ("redis/redis", "valkey-io/valkey") else repo


def port_lock(instance, runtime):
    family = port_family(instance["repo"])
    if runtime == "apptainer" and family in _port_locks:
        return _port_locks[family]
    return contextlib.nullcontext()


def evaluate(instance, patch, runtime, image, out_dir: Path, timeout=EVAL_TIMEOUT) -> dict:
    """Evaluate patch on instance in a fresh container of image; write test_output.txt and EVAL.json to out_dir and
    return the report. Mirrors run_instance of swebench.harness.run_evaluation."""
    from swebench import __version__ as swebench_version
    from swebench.harness.grading import get_eval_report
    from swebench.harness.run_evaluation import GIT_APPLY_CMDS
    from swebench.harness.utils import make_test_spec

    name = instance["instance_id"]
    spec = make_test_spec(instance)
    report = {"instance_id": name, "resolved": False, "patch_exists": bool(patch.strip()),
              "patch_successfully_applied": False, "timed_out": False, "runtime": runtime,
              "swebench_version": swebench_version}
    (out_dir / "test_output.txt").unlink(missing_ok=True)
    start = time.monotonic()
    if report["patch_exists"]:
        with tempfile.TemporaryDirectory(prefix="solver-eval-") as tmp, \
                container(runtime, image, {"cwd": "/testbed", "timeout": 600}) as env:
            (Path(tmp) / "patch.diff").write_text(patch)
            (Path(tmp) / "eval.sh").write_text(spec.eval_script)
            put_file(env, Path(tmp) / "patch.diff", "/swebench_eval/patch.diff")
            put_file(env, Path(tmp) / "eval.sh", "/swebench_eval/eval.sh")
            for attempt, apply in enumerate(GIT_APPLY_CMDS):
                if attempt:  # a failed attempt can leave partial changes: restart from a clean tree
                    env.execute({"command": "git checkout -- . ; git clean -fd"})
                result = env.execute({"command": f"{apply} /swebench_eval/patch.diff"})
                if result["returncode"] == 0:
                    report["patch_successfully_applied"] = True
                    break
            else:  # the chain can leave the patch applied while each command exited non-zero
                check = env.execute({"command": "git apply --check --reverse /swebench_eval/patch.diff"})
                report["patch_successfully_applied"] = check["returncode"] == 0
            if not report["patch_successfully_applied"]:
                report["apply_output"] = result["output"][-5000:]
            else:
                with port_lock(instance, runtime):
                    result = env.execute({"command": "/bin/bash /swebench_eval/eval.sh"}, timeout=timeout)
                output = result["output"]
                if result.get("extra", {}).get("exception_type") == "TimeoutExpired":
                    report["timed_out"] = True
                    output += f"\n\nTimeout error: {timeout} seconds exceeded."
                (out_dir / "test_output.txt").write_text(output)
                if not report["timed_out"]:  # as the official harness: a timeout is not resolved
                    prediction = {"instance_id": name, "model_patch": patch, "model_name_or_path": "solver"}
                    graded = get_eval_report(spec, prediction, str(out_dir / "test_output.txt"), True)[name]
                    report |= graded
    report["eval_duration_s"] = round(time.monotonic() - start, 1)
    (out_dir / "EVAL.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("run_dirs", nargs="*", type=Path,
                   help="run folders (…/run_K) whose patches to evaluate (default: all of data/solver_runs)")
    p.add_argument("--gold", action="store_true", help="evaluate the gold patches, into data/solver_runs/gold")
    p.add_argument("--instances", nargs="+", help="only these instance ids")
    p.add_argument("--language", nargs="+", choices=["Python", "Go", "C/C++"], help="only these languages")
    p.add_argument("--repo", nargs="+", help="only these repos (owner/name)")
    p.add_argument("--runtime", choices=["docker", "apptainer"], default="docker")
    p.add_argument("--workers", type=int, default=1, help="evaluations at the same time")
    p.add_argument("--timeout", type=int, default=EVAL_TIMEOUT, help="seconds for the tests of one patch")
    p.add_argument("--redo", action="store_true", help="also evaluate the patches that have an EVAL.json")
    args = p.parse_args()

    instances = load_instances(args.instances, args.language, args.repo)
    items = []  # (instance, folder with its patch, patch)
    if args.gold:
        for instance in instances:
            out = GOLD_DIR / instance["instance_id"]
            out.mkdir(parents=True, exist_ok=True)
            items.append((instance, out, instance["patch"]))
    else:
        run_dirs = args.run_dirs or sorted(d for d in RUNS_DIR.glob("*/*/run_*") if d.is_dir())
        for instance in instances:  # instance-major, so that each image is fetched once
            for run_dir in run_dirs:
                out = run_dir / instance["instance_id"]
                if (out / "RUN.json").is_file() and json.loads((out / "RUN.json").read_text())["final"]:
                    items.append((instance, out, (out / "patch.diff").read_text()))
    todo = [item for item in items if args.redo or not (item[1] / "EVAL.json").is_file()]
    log(f"{len(todo)} patches to evaluate ({len(items) - len(todo)} already evaluated), {args.runtime}, "
        f"{args.workers} at a time")
    images = Images(args.runtime, Counter(instance["instance_id"] for instance, _, _ in todo))

    def run(item):
        instance, out, patch = item
        label = f"{instance['instance_id']} ({out.parent.name if not args.gold else 'gold'})"
        try:
            report = evaluate(instance, patch, args.runtime, images.get(instance), out, args.timeout)
            log(f"{label}: {'resolved' if report['resolved'] else 'NOT resolved'}"
                f"{'' if report['patch_successfully_applied'] else ', patch not applied'}"
                f"{', timed out' if report['timed_out'] else ''}, {report['eval_duration_s']:.0f} s")
        except Exception as e:  # nothing is written: a new run of this script retries it
            log(f"{label}: evaluation failed ({type(e).__name__}: {e})\n{traceback.format_exc()}")
        finally:
            images.release(instance)

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(run, todo))
    if args.gold:
        reports = [json.loads((out / "EVAL.json").read_text()) for _, out, _ in items if (out / "EVAL.json").is_file()]
        failed = [r["instance_id"] for r in reports if not r["resolved"]]
        log(f"Gold patches: {len(reports) - len(failed)} of {len(reports)} evaluated resolved"
            + (f"; not resolved: {', '.join(failed)}" if failed else ""))
    log(f"Results in {(GOLD_DIR if args.gold else RUNS_DIR).relative_to(ROOT)}; summary: python solver/summarize.py")


if __name__ == "__main__":
    main()
