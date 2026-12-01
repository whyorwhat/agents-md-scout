#!/bin/bash
#SBATCH --job-name=solver
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=24
#SBATCH --mem=128G
#SBATCH --time=03:50:00
#SBATCH --output=logs/solver-%j.out
#SBATCH --error=logs/solver-%j.err
# Run the coding agent on the selected issues, without an instruction file or with the generated AGENTS.md
# (--agents-md), with Qwen3.6-27B (docs/IDEA.md) served by vLLM on the job's GPU, and evaluate each patch; see
# solver/SOLVER_CLUSTER.md. Adapted from the course template (guides/mini-swe-agent-cluster/run.slurm and eval.sh):
# same vLLM flags and agent settings, our model.
# Submit from /scratch/nca-course/$USER/agents-md-scout; the arguments go to solver/solve_issues.py:
#   sbatch solver/solve_cluster.slurm --instances gin-gonic__gin-1805      # pilot: one issue, one run
#   sbatch solver/solve_cluster.slurm --runs 1                             # all 134 issues, one run each
#   sbatch solver/solve_cluster.slurm --agents-md --runs 1                 # the same with data/generated_agents_md
# A new submission skips the runs that ended, so resubmit the same command after a time limit.
# The defaults are the settings chosen with the pilot (solver/SOLVER_CLUSTER.md, section 5): keep them the same for
# the whole experiment, in both conditions. As environment variables (for example WORKERS=8 sbatch ...):
#   MODEL=Qwen/Qwen3.6-27B  the model, from /models/hub (Hugging Face name)
#   WORKERS=12            agent runs at the same time (2 CPUs and about 8 GB each); vLLM serves them together
#   START_DEADLINE=11000  seconds after the start of the runner when no new run starts (the job lasts 13800 s); runs
#                         still going at the time limit are lost and retried by the next submission
#   MIN_FREE_GB=40        free space needed in the node's temporary directory
#   VLLM_VENV=.venv-vllm  environment with vllm 0.32.0, created if missing; .venv-labeling also has it
#   MAX_MODEL_LEN=65536   context length served: the template's 32768 stopped the pilot at step 59, before it
#                         submitted; with 65536 it submitted at step 49, after at most 51,889 tokens
#   VLLM_ARGS=            extra flags for vllm serve, e.g. "--gpu-memory-utilization 0.75 --enforce-eager"

MODEL="${MODEL:-Qwen/Qwen3.6-27B}"
WORKERS="${WORKERS:-12}"
START_DEADLINE="${START_DEADLINE:-11000}"
MIN_FREE_GB="${MIN_FREE_GB:-40}"
VLLM_VENV="${VLLM_VENV:-.venv-vllm}"
MAX_MODEL_LEN="${MAX_MODEL_LEN:-65536}"
VLLM_ARGS="${VLLM_ARGS:-}"

cd "/scratch/nca-course/$USER/agents-md-scout"
source solver/cluster_setup.sh
module load cuda/13.2

# The model, from /models as the course asks; refs/main selects the snapshot, as in the template's eval.sh.
cache="/models/hub/models--${MODEL//\//--}"
if [[ ! -f "$cache/refs/main" ]]; then
    echo "$MODEL is not in /models/hub. Ask the course staff to add it (the course guide asks to tell them the models"
    echo "needed). Qwen models there now: $(ls /models/hub | grep -i qwen | tr '\n' ' ')"
    exit 1
fi
model_path="$cache/snapshots/$(cat "$cache/refs/main")"
[[ -f "$model_path/config.json" ]] || { echo "Incomplete cached model: no $model_path/config.json"; exit 1; }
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
(source "$VLLM_VENV/bin/activate" && exec vllm serve "$model_path" --served-model-name "$MODEL" \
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

# The agent settings of the template; the runner turns cost tracking off (a local model has no price), so runs are
# bounded by the step limit. solve_local.sh uses the same settings on the Mac.
python solver/solve_issues.py --model "hosted_vllm/$MODEL" --api-base "$url" \
    --temperature 1.0 --reasoning-effort medium -c model.model_kwargs.drop_params=false --step-limit 75 \
    --runtime apptainer --workers "$WORKERS" --start-deadline "$START_DEADLINE" "$@"
python solver/summarize.py

# Outputs go to /projects/nca-course as the course guide asks, when that folder exists (it did not on 13 November).
if [ -d /projects/nca-course ]; then
    mkdir -p "/projects/nca-course/$USER/agents-md-scout"
    rsync -a data/solver_runs "/projects/nca-course/$USER/agents-md-scout/"
    echo "Results also in /projects/nca-course/$USER/agents-md-scout/solver_runs"
else
    echo "No /projects/nca-course: results in $PWD/data/solver_runs"
fi
