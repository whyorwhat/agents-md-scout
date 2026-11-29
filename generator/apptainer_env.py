"""mini-swe-agent environment for `generate_agents_md.py --runtime apptainer` (the bre cluster has no Docker).

It is mini's singularity environment with these additions:
- the host system variables (system, release, version, machine) that the prompt of mini.yaml uses. mini's docker
  environment adds them in the same way; the singularity one does not, so with mini.yaml it would fail on the first
  prompt with "'system' is undefined"
- the mount points of the --bind destinations (such as /work) and of the home directory, created in the sandbox right
  after mini builds it: with --writable Apptainer cannot create them, and every command fails with
  "destination /work doesn't exist in container" (job 30115 on bre)
- in the SWE-bench Python images, the conda environment `testbed` (the repo's Python and dependencies) put first on
  PATH. The images activate it only in root's ~/.bashrc, which Apptainer does not read, so `python` would be conda's
  base Python, without the repo's dependencies
- a line in the log with the time taken to build the sandbox and its size on disk
- one sandbox build at a time per image cache (APPTAINER_CACHEDIR): parallel runs of the same repo share the cache,
  so the layers their images have in common are downloaded once, and do not write to it at the same time
- cleanup that also deletes read-only files (such as Go's module cache), which mini's cleanup would leave behind
- Apptainer's own WARNING and INFO lines removed from the start of each command's output. mini recognizes the
  submission only when the first line of the output is COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT, and on bre Apptainer
  printed "WARNING: Skipping mount /etc/localtime ..." before every output: in the 8 gin runs of 28 November 2026 the
  agent submitted 3 to 9 times without being heard, until the cost limit or a RepeatedFormatError stopped it. The
  agent also sees the output without these lines. FATAL lines (real failures) are kept. solver/common.py does the
  same in its subclass (commit 03246ec); stripping twice changes nothing
"""
import fcntl
import os
import platform
import re
import subprocess
import tempfile
import time
from pathlib import Path

from minisweagent.environments.singularity import SingularityEnvironment
from minisweagent.utils.serialize import recursive_merge

TESTBED_ENV = "opt/miniconda3/envs/testbed"
# Apptainer's own messages, which it prints before the command's output (e.g. "WARNING: ..." or "INFO:    ...")
APPTAINER_MESSAGE = re.compile(r"^(WARNING|INFO):\s")


class ApptainerEnvironment(SingularityEnvironment):
    def get_template_vars(self, **kwargs):
        return recursive_merge(self.config.model_dump(), platform.uname()._asdict(), kwargs)

    def _check_finished(self, output: dict):
        # execute() returns this same dict, so the agent also sees the output without Apptainer's messages
        lines = output.get("output", "").splitlines(keepends=True)
        n = 0
        while n < len(lines) and APPTAINER_MESSAGE.match(lines[n]):
            n += 1
        if n:
            output["output"] = "".join(lines[n:])
        super()._check_finished(output)

    def _build_sandbox(self) -> Path:
        cache = Path(os.environ.get("APPTAINER_CACHEDIR") or tempfile.gettempdir())
        cache.mkdir(parents=True, exist_ok=True)
        start = time.monotonic()
        with open(cache / ".agentsmd-build.lock", "a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)  # released when the file is closed
            waited = time.monotonic() - start
            try:
                sandbox = super()._build_sandbox()
            except subprocess.CalledProcessError as e:
                # mini hides Apptainer's own message: print it, so that the log says why the build failed
                err = e.stderr.decode(errors="replace") if isinstance(e.stderr, bytes) else (e.stderr or "")
                print(f"apptainer build failed (exit {e.returncode}):\n{err[-3000:]}", flush=True)
                raise
        args = self.config.exec_args
        destinations = [value.split(":")[1] for flag, value in zip(args, args[1:]) if flag == "--bind"]
        for path in [*destinations, str(Path.home())]:
            (sandbox / path.lstrip("/")).mkdir(parents=True, exist_ok=True)
        if (sandbox / TESTBED_ENV).is_dir():
            # Apptainer sources the scripts in /.singularity.d/env before each command, in name order: this one runs
            # after the image's own variables (10-docker2singularity.sh)
            env_dir = sandbox / ".singularity.d/env"
            env_dir.mkdir(parents=True, exist_ok=True)
            (env_dir / "91-swebench-testbed.sh").write_text(
                f'export PATH="/{TESTBED_ENV}/bin:$PATH" CONDA_PREFIX="/{TESTBED_ENV}" CONDA_DEFAULT_ENV=testbed\n')
        du = subprocess.run(["du", "-sh", str(sandbox)], capture_output=True, text=True).stdout.split()
        print(f"Sandbox built from {self.config.image} in {time.monotonic() - start - waited:.0f} s "
              f"(after waiting {waited:.0f} s for other builds), {du[0] if du else '?'} on disk", flush=True)
        return sandbox

    def cleanup(self):
        sandbox = getattr(self, "sandbox_dir", None)
        if sandbox is None:  # the build failed: nothing to delete
            return
        if Path(sandbox).exists():
            try:
                subprocess.run(["chmod", "-R", "u+w", str(sandbox)], capture_output=True, check=False)
            except Exception:  # cleanup also runs at interpreter shutdown, when subprocess may no longer work
                pass
        super().cleanup()
