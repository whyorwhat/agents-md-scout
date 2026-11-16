#!/bin/bash
#SBATCH --job-name=solver
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=03:50:00
#SBATCH --output=logs/solver-%j.out
#SBATCH --error=logs/solver-%j.err
# Run the coding agent on the selected issues without an instruction file, with Qwen served by vLLM on the job's GPU,
# and evaluate each patch; see docs/SOLVER_CLUSTER.md. Adapted from the course template
# (guides/mini-swe-agent-cluster/run.slurm and eval.sh): same model, vLLM flags and agent settings.
# Submit from /scratch/nca-course/$USER/agents-md-scout; the arguments go to solver/solve_issues.py:
#   sbatch solver/solve_cluster.slurm --instances gin-gonic__gin-1805      # pilot: one issue, one run
#   sbatch solver/solve_cluster.slurm --runs 1 2 3                         # all 134 issues, 3 runs each
# A new submission skips the runs that ended, so resubmit the same command after a time limit.
# Settings, as environment variables (for example WORKERS=6 sbatch solver/solve_cluster.slurm ...):
#   WORKERS=4             agent runs at the same time; vLLM serves their requests together
#   START_DEADLINE=9000   seconds after the start of the runner when no new run starts (the job lasts 13800 s); runs
#                         still going at the time limit are lost and retried by the next submission
#   MIN_FREE_GB=40        free space needed in the node's temporary directory
#   VLLM_VENV=.venv-vllm  environment with vllm 0.32.0, created if missing; .venv-labeling also has it
#   MAX_MODEL_LEN=32768   context length served, as in the course template
#   VLLM_ARGS=            extra flags for vllm serve, e.g. "--gpu-memory-utilization 0.75 --enforce-eager"

WORKERS="${WORKERS:-4}"
START_DEADLINE="${START_DEADLINE:-9000}"
MIN_FREE_GB="${MIN_FREE_GB:-40}"
VLLM_VENV="${VLLM_VENV:-.venv-vllm}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-32768}"
VLLM_ARGS="${VLLM_ARGS:-}"

cd "/scratch/nca-course/$USER/agents-md-scout"
source solver/cluster_setup.sh
module load cuda/13.2

# The model, from /models as the course asks; refs/main selects the snapshot, as in the template's eval.sh.
model_name="Qwen/Qwen3.8-27B"
cache="/models/hub/models--Qwen--Qwen3.8-27B"
model_path="$cache/snapshots/$(cat "$cache/refs/main")"
[[ -f "$model_path/config.json" ]] || { echo "Missing cached model: $model_path"; exit 1; }
export HF_HOME=/models HF_HUB_CACHE=/models/hub HF_HUB_OFFLINE=1

# vLLM in its own environment, so that its pinned packages and the solver's never conflict.
if [ ! -x "$VLLM_VENV/bin/vllm" ]; then
    [ -d "$VLLM_VENV" ] || uv venv --python 3.12 "$VLLM_VENV"
    uv pip install --quiet --python "$VLLM_VENV/bin/python" vllm==0.32.0
fi
nvidia-smi --query-gpu=name,memory.total,memory.used --format=csv

# A port of this job (the template's fixed 8200 could clash with another job on the node); fail if it is taken.
port=$((20000 + SLURM_JOB_ID % 40000))
url="http://127.0.0.1:$port/v1"
python -c 'import socket,sys; s=socket.socket(); s.bind(("127.0.0.1",int(sys.argv[1])))' "$port"
server_log="logs/vllm-solver-$SLURM_JOB_ID.out"
# shellcheck disable=SC2086  # VLLM_ARGS holds several flags
(source "$VLLM_VENV/bin/activate" && exec vllm serve "$model_path" --served-model-name "$model_name" \
    --host 127.0.0.1 --port "$port" --max-model-len "$MAX_MODEL_LEN" --max-num-seqs 16 \
    --reasoning-parser qwen3 --enable-auto-tool-choice --tool-call-parser qwen3_coder $VLLM_ARGS) \
    > "$server_log" 2>&1 &
SERVER_PID=$!  # stopped by cleanup() in cluster_setup.sh
echo "$(date +%T) Starting vLLM (log: $server_log)"
deadline=$((SECONDS + 600))  # VLLM_STARTUP_TIMEOUT of the template
until curl -fsS --max-time 5 "$url/models" > /dev/null 2>&1; do
    if ! kill -0 "$SERVER_PID" 2>/dev/null || (( SECONDS >= deadline )); then
        echo "vLLM did not start; end of $server_log:"; tail -n 60 "$server_log"; exit 1
    fi
    sleep 5
done
echo "$(date +%T) vLLM ready at $url"

# As in the template: the local model has no price, so cost tracking is off and runs are bounded by the step limit.
export MSWEA_COST_TRACKING=ignore_errors
python solver/solve_issues.py --model "hosted_vllm/$model_name" --api-base "$url" \
    --temperature 1.0 --reasoning-effort medium -c model.model_kwargs.drop_params=false --step-limit 75 \
    --cost-limit 0 --runtime apptainer --workers "$WORKERS" --start-deadline "$START_DEADLINE" "$@"
python solver/summarize.py

# Outputs go to /projects/nca-course as the course guide asks, when that folder exists (it did not on 13 November).
if [ -d /projects/nca-course ]; then
    mkdir -p "/projects/nca-course/$USER/agents-md-scout"
    rsync -a data/solver_runs "/projects/nca-course/$USER/agents-md-scout/"
    echo "Results also in /projects/nca-course/$USER/agents-md-scout/solver_runs"
else
    echo "No /projects/nca-course: results in $PWD/data/solver_runs"
fi
