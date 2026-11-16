"""Code shared by the issue solver (solve_issues.py) and its evaluator (evaluate.py); see solver/README.md.

The issues come from data/swebench_instances.jsonl (written by export_instances.py), so the runs never download the
dataset. The agent's commands and the tests run in the instance's SWE-bench image: with Docker on the Mac, with
Apptainer on bre (no Docker there), through the generator's ApptainerEnvironment.
"""
import copy
import csv
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTANCES_FILE = ROOT / "data/swebench_instances.jsonl"
RUNS_DIR = ROOT / "data/solver_runs"
sys.path.insert(0, str(ROOT / "generator"))  # apptainer_env.py is shared with the generator
# Set on some clusters for internet access; Apptainer's --cleanenv would otherwise drop them.
PROXY_VARS = ["http_proxy", "https_proxy", "no_proxy", "HTTP_PROXY", "HTTPS_PROXY", "NO_PROXY"]
# Apptainer's own messages, which it prints before the command's output (e.g. "WARNING: ..." or "INFO:    ...")
APPTAINER_MESSAGE = re.compile(r"^(WARNING|INFO):\s")


def strip_apptainer_messages(output: dict) -> dict:
    """Remove Apptainer's WARNING and INFO lines from the start of a command's output, in place.

    mini recognizes the submission only when the output's first line is COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT. On bre
    Apptainer printed a warning before every output, so the pilot's agent (job of 16 November, gin-gonic__gin-1805)
    submitted ten times and was never heard, until the step limit. FATAL lines (real failures) are kept.
    """
    lines = output.get("output", "").splitlines(keepends=True)
    n = 0
    while n < len(lines) and APPTAINER_MESSAGE.match(lines[n]):
        n += 1
    if n:
        output["output"] = "".join(lines[n:])
    return output


def _apptainer_class():
    from apptainer_env import ApptainerEnvironment

    class SolverApptainerEnvironment(ApptainerEnvironment):
        def _check_finished(self, output: dict):
            # execute() returns this same dict, so the agent sees the output without the messages too
            super()._check_finished(strip_apptainer_messages(output))

    return SolverApptainerEnvironment


def log(message):
    print(f"{time.strftime('%H:%M:%S')} {message}", flush=True)


def load_instances(ids=None, languages=None, repos=None):
    """Dataset rows of the issues in data/selected_issues.csv, in the CSV's order, with its `language` added.
    ids, languages and repos (owner/name) restrict the selection; each is a list, or None for no restriction."""
    if not INSTANCES_FILE.is_file():
        raise SystemExit(f"No {INSTANCES_FILE.relative_to(ROOT)}: run solver/export_instances.py (on the Mac)")
    rows = {}
    with open(INSTANCES_FILE) as f:
        for line in f:
            row = json.loads(line)
            rows[row["instance_id"]] = row
    with open(ROOT / "data/selected_issues.csv", newline="") as f:
        selected = list(csv.DictReader(f))
    if ids:
        unknown = set(ids) - {s["instance_id"] for s in selected}
        if unknown:
            raise SystemExit(f"Not in data/selected_issues.csv: {', '.join(sorted(unknown))}")
    instances = []
    for s in selected:
        if ids and s["instance_id"] not in ids:
            continue
        if languages and s["language"] not in languages:
            continue
        if repos and s["repo"] not in repos:
            continue
        if s["instance_id"] not in rows:
            raise SystemExit(f"{s['instance_id']} is not in {INSTANCES_FILE.relative_to(ROOT)}: export it again")
        instances.append({**rows[s["instance_id"]], "language": s["language"]})
    return instances


class Images:
    """The SWE-bench image of each instance, fetched once and shared by all the runs and evaluations of the
    instance in this process.

    Docker (Mac): pulled into the local Docker, which keeps it. Apptainer (bre): pulled into a .sif file in the
    temporary directory, deleted when the last of the `uses` declared for the instance is released. Each Apptainer
    pull is a download from Docker Hub, which limits them (100 per 6 hours per IP address without an account), and
    building the sandboxes from the .sif needs no further download.
    """

    def __init__(self, runtime, uses: Counter):
        self.runtime = runtime
        self.uses = Counter(uses)
        self.paths = {}
        self.lock = threading.Lock()
        self.instance_locks = {name: threading.Lock() for name in uses}
        self.dir = Path(tempfile.gettempdir()) / "solver-images"

    def get(self, instance) -> str:
        """The image to start containers from: a Docker image name, or the path of a .sif file."""
        name = instance["instance_id"]
        with self.instance_locks[name]:
            if name not in self.paths:
                self.paths[name] = self._pull(instance)
            return self.paths[name]

    def release(self, instance):
        name = instance["instance_id"]
        with self.lock:
            self.uses[name] -= 1
            last = self.uses[name] <= 0
        if last and self.runtime == "apptainer":
            with self.instance_locks[name]:
                if path := self.paths.pop(name, None):
                    Path(path).unlink(missing_ok=True)

    def _pull(self, instance) -> str:
        image = "docker.io/" + instance["image"]
        start = time.monotonic()
        if self.runtime == "docker":
            present = subprocess.run(["docker", "image", "inspect", image], capture_output=True).returncode == 0
            if not present:  # mini's own docker run allows only 120 s, too short for the first pull of an image
                _run_with_retries(["docker", "pull", "--quiet", "--platform", "linux/amd64", image])
                log(f"Pulled {image} in {time.monotonic() - start:.0f} s")
            return image
        self.dir.mkdir(parents=True, exist_ok=True)
        sif = self.dir / f"{instance['instance_id']}.sif"
        # A cache of its own, deleted after the pull: the layers would otherwise pile up on the node's disk.
        cache = Path(tempfile.mkdtemp(prefix="pull-cache-", dir=self.dir))
        try:
            _run_with_retries(["apptainer", "--quiet", "pull", "--force", str(sif), f"docker://{image}"],
                              env={**os.environ, "APPTAINER_CACHEDIR": str(cache)})
        finally:
            _force_rmtree(cache)
        log(f"Pulled {image} into {sif.name} in {time.monotonic() - start:.0f} s, "
            f"{sif.stat().st_size / 1e9:.2f} GB")
        return str(sif)


def _run_with_retries(cmd, env=None, attempts=3):
    for attempt in range(1, attempts + 1):
        result = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if result.returncode == 0:
            return
        if attempt == attempts:
            raise RuntimeError(f"{shlex.join(cmd)} failed: {(result.stderr or result.stdout).strip()[-2000:]}")
        time.sleep(30 * attempt)


def _force_rmtree(path):
    # Go makes its module cache read-only, which would stop the folder from being deleted
    subprocess.run(["chmod", "-R", "u+w", str(path)], capture_output=True, check=False)
    shutil.rmtree(path, ignore_errors=True)


@contextmanager
def container(runtime, image, config: dict):
    """A fresh container (Docker) or writable sandbox (Apptainer) of image, deleted at the end.

    config holds mini's environment settings (cwd, timeout, env, ...; see swebench.yaml). With Apptainer the
    commands run as your user, not as root as in Docker: --fakeroot (mini's default) fails on bre in old images (see
    generator/GENERATOR_CLUSTER.md). --workdir keeps the container's /tmp on disk and --home gives it a home folder on disk:
    without it, on bre $HOME was a small in-memory filesystem, and Go's build cache there filled it ("no space left on
    device"), which made the gold patch of gin-gonic__gin-1805 fail (job 34047). --cleanenv keeps the host's
    variables out of the commands.
    """
    config = {k: copy.deepcopy(v) for k, v in config.items() if k != "environment_class"}  # changed per container
    tmp = Path(tempfile.mkdtemp(prefix="solver-container-"))
    env = None
    try:
        if runtime == "docker":
            from minisweagent.environments.docker import DockerEnvironment
            # The SWE-bench images exist for x86_64 only; on an ARM Mac, Docker runs them emulated
            env = DockerEnvironment(**config, image=image, run_args=["--rm", "--platform", "linux/amd64"])
        else:
            config.pop("interpreter", None)  # the singularity environment always runs bash -c
            (tmp / "home").mkdir()
            env = _apptainer_class()(**config, image=image, executable="apptainer",
                                       exec_args=["--contain", "--cleanenv", "--workdir", str(tmp),
                                                  "--home", f"{tmp / 'home'}:{Path.home()}"],
                                       forward_env=PROXY_VARS)
        env.runtime = runtime
        yield env
    finally:
        if env is not None:
            env.cleanup()
        _force_rmtree(tmp)


def put_file(env, source: Path, dest: str):
    """Copy a host file into the container at dest (an absolute path outside /tmp and $HOME)."""
    if env.runtime == "docker":
        parent = str(Path(dest).parent)
        subprocess.run(["docker", "exec", env.container_id, "mkdir", "-p", parent], check=True, capture_output=True)
        subprocess.run(["docker", "cp", str(source), f"{env.container_id}:{dest}"], check=True, capture_output=True)
    else:  # the sandbox is a folder on the host
        target = Path(env.sandbox_dir) / dest.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, target)


def project_visible(env) -> bool:
    """Whether the container can see this project folder, which holds the gold patches, the tests and the repo
    clones with their later history. Docker mounts nothing; Apptainer mounts the folders that the cluster's
    configuration lists (on some clusters /scratch)."""
    return env.execute({"command": f"test -e {shlex.quote(str(ROOT))}"})["returncode"] == 0
