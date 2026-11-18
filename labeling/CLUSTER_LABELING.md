# Community labeling on USI bre

## Retained workflow and successful run

Use `graphify_all.slurm` and `label_all_graphify.py` for native Graphify labeling
of all 134 selected issue/base-commit graphs. `run_graphify.py` remains the
separate code-only extraction script. The older custom clients and single-Gin
launchers have been removed.

In the chat “Find ways to parallelize labeling”, the cluster screenshot was
recorded as confirming job **33104** running with both concurrency settings at
**4** on 15 November 2026. On 16 November the final screenshot showed all **134**
graphs completed. The results were downloaded from
`data/graphify_labeled/all/` into `labeling-results/`.

The retained local files now match the successful settings:

- Graphify: `--batch-size=5 --max-concurrency=4 --no-viz --min-community-size=0`.
- vLLM: `--max-num-seqs 4`, context 32,768, GPU-memory utilization 75%, thinking disabled.
- One graph at a time, up to four concurrent requests of five communities each.

The local archive `data/labeling-results.zip` contains 134 completion bundles and
88,255 labeled communities. On 18 November 2026 every bundle's base commit,
source graph hash and three output hashes were verified against the local inputs.
Concurrency is not stored in those markers; its provenance is the confirmed chat
record above. This is a saved result, not a live cluster status report.

## Submit

From the Mac, on the USI network or VPN:

```bash
ssh -o User=beltrl@usi.ch bre.usi.ch
```

Then in the cluster terminal, with the current scripts and saved inputs available:

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
mkdir -p logs
sbatch labeling/graphify_all.slurm
```

The earlier name of this launcher was `run_graphify_labeling_all.slurm`; it is now
`labeling/graphify_all.slurm` after the project folder reorganization.

The job requests one GPU, two CPUs, 64 GB RAM and 3 h 50 min. It prepares
`.venv-labeling` with `vllm==0.32.0`, `mini-swe-agent==2.4.6` and
`graphifyy==0.9.102`. It loads cached Qwen3.8-27B weights via `refs/main`, starts
vLLM on localhost and uses mini-SWE-agent to invoke the deterministic runner.
The agent task is embedded in the launcher; no separate task file is needed.
The `openai` backend means the local server protocol, with a dummy credential.

Submit one labeling job at a time. The course permits only one group member to
use the cluster at a time and specifies a four-hour maximum allocation. SSH can
close after submission; the Slurm job runs independently.

## Monitor and resume

Replace `JOB_ID` with the returned submission ID:

```bash
squeue -j JOB_ID
sacct -j JOB_ID --format=JobID,State,Elapsed,Timelimit,ExitCode
tail -F logs/graphify-all-JOB_ID.out
tail -F logs/label-run-JOB_ID.out
```

Other logs are `logs/vllm-all-JOB_ID.out`,
`logs/mini-labeling-JOB_ID.json` and each instance's `label.log`.
Ctrl+C exits the log viewer without stopping the job. Use `sacct` for final
status after a job leaves `squeue`; absence from the queue does not prove success.

After a timeout, confirm the previous job ended, then submit the same command.
Completed graphs are checked against their configuration and output hashes and
skipped. An unfinished graph restarts from the original source graph: there is
no reliable per-batch checkpoint. A lock prevents concurrent output writers.
No automatic resubmission is configured. mini's command timeout is 13,800 seconds;
the Slurm allocation also includes setup and model startup.

## Outputs and verification

Default output: `data/graphify_labeled/all/INSTANCE/`.

| File | Purpose |
|---|---|
| `graphify-out/.graphify_labels.json` | Full community ID-to-label map. |
| `graphify-out/graph.json` | Native labeled graph. |
| `graphify-out/GRAPH_REPORT.md` | Readable native graph report. |
| `label.log` | Graphify output and errors. |
| `COMPLETE.json` | Configuration, source hash, community count and output hashes. |

The runner verifies the selected inputs against `data/graphify_results.csv` and
`data/selected_issues.csv`. It rejects nonzero exits, known fallback errors and
missing or placeholder labels. It does not assess semantic accuracy. Native
labeling reruns clustering, so IDs and membership may change. The label map is
the coverage inventory; reports can omit purely structural communities.

The launcher independently verifies all completion bundles after mini exits.
Manual verification makes no model calls:

```bash
.venv-labeling/bin/python labeling/label_all_graphify.py \
  --output-dir data/graphify_labeled/all --verify-complete
```

Expected: `All 134 graphs completed and hashes verified`.
To check only the source inventory, use `--check-only`.

## Download and use reports

From a Mac terminal outside SSH:

```bash
mkdir -p ~/Downloads/labeling-results
rsync -av --progress -e 'ssh -o User=beltrl@usi.ch' \
  bre.usi.ch:/scratch/nca-course/beltrl/agents-md-scout/data/graphify_labeled/all/ \
  ~/Downloads/labeling-results/
```

The downloaded archive in this project uses the root `labeling-results/`.
The generator's current default is a different layout:
`data/labeled_graphs_cluster/INSTANCE/graphify-out/GRAPH_REPORT.md`.
For `generate_agents_md.py`, pass `--report` with the actual report path, or
arrange reports in that expected layout before using the generator's cluster
launchers. The labeler does not copy them there automatically.
