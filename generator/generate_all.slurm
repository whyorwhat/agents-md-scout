#!/bin/bash
#SBATCH --job-name=agentsmd-all
#SBATCH --partition=batch
#SBATCH --array=0-13%4
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=04:00:00
#SBATCH --output=logs/generate-all-%A_%a.out
#SBATCH --error=logs/generate-all-%A_%a.err
# Generate the AGENTS.md of all the instances on bre; see docs/GENERATOR_CLUSTER.md, section 12.
# One array task per repo (14, at most 4 at the same time), the repos with the most instances first; inside a task,
# PARALLEL instances of the repo at the same time, each with 2 CPUs and 8 GB.
# Submit from /scratch/nca-course/$USER/agents-md-scout, after one run of generate_agents_md.slurm (the setup):
#   sbatch generator/generate_all.slurm
# Settings, as environment variables (for example: REPORT=unlabeled sbatch generator/generate_all.slurm):
#   REPORT=labeled       report given to the agent: labeled or unlabeled; instances without one are skipped
#   COST_LIMIT=0.025     OpenAI dollars per instance; the agent stops at its first model call past it
#   PARALLEL=4           instances at the same time in a task; with more, also raise --cpus-per-task and --mem
#   WALL_TIME_LIMIT=1800 seconds after which an agent starts no new step, so that a task fits in its 4 hours
#   MIN_FREE_GB=25       free space needed in the node's temporary directory (0: no check)
# A new submission skips the instances that are done (AGENTS.md written, or stopped by COST_LIMIT or WALL_TIME_LIMIT).
# Resubmit to retry the others: for example after Docker Hub refused some image downloads, or those still running
# when the task reached its 4 hours (they have no RUN.json).

module load uv/0.12.7
set -euo pipefail

# Folders, caches and variables as in generate_agents_md.slurm
work="/scratch/nca-course/$USER"
cd "$work/agents-md-scout"
export UV_CACHE_DIR="$work/.uv-cache"
export UV_PYTHON_INSTALL_DIR="$work/.uv-python"
export LITELLM_SUPPRESS_DEBUG_INFO="True"
export MINISWEAGENT_LOG_LEVEL="DEBUG"
export MSWEA_SINGULARITY_EXECUTABLE=apptainer
export MSWEA_CONFIGURED=true

export REPORT="${REPORT:-labeled}" COST_LIMIT="${COST_LIMIT:-0.025}" WALL_TIME_LIMIT="${WALL_TIME_LIMIT:-1800}"
PARALLEL="${PARALLEL:-4}"
MIN_FREE_GB="${MIN_FREE_GB:-25}"
case "$REPORT" in labeled|unlabeled) ;; *) echo "REPORT must be labeled or unlabeled, not '$REPORT'"; exit 1 ;; esac
results="/projects/nca-course/$USER/agents-md-scout/generated_agents_md"

# The repo of this task: the repos sorted by number of instances, most first, so that the longest tasks start first.
mapfile -t repos < <(awk -F, 'NR > 1 {print $2}' data/selected_issues.csv | sort | uniq -c | sort -k1,1nr -k2,2 \
                     | awk '{print $2}')
task="${SLURM_ARRAY_TASK_ID:?this is an array job: submit it with sbatch}"
repo="${repos[$task]:-}"
[ -n "$repo" ] || { echo "No repo for array index $task (there are ${#repos[@]})"; exit 1; }
mapfile -t instances < <(awk -F, -v r="$repo" 'NR > 1 && $2 == r {print $3}' data/selected_issues.csv)

# Everything of this task on the node goes in one temporary directory, deleted at the end (also when the time limit
# stops the task): the clone, the image cache and the sandboxes. The instances of the repo share the image cache, so
# the layers their images have in common are downloaded once; each sandbox is deleted as soon as its instance ends.
TMPDIR="$(mktemp -d "${TMPDIR:-/tmp}/agentsmd-${SLURM_ARRAY_JOB_ID}_$task-XXXX")"
export TMPDIR APPTAINER_TMPDIR="$TMPDIR" APPTAINER_CACHEDIR="$TMPDIR/apptainer-cache"
trap 'chmod -R u+w "$TMPDIR" 2>/dev/null; rm -rf "$TMPDIR"' EXIT
trap 'exit 143' TERM
echo "$(date +%T) Node $(hostname), task $task: $repo, ${#instances[@]} instances, $REPORT reports," \
     "\$$COST_LIMIT per instance, $PARALLEL at a time"
df -hT "$TMPDIR" | tail -1
free_gb="$(df -Pk "$TMPDIR" | awk 'NR == 2 {print int($4 / 1048576)}')"
if (( free_gb < MIN_FREE_GB )); then
    echo "Only $free_gb GB free in the node's temporary directory, $MIN_FREE_GB needed (MIN_FREE_GB)"; exit 1
fi

# The setup is done by generate_agents_md.slurm: tasks starting together must not install into .venv at the same time.
[ -x .venv/bin/mini ] || { echo "No .venv with mini: run generator/generate_agents_md.slurm once first"; exit 1; }
source .venv/bin/activate

# The instances to run: those with a report, and not done in an earlier submission.
report_of() {
    if [ "$REPORT" = unlabeled ]; then echo "data/graphs/$1/GRAPH_REPORT.md"; else echo "data/labeled_graphs_cluster/$1/graphify-out/GRAPH_REPORT.md"; fi
}
with_report=()
for instance in "${instances[@]}"; do
    if [ -f "$(report_of "$instance")" ]; then with_report+=("$instance"); else echo "Skipped $instance: no $(report_of "$instance")"; fi
done
todo=()
while IFS= read -r line; do
    case "$line" in "Run "*) todo+=("${line#Run }") ;; *) echo "$line" ;; esac
done < <(python - "${with_report[@]}" <<'EOF'
import sys
sys.path.insert(0, "generator")
import os
from generate_agents_md import ROOT, already_done
sub = "graphs/{}" if os.environ["REPORT"] == "unlabeled" else "labeled_graphs_cluster/{}/graphify-out"
for name in sys.argv[1:]:
    reason = already_done(ROOT / "data/generated_agents_md" / name, f"data/{sub.format(name)}/GRAPH_REPORT.md")
    print(f"Run {name}" if reason is None else f"Skipped {name}: {reason}")
EOF
)
if [ "${#todo[@]}" -eq 0 ]; then echo "Nothing to run for $repo"; exit 0; fi

# Fail fast, before any model call: the key is set (without printing it) and the OpenAI API is reachable.
grep -q '^OPENAI_API_KEY=.' .env 2>/dev/null || { echo "No OPENAI_API_KEY in .env"; exit 1; }
code="$(curl -sS -o /dev/null -w '%{http_code}' --max-time 15 https://api.openai.com/v1/models || true)"
[[ "$code" == 401 ]] || { echo "OpenAI API not reachable from this node (HTTP code '$code')"; exit 1; }
# Optional Docker Hub account (section 12 of the doc): 200 image downloads per 6 hours instead of 100 per IP address.
if [ -f dockerhub.env ]; then
    set -a; source ./dockerhub.env; set +a
    echo "Docker Hub account: ${APPTAINER_DOCKER_USERNAME:-not set in dockerhub.env}"
fi

# The clone: the one in repos/ if an earlier job left it there, otherwise a new one in the temporary directory.
clone="repos/${repo#*/}"
if [ ! -d "$clone" ]; then
    clone="$TMPDIR/clone"
    git clone --quiet "https://github.com/$repo.git" "$clone"  # full history: needs each base_commit
fi
echo "$(date +%T) Setup done, ${#todo[@]} instances to run"

# Run the instances, PARALLEL at a time; each writes its own log.
export clone logdir="logs/generate-all-$SLURM_ARRAY_JOB_ID"
mkdir -p "$logdir"
run_one() {
    local instance="$1" status
    echo "$(date +%T) Start $instance"
    if python generator/generate_agents_md.py "$instance" --runtime apptainer --image swebench \
           --report "$(report_of "$instance")" --clone "$clone" --cost-limit "$COST_LIMIT" \
           --wall-time-limit "$WALL_TIME_LIMIT" --skip-done > "$logdir/$instance.log" 2>&1; then
        status="ended"
    else
        status="failed (exit $?)"
    fi
    echo "$(date +%T) End $instance, $status: $(tail -n 1 "$logdir/$instance.log")"
}
export -f run_one report_of
printf '%s\n' "${todo[@]}" | xargs -P "$PARALLEL" -I{} bash -c 'run_one "$1"' _ {} || true
echo "$(date +%T) All instances of $repo ended"
python generator/summarize_runs.py "${instances[@]}"

# Outputs go to /projects/nca-course, as the course guide asks, when that folder exists (on 13 November 2026 it did
# not exist on bre).
if [ -d /projects/nca-course ]; then
    mkdir -p "$results"
    for instance in "${instances[@]}"; do
        [ -d "data/generated_agents_md/$instance" ] || continue
        rm -rf "${results:?}/$instance"
        cp -r "data/generated_agents_md/$instance" "$results/"
    done
    echo "Results also in $results"
else
    echo "No /projects/nca-course: results in $PWD/data/generated_agents_md"
fi
