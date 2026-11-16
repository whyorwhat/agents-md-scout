# Sourced by solve_cluster.slurm and evaluate_cluster.slurm (see solver/SOLVER_CLUSTER.md): the caches and variables of
# the course template, a private temporary directory on the node, the checks before any work, and the solver's
# Python environment (.venv-solver: mini-swe-agent and swebench, pinned by requirements.txt).

module load uv/0.12.7
set -euo pipefail

work="/scratch/nca-course/$USER"
export UV_CACHE_DIR="$work/.uv-cache" UV_PYTHON_INSTALL_DIR="$work/.uv-python" UV_LINK_MODE=copy
export LITELLM_SUPPRESS_DEBUG_INFO=True PYTHONUNBUFFERED=1
export MSWEA_CONFIGURED=true               # skip mini's interactive first-run setup: a batch job has no terminal
export MSWEA_SINGULARITY_EXECUTABLE=apptainer

# Everything the job puts on the node goes here: the images (.sif), the sandboxes, the containers' /tmp and $HOME.
# Deleted at the end, also when Slurm stops the job at the time limit; the outputs are written to data/solver_runs.
TMPDIR="$(mktemp -d "${TMPDIR:-/tmp}/solver-$SLURM_JOB_ID-XXXX")"
export TMPDIR APPTAINER_TMPDIR="$TMPDIR" APPTAINER_CACHEDIR="$TMPDIR/apptainer-cache"
SERVER_PID=""  # set by solve_cluster.slurm when it starts vLLM
cleanup() {
    if [[ -n "$SERVER_PID" ]]; then kill "$SERVER_PID" 2>/dev/null || true; wait "$SERVER_PID" 2>/dev/null || true; fi
    chmod -R u+w "$TMPDIR" 2>/dev/null || true  # Go makes its module cache read-only
    rm -rf "$TMPDIR"
}
trap cleanup EXIT
trap 'exit 143' TERM

echo "$(date +%T) Node $(hostname), job $SLURM_JOB_ID, arguments: $*"
df -hT "$TMPDIR" | tail -1  # free space and type of the node's temporary directory (tmpfs would use the job's RAM)
free_gb="$(df -Pk "$TMPDIR" | awk 'NR == 2 {print int($4 / 1048576)}')"
if (( free_gb < MIN_FREE_GB )); then
    echo "Only $free_gb GB free in the node's temporary directory, $MIN_FREE_GB needed (MIN_FREE_GB)"; exit 1
fi

# Fail fast: the files copied from the Mac are here (solver/SOLVER_CLUSTER.md, section 3).
for f in data/selected_issues.csv data/swebench_instances.jsonl generator/apptainer_env.py requirements.txt; do
    [ -f "$f" ] || { echo "No $f: copy it from the Mac"; exit 1; }
done
command -v apptainer > /dev/null || { echo "No apptainer on this node"; exit 1; }
# Optional Docker Hub account (generator/GENERATOR_CLUSTER.md, section 12): 200 image downloads per 6 hours, not 100.
if [ -f dockerhub.env ]; then
    set -a; source ./dockerhub.env; set +a
    echo "Docker Hub account: ${APPTAINER_DOCKER_USERNAME:-not set in dockerhub.env}"
fi

# Setup inside the job, as in the template; skipped when already done. A separate environment from the generator's
# .venv, so that a generator job and this one never install into the same folder.
[ -d .venv-solver ] || uv venv --python 3.12 .venv-solver
source .venv-solver/bin/activate
uv pip install --quiet -c requirements.txt mini-swe-agent python-dotenv swebench
echo "$(date +%T) Setup done"
