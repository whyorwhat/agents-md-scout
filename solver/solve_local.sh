#!/bin/bash
# Run the solver on the Mac with a small Qwen served by Ollama, and evaluate each patch in Docker; see solver/README.md.
# The agent settings are those of solve_cluster.slurm (temperature 1.0, 75 steps, the same provider and prompt); only
# the model is smaller, since Qwen3.6-27B does not fit in 24 GB next to Docker. The Mac runs test the setup: the
# experiment's runs are those of bre, and they go to another folder (data/solver_runs/MODEL/...).
# The arguments go to solver/solve_issues.py, for example:
#   solver/solve_local.sh --instances gin-gonic__gin-1805
#   solver/solve_local.sh --language Go --runs 1 2 3
# Settings, as environment variables:
#   MODEL=qwen3.5:4b                   an Ollama model with tool calls (ollama pull MODEL)
#   CONTEXT=65536                      tokens of context, as MAX_MODEL_LEN in solve_cluster.slurm
#   OLLAMA_URL=http://localhost:11434  the Ollama server
#   WORKERS=1                          runs at the same time (Ollama answers one request at a time by default)
set -euo pipefail
cd "$(dirname "$0")/.."

MODEL="${MODEL:-qwen3.5:4b}"
CONTEXT="${CONTEXT:-65536}"
OLLAMA_URL="${OLLAMA_URL:-http://localhost:11434}"
WORKERS="${WORKERS:-1}"

has_model() { curl -fsS --max-time 5 "$OLLAMA_URL/api/show" -d "{\"model\": \"$1\"}" > /dev/null 2>&1; }
curl -fsS --max-time 5 "$OLLAMA_URL/api/tags" > /dev/null \
    || { echo "Ollama is not running at $OLLAMA_URL: open the Ollama app, or run 'ollama serve'"; exit 1; }
has_model "$MODEL" || { echo "$MODEL is not in Ollama: ollama pull $MODEL"; exit 1; }
docker info > /dev/null 2>&1 || { echo "Docker is not running: start Docker Desktop"; exit 1; }
[ -n "${VIRTUAL_ENV:-}" ] || source .venv/bin/activate

# Ollama serves 4096 tokens of context by default and cuts longer prompts without an error, while vLLM on bre serves
# MAX_MODEL_LEN and refuses longer ones (ContextWindowExceededError). Use a variant of the model with the same
# context as bre: Ollama creates it once, from the same weights (no extra disk).
served="$MODEL-ctx$CONTEXT"
if ! has_model "$served"; then
    modelfile="$(mktemp)"
    printf 'FROM %s\nPARAMETER num_ctx %s\n' "$MODEL" "$CONTEXT" > "$modelfile"
    ollama create "$served" -f "$modelfile" > /dev/null
    rm -f "$modelfile"
    echo "Created the Ollama model $served ($MODEL with $CONTEXT tokens of context)"
fi

export LITELLM_SUPPRESS_DEBUG_INFO=True
# hosted_vllm/ is the litellm provider of the bre job; Ollama serves the same OpenAI-compatible API.
exec python solver/solve_issues.py --model "hosted_vllm/$served" --api-base "$OLLAMA_URL/v1" \
    --temperature 1.0 -c model.model_kwargs.drop_params=false --step-limit 75 \
    --runtime docker --workers "$WORKERS" "$@"
