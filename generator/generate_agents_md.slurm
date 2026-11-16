#!/bin/bash
#SBATCH --job-name=agentsmd
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --partition=gpu
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=logs/generator-%j.out
#SBATCH --error=logs/generator-%j.err
# Generate one AGENTS.md on bre with the OpenAI model; see docs/GENERATOR_CLUSTER.md.
# Adapted from the course template guides/mini-swe-agent-cluster/run.slurm and eval.sh. There is no --gres:
# the model runs at OpenAI, so the job uses no GPU.
# Submit from /scratch/nca-course/$USER/agents-md-scout:
#   sbatch -p batch generator/generate_agents_md.slurm [INSTANCE] [labeled|unlabeled]
# INSTANCE defaults to gin-gonic__gin-1805. With "unlabeled" the agent gets the graph report from before the labeling
# (data/graphs/INSTANCE), to test an instance that is not labeled yet. The agent's commands run in the instance's
# SWE-bench image; to use another image: IMAGE=/path/to/image.sif sbatch -p batch ...
# The OpenAI cost is capped at COST_LIMIT dollars (default 0.025, as in generate_all.slurm).
# For all the instances, use generate_all.slurm; this script also does the setup that it needs.

module load uv/0.12.7
set -euo pipefail

# Folders and caches as in the course template
work="/scratch/nca-course/$USER"
cd "$work/agents-md-scout"
export UV_CACHE_DIR="$work/.uv-cache"
export UV_PYTHON_INSTALL_DIR="$work/.uv-python"

export LITELLM_SUPPRESS_DEBUG_INFO="True"
export MINISWEAGENT_LOG_LEVEL="DEBUG"
export MSWEA_SINGULARITY_EXECUTABLE=apptainer  # as in the template (the runner also sets it)
export MSWEA_CONFIGURED=true                   # skip mini's interactive first-run setup: a batch job has no terminal
# Unlike the template, MSWEA_COST_TRACKING is not set to ignore_errors, so the runner's --cost-limit stays enforced.

instance="${1:-gin-gonic__gin-1805}"
report_kind="${2:-labeled}"
image="${IMAGE:-swebench}"
cost_limit="${COST_LIMIT:-0.025}"
case "$report_kind" in
    labeled) report="data/labeled_graphs_cluster/$instance/graphify-out/GRAPH_REPORT.md" ;;
    unlabeled) report="data/graphs/$instance/GRAPH_REPORT.md" ;;
    *) echo "The second argument must be labeled or unlabeled, not '$report_kind'"; exit 1 ;;
esac
results="/projects/nca-course/$USER/agents-md-scout/generated_agents_md"

# Job-private temporary directory on the node, for the repo copy, the image download and the container sandbox.
TMPDIR="$(mktemp -d "${TMPDIR:-/tmp}/agentsmd-$SLURM_JOB_ID-XXXX")"
export TMPDIR
# Go makes its module cache read-only, so restore write permission before deleting.
trap 'chmod -R u+w "$TMPDIR" 2>/dev/null; rm -rf "$TMPDIR"' EXIT
trap 'exit 143' TERM  # also clean up when Slurm stops the job at the time limit
# Unlike the template, the image download cache is in the temporary directory, deleted at the end: each instance has
# its own SWE-bench image (0.2 to 1.2 GB compressed), and keeping them would fill the disk quota.
export APPTAINER_CACHEDIR="$TMPDIR/apptainer-cache"
echo "$(date +%T) Node $(hostname), instance $instance, $report_kind report, image $image"
df -h "$TMPDIR" | tail -1  # free space on the node for the image download and the sandbox

# Fail fast, before the setup: the instance and its report exist.
repo="$(awk -F, -v id="$instance" '$3 == id {print $2}' data/selected_issues.csv)"
[ -n "$repo" ] || { echo "$instance is not in data/selected_issues.csv"; exit 1; }
[ -f "$report" ] || { echo "No $report: copy it to bre (docs/GENERATOR_CLUSTER.md, section 4)"; exit 1; }

# Setup inside the job, as in the template; each step is skipped when already done.
[ -d .venv ] || uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -c requirements.txt mini-swe-agent python-dotenv  # versions pinned as on the Mac
clone="repos/${repo#*/}"
[ -d "$clone" ] || git clone "https://github.com/$repo.git" "$clone"  # full history: needs base_commit
echo "$(date +%T) Setup done"

# Fail fast, before any model call. 1) The key is set (without printing it).
grep -q '^OPENAI_API_KEY=.' .env 2>/dev/null || { echo "No OPENAI_API_KEY in .env"; exit 1; }
# 2) The OpenAI API is reachable (401 = reachable; no key is sent).
code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 15 https://api.openai.com/v1/models || true)"
[[ "$code" == 401 ]] || { echo "OpenAI API not reachable from this node (HTTP code '$code')"; exit 1; }

# mini first builds the sandbox from the image (logged as "Sandbox built from ... in ... s"), then runs the agent.
python generator/generate_agents_md.py "$instance" --runtime apptainer --image "$image" --report "$report" \
    --cost-limit "$cost_limit"
echo "$(date +%T) Run done"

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
