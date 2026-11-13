#!/bin/bash
#SBATCH --job-name=graphify-gin
#SBATCH --partition=gpu
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gres=gpu:rtxpro6000:1
#SBATCH --cpus-per-task=2
#SBATCH --mem=64G
#SBATCH --time=00:10:00
#SBATCH --output=logs/graphify-labeling-%j.out

set -euo pipefail
cd "/scratch/$USER/agents-md-scout"
source .venv-cluster/bin/activate
export HF_HUB_OFFLINE=1
export OMP_NUM_THREADS=2
command -v graphify >/dev/null || { echo "Install graphifyy==0.9.102 in .venv-cluster first"; exit 1; }

snapshots=(/models/hub/models--Qwen--Qwen3.8-27B/snapshots/*)
model="${snapshots[0]}"
[[ -f "$model/config.json" ]] || { echo "Cached model config not found"; exit 1; }
port=$((20000 + SLURM_JOB_ID % 40000))
url="http://127.0.0.1:$port"
log="logs/vllm-$SLURM_JOB_ID.out"
# Fail if this port is occupied, rather than connecting to another server.
python -c 'import socket,sys; s=socket.socket(); s.bind(("127.0.0.1",int(sys.argv[1])))' "$port"

vllm serve "$model" --host 127.0.0.1 --port "$port" \
  --served-model-name cluster-qwen --gpu-memory-utilization 0.75 \
  --max-model-len 4096 --max-num-seqs 1 --enforce-eager \
  --default-chat-template-kwargs '{"enable_thinking":false}' > "$log" 2>&1 &
server_pid=$!
trap 'kill "$server_pid" 2>/dev/null || true' EXIT

# Wait at most five minutes, leaving time for the 50 community calls.
ready=false
deadline=$((SECONDS + 300))
while (( SECONDS < deadline )); do
  kill -0 "$server_pid" 2>/dev/null || break
  if curl -fsS --connect-timeout 1 --max-time 2 "$url/health" > /dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 3
done
if [[ "$ready" != true ]]; then
  echo "vLLM did not become ready; last server log lines:"
  tail -n 40 "$log"
  exit 1
fi

# Native Graphify input layout; each job writes a separate copy.
work="data/graphify_labeled/gin-gonic__gin-1805-$SLURM_JOB_ID"
mkdir -p "$work/graphify-out"
gzip -dc data/graphs/gin-gonic__gin-1805/graph.json.gz > "$work/graphify-out/graph.json"
OPENAI_BASE_URL="$url/v1" OPENAI_API_KEY=local-vllm \
  graphify label "$work" --backend=openai --model=cluster-qwen \
  --batch-size=5 --max-concurrency=1 --no-viz --min-community-size=0
echo "Graphify outputs: $work/graphify-out/"
