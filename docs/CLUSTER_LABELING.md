# Community labeling on USI bre

## Working workflow and observed status

**Labeling is working on the cluster (15 November 2026).** Use
[run_graphify_labeling_all.slurm](../run_graphify_labeling_all.slurm) for all 134
selected issue/base-commit graphs. It starts a local Qwen3.8-27B vLLM server, then
mini-SWE-agent launches the deterministic
[labeling runner](../scripts/label_all_graphify.py) using native `graphify label`.

Observed in the user's cluster screenshots:

- Job **32681** completed graphs 1–12 and started graph 13,
  `django__django-14725`. Slurm reported **TIMEOUT**, elapsed `03:50:27`, against
  the requested `03:50:00` limit. The batch step was cancelled as the allocation ended.
- Resubmission returned job **32890**, observed **RUNNING** on `node18`.
  Its labeling log showed `Skip completed` through graph 12 and resumed labeling
  graph 13. Completed-graph resume is therefore confirmed on the cluster.
- The user opened a completed graph's `.graphify_labels.json` and inspected its
  generated community names. This confirms real labeling output, not just submission.

These are observations from 15 November, not a live status report. Full completion
of all 134 graphs has not yet been observed. Use the commands below to check current
state. The assistant did not itself connect to bre or submit these jobs.

## Connect and submit

From the **Mac**, on the USI network or VPN:

```bash
ssh -o User=beltrl@usi.ch bre.usi.ch
```

All remaining operational commands run in the **cluster terminal**. The remote
Unix account is `beltrl`; `$USER` must expand there, not on the Mac. A prompt showing
`luca@MacBook...` is local. A new cluster login starts in `~`, so change directory:

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
mkdir -p logs
sbatch run_graphify_labeling_all.slurm
```

Record the returned job ID. Submit only one labeling job at a time, and coordinate
with the teammate: the course permits only one group member to use the cluster at
a time. Once submitted, the batch job runs independently of SSH; a broken pipe or
closing the terminal does not by itself cancel it.

## Check whether the job is still running

Replace `32890` with the current submission's ID:

```bash
squeue -u "$USER"
squeue -j 32890
sacct -j 32890 --format=JobID,State,Elapsed,Timelimit,ExitCode
```

| State | Action |
|---|---|
| `RUNNING` (`R`) | Leave it running; inspect the logs. |
| `PENDING` (`PD`) | Wait for allocation; no labeling is running yet. |
| `TIMEOUT` | The allocation ended at its time limit; resubmit to resume. |
| `FAILED`, `CANCELLED`, `OUT_OF_MEMORY` | Inspect the job and server logs before resubmitting. |
| `COMPLETED` | Check that all 134 graphs completed and verify the outputs. |

A job can leave `squeue`; `Invalid job id specified` does not mean it succeeded.
Use `sacct` to inspect its final state. Read the main job row as well as step rows:
for job 32681, `32681.extern COMPLETED` did not override the main job's `TIMEOUT`.

## Follow progress and inspect logs

Overall labeling progress, including completed graphs and resumed skips:

```bash
tail -f logs/label-run-32890.out
```

At startup this file may not exist yet. Inspect setup/model startup instead:

```bash
tail -f logs/graphify-all-32890.out
```

The other useful logs are:

```bash
tail -n 60 logs/vllm-all-32890.out
tail -f data/graphify_labeled/all/django__django-14725/label.log
```

The last command targets graph 13 from the observed run; substitute the instance
shown by the latest `[N/134] Label INSTANCE` line. mini's trajectory is saved at
`logs/mini-labeling-32890.json`.

Press **Ctrl+C** to exit `tail -f`; this stops the log viewer, not the Slurm job.
`tail -f` also displays old lines, so its output alone does not prove a job is still
running. Check `squeue`/`sacct` for that.

Count saved completed graphs and show the latest runner messages:

```bash
echo "Completed: $(find data/graphify_labeled/all -name COMPLETE.json | wc -l) / 134 graphs"
tail -n 5 logs/label-run-32890.out
```

Each `Complete INSTANCE: N labeled communities` line means one issue's base-commit
graph finished and passed the runner's checks. `Skip completed` means a previous
run's output was checked and reused. The completion-marker count includes all runs
in this output directory, not just the current job.

Graphs and model calls run sequentially: five communities per request, one request
at a time. A graph with about 1,800 communities needs roughly 360 requests, so one
graph can take substantial time. The 134 inputs contain 88,255 original communities;
Graphify re-clusters them, so output counts can differ.

## Inspect completed labels

On the **cluster**, from the project directory:

```bash
python3 -m json.tool data/graphify_labeled/all/django__django-13401/graphify-out/.graphify_labels.json | less
```

Use arrow keys to scroll and **q** to exit. For a short preview:

```bash
python3 -m json.tool data/graphify_labeled/all/django__django-13401/graphify-out/.graphify_labels.json | head -60
```

Each JSON entry maps a **community ID to a generated descriptive label**. These
communities belong to the repository snapshot at the issue's `base_commit` before
the fix; they are not labels for the commit's changes. IDs are local to the graph.

For each instance, `data/graphify_labeled/all/INSTANCE/` contains:

| File | Purpose |
|---|---|
| `graphify-out/.graphify_labels.json` | Community IDs and their labels; full label coverage inventory. |
| `graphify-out/graph.json` | Native labeled graph. |
| `graphify-out/GRAPH_REPORT.md` | Native report. |
| `label.log` | Detailed Graphify labeling output. |
| `COMPLETE.json` | Validated completion marker, community count, configuration and file hashes. |

The currently processing graph has no reliable per-batch checkpoint; inspect its
`label.log` for activity and use a completed graph to read saved labels.

List every completed graph and its community count:

```bash
python3 - <<'PY'
import json
from pathlib import Path

total = 0
markers = sorted(Path("data/graphify_labeled/all").glob("*/COMPLETE.json"))
for p in markers:
    count = json.loads(p.read_text())["communities"]
    total += count
    print(f"{p.parent.name}: {count} labels")
print(f"\nCompleted graphs: {len(markers)} / 134")
print(f"Total completed labels: {total}")
PY
```

## Restart after a timeout

First check that the previous job ended using `squeue` and `sacct`. Then run the
same submission command each time:

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
sbatch run_graphify_labeling_all.slurm
```

Use the **new job ID** in subsequent status/log commands. The runner verifies saved
completion markers and output hashes, skips completed graphs, and restarts an
unfinished graph from the original input JSON. It does not resume individual LLM
batches inside that graph. A lock prevents simultaneous writers to the output tree.
No automatic resubmission is configured.

## Time limits

The current script has two limits:

- `#SBATCH --time=03:50:00`: total Slurm allocation, including setup and model startup.
- `environment.timeout=13800`: mini's foreground-command timeout, in seconds.

The supplied course instructions specify a **four-hour maximum**. Keep the current
3 h 50 min allocation and resubmit after timeouts under those rules. Check the
partition's advertised maximum with:

```bash
sinfo -p gpu -o "%P %l"
```

That partition value does not override the course limit or account/QoS limits.
The earlier suggestion of a 12-hour run applies only if the course administrators
explicitly allow it. If a longer allocation is authorized, both limits must change:
for example, set `environment.timeout=43200` in the cluster copy of the script and
submit with:

```bash
# Only if a 12-hour allocation is authorized and supported by the cluster:
sbatch --time=12:00:00 run_graphify_labeling_all.slurm
```

Changing the file or using `sbatch --time` affects a new submission, not job 32890
already running. Changing only Slurm's limit leaves the agent command capped at
13,800 seconds. The default script remains unchanged.

## Implementation, setup and final verification

The job uses one GPU, two CPUs and 64 GB system RAM. Qwen runs only inside the
allocation; do not start inference on the login node. It loads `uv/0.12.7` and
`cuda/13.2`, prepares `.venv-labeling`, and installs `vllm==0.32.0`,
`mini-swe-agent==2.4.6` and `graphifyy==0.9.102`. The server loads offline weights
from `/models/hub/models--Qwen--Qwen3.8-27B`, selecting the snapshot via `refs/main`.
It uses a 32,768-token context, one sequence, 75% GPU-memory utilization and disabled
thinking. The local model alias is `cluster-qwen`.

The job adapts the supplied `template_nca_cluster.zip`; its `run.slurm` and
`eval.sh` matched the checked-in [course template](../guides/mini-swe-agent-cluster/).
The benchmark workload is replaced with the
[labeling task](../scripts/label_graphs_task.md). mini orchestrates the command;
Graphify constructs prompts and Qwen generates community names. The OpenAI backend
is the protocol for localhost vLLM with a dummy credential, not a paid OpenAI model.
No private API key is required.

The runner checks all extraction records against `data/selected_issues.csv` and
`data/graphify_results.csv` before labeling. Inputs remain in
`data/graphs/INSTANCE/graph.json.gz` and `GRAPH_REPORT.md`; no checkout, extraction
or benchmark evaluation is performed. It rejects known batch failures/fallbacks,
missing/placeholder labels and nonzero Graphify exits before writing a marker.
Graphify re-clusters, so original membership and IDs can change. Validation checks
coverage and known failures, not semantic correctness. Reports can omit purely
structural communities; use the label map for full coverage.

After mini exits, the job independently verifies all completion markers and hashes.
To run that final verification manually without model calls:

```bash
.venv-labeling/bin/python scripts/label_all_graphify.py \
  --output-dir data/graphify_labeled/all --verify-complete
```

Success prints `All 134 graphs completed and hashes verified`. Keep final results
in `/projects/nca-course/$USER` when available, as requested by the course. The
cluster generator's labeled mode reads these reports in place, at
`data/labeled_graphs_cluster/INSTANCE/graphify-out/GRAPH_REPORT.md`; no copying into another layout is needed.

### Initial transfer commands

For initial setup or intentional updates, run these from the **Mac**. These commands
were prepared earlier; the observed working jobs establish that a cluster workspace
exists, not that each exact transfer command below was used. Do not overwrite active
job scripts or inputs while a run is in progress.

```bash
cd /Users/luca/Documents/Master/Semester3/NCA/agents-md-scout
R=bre.usi.ch:/scratch/nca-course/beltrl/agents-md-scout
ssh -o User=beltrl@usi.ch bre.usi.ch 'mkdir -p /scratch/nca-course/beltrl/agents-md-scout/{scripts,data/graphs,logs}'
scp -o User=beltrl@usi.ch run_graphify_labeling_all.slurm "$R/"
scp -o User=beltrl@usi.ch scripts/label_all_graphify.py scripts/label_graphs_task.md "$R/scripts/"
scp -o User=beltrl@usi.ch data/selected_issues.csv data/graphify_results.csv "$R/data/"
rsync -av -e 'ssh -o User=beltrl@usi.ch' data/graphs/ "$R/data/graphs/"
```

Only scripts, inventory CSVs and saved inputs are transferred; no `.env`, local
virtual environment or repository clones. The original graph transfer was about 165 MB.

## Earlier single-Gin trials (historical)

The 12–13 November attempts used the old workspace `/scratch/beltrl/agents-md-scout`:

| Attempt | Script/job | Result recorded at the time |
|---|---|---|
| Interactive GPU shell | `srun`, job 28427 | Pending for Priority; no inference observed. |
| Custom Python client | [run_labeling.slurm](../run_labeling.slurm), job 29700 | Pending for Resources; successful labeling was not established. Writes to `data/labeled_graphs_cluster/`. |
| Native single-Gin trial | [run_graphify_labeling.slurm](../run_graphify_labeling.slurm), job 30079 | Submission confirmed; successful inference/output validation was not established. Writes to `data/graphify_labeled/gin-gonic__gin-1805-JOB_ID/`. |

These trials did not establish a working full labeling workflow. Use the all-graphs
script documented above; the old ten-minute jobs and old scratch path are not the
current procedure. Earlier package/dry-run checks established input readability and
package compatibility only.

Before the observed cluster run, local checks passed Bash syntax, the 134-input
inventory, and temporary native Graphify fixtures with simulated labels. Those
fixtures checked completion skipping, fallback rejection and output-hash validation;
they did not run a model. A local package-install probe failed on sandbox DNS, which
was a local limitation, not evidence of a cluster failure. The 15 November cluster
screenshots now establish actual model-generated output and working graph-level resume.
