"""mini-swe-agent environment for `generate_agents_md.py --runtime apptainer` (the bre cluster has no Docker).

It is mini's singularity environment with two additions:
- the host system variables (system, release, version, machine) that the prompt of mini.yaml uses. mini's docker
  environment adds them in the same way; the singularity one does not, so with mini.yaml it would fail on the first
  prompt with "'system' is undefined"
- the mount points of the --bind destinations (such as /work) and of the home directory, created in the sandbox right
  after mini builds it: with --writable Apptainer cannot create them, and every command fails with
  "destination /work doesn't exist in container" (job 30115 on bre)
"""
import platform
from pathlib import Path

from minisweagent.environments.singularity import SingularityEnvironment
from minisweagent.utils.serialize import recursive_merge


class ApptainerEnvironment(SingularityEnvironment):
    def get_template_vars(self, **kwargs):
        return recursive_merge(self.config.model_dump(), platform.uname()._asdict(), kwargs)

    def _build_sandbox(self) -> Path:
        sandbox = super()._build_sandbox()
        args = self.config.exec_args
        destinations = [value.split(":")[1] for flag, value in zip(args, args[1:]) if flag == "--bind"]
        for path in [*destinations, str(Path.home())]:
            (sandbox / path.lstrip("/")).mkdir(parents=True, exist_ok=True)
        return sandbox
