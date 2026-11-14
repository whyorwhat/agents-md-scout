#!/bin/bash
#SBATCH --job-name=agentsmd
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --partition=gpu
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=logs/generator-%j.out
#SBATCH --error=logs/generator-%j.err
# Generate one AGENTS.md on bre with the OpenAI model; see docs/GENERATOR_CLUSTER.md.
# Adapted from the course template guides/mini-swe-agent-cluster/run.slurm and eval.sh. There is no --gres:
# the model runs at OpenAI, so the job uses no GPU.
# Submit from /scratch/nca-course/$USER/agents-md-scout:  sbatch generator/generate_agents_md.slurm [INSTANCE]

module load uv/0.12.7
set -euo pipefail

# Folders and caches as in the course template
work="/scratch/nca-course/$USER"
cd "$work/agents-md-scout"
export UV_CACHE_DIR="$work/.uv-cache"
export UV_PYTHON_INSTALL_DIR="$work/.uv-python"
export APPTAINER_CACHEDIR="$work/.apptainer"

export LITELLM_SUPPRESS_DEBUG_INFO="True"
export MINISWEAGENT_LOG_LEVEL="DEBUG"
export MSWEA_SINGULARITY_EXECUTABLE=apptainer  # as in the template (the runner also sets it)
export MSWEA_CONFIGURED=true                   # skip mini's interactive first-run setup: a batch job has no terminal
# Unlike the template, MSWEA_COST_TRACKING is not set to ignore_errors, so the runner's --cost-limit stays enforced.

instance="${1:-gin-gonic__gin-1805}"
image="$work/images/golang_1.12.sif"
results="/projects/nca-course/$USER/agents-md-scout/generated_agents_md"

# Job-private temporary directory on the node, for the repo copy and the container sandbox.
TMPDIR="$(mktemp -d "${TMPDIR:-/tmp}/agentsmd-$SLURM_JOB_ID-XXXX")"
export TMPDIR
# Go makes its module cache read-only, so restore write permission before deleting.
trap 'chmod -R u+w "$TMPDIR" 2>/dev/null; rm -rf "$TMPDIR"' EXIT
trap 'exit 143' TERM  # also clean up when Slurm stops the job at the time limit
echo "Node $(hostname), instance $instance"

# Setup inside the job, as in the template; each step is skipped when already done.
[ -d .venv ] || uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -c requirements.txt mini-swe-agent python-dotenv  # versions pinned as on the Mac
[ -d repos/gin ] || git clone https://github.com/gin-gonic/gin.git repos/gin  # full history: needs base_commit
if [ ! -f "$image" ]; then
    mkdir -p "$(dirname "$image")"
    apptainer pull "$image" docker://golang:1.12
    apptainer cache clean --force  # the downloaded layers are no longer needed: save disk quota
fi

# Fail fast, before any model call. 1) The key is set (without printing it).
grep -q '^OPENAI_API_KEY=.' .env 2>/dev/null || { echo "No OPENAI_API_KEY in .env"; exit 1; }
# 2) The OpenAI API is reachable (401 = reachable; no key is sent).
code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 15 https://api.openai.com/v1/models || true)"
[[ "$code" == 401 ]] || { echo "OpenAI API not reachable from this node (HTTP code '$code')"; exit 1; }
# 3) The image runs and has Go. This uses the read-only image: the agent's writable sandbox and its mount at /work
#    are first used by the agent's first command (see its output in the log).
apptainer exec --contain --cleanenv "$image" go version

python generator/generate_agents_md.py "$instance" --runtime apptainer --image "$image"

# Outputs go to /projects/nca-course, as the course guide asks, when that folder exists (on 13 November 2026 it did
# not exist on bre); a new run replaces the previous one.
if [ -d /projects/nca-course ]; then
    mkdir -p "$results"
    rm -rf "${results:?}/$instance"
    cp -r "data/generated_agents_md/$instance" "$results/"
    echo "Results in $results/$instance"
else
    echo "No /projects/nca-course: results in $PWD/data/generated_agents_md/$instance"
fi
