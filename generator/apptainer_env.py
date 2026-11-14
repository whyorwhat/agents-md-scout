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
"""
import platform
import subprocess
import time
from pathlib import Path

from minisweagent.environments.singularity import SingularityEnvironment
from minisweagent.utils.serialize import recursive_merge

TESTBED_ENV = "opt/miniconda3/envs/testbed"


class ApptainerEnvironment(SingularityEnvironment):
    def get_template_vars(self, **kwargs):
        return recursive_merge(self.config.model_dump(), platform.uname()._asdict(), kwargs)

    def _build_sandbox(self) -> Path:
        start = time.monotonic()
        sandbox = super()._build_sandbox()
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
        print(f"Sandbox built from {self.config.image} in {time.monotonic() - start:.0f} s, "
              f"{du[0] if du else '?'} on disk", flush=True)
        return sandbox
