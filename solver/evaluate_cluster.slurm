#!/bin/bash
#SBATCH --job-name=solver-eval
#SBATCH --partition=batch
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:50:00
#SBATCH --output=logs/solver-eval-%j.out
#SBATCH --error=logs/solver-eval-%j.err
# Evaluate patches in Apptainer on a CPU node, without the model; see solver/SOLVER_CLUSTER.md. The solver job already
# evaluates each patch after its run: this job is for the gold patches (to check the evaluation on bre) and for
# patches not evaluated yet. Submit from /scratch/nca-course/$USER/agents-md-scout; the arguments go to
# solver/evaluate.py:
#   sbatch solver/evaluate_cluster.slurm --gold                     # the gold patches of all 134 issues
#   sbatch solver/evaluate_cluster.slurm --gold --language Go       # those of one language
#   sbatch solver/evaluate_cluster.slurm                            # the runs in data/solver_runs not evaluated yet
# A new submission skips the patches that have an EVAL.json.
# Settings: WORKERS=4 (evaluations at the same time, 2 CPUs and 8 GB each), MIN_FREE_GB=30.

WORKERS="${WORKERS:-4}"
MIN_FREE_GB="${MIN_FREE_GB:-30}"

cd "/scratch/nca-course/$USER/agents-md-scout"
source solver/cluster_setup.sh

python solver/evaluate.py --runtime apptainer --workers "$WORKERS" "$@"
python solver/summarize.py
if [ -d /projects/nca-course ]; then
    mkdir -p "/projects/nca-course/$USER/agents-md-scout"
    rsync -a data/solver_runs "/projects/nca-course/$USER/agents-md-scout/"
fi
