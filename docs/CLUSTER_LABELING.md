# Community labeling on USI bre

Session record, 12–13 November 2026. Two labeling variants are recorded:

- The initial [custom Python client](../scripts/label_communities_cluster.py), submitted
  with `run_labeling.slurm` as job **29700**, writes to `data/labeled_graphs_cluster/`.
- The newer **native `graphify label`** variant, submitted with
  [run_graphify_labeling.slurm](../run_graphify_labeling.slurm) as job **30079**, writes
  to `data/graphify_labeled/`. See [section 9](#9-native-graphify-labeling-job).

Both use the local vLLM server and preserve the original graphs and OpenAI outputs.
**Last confirmed state (13 November, about 14:55 on the Mac clock):** job **29700 was
still PENDING (Resources), with zero runtime**; submission of **30079 succeeded**, but
its queue/runtime status was not shown. Model startup, endpoint health, labeling and
output validation remain unobserved. The older interactive job 28427 was last observed
pending for Priority. Cancellation of these jobs has not been confirmed.

## 1. Connect and create the workspace

**Mac terminal:**

```bash
ssh beltrl@usi.ch@bre.usi.ch
```

**Cluster terminal:** the Unix account is `beltrl`. Here `$USER` is the remote user,
not the Mac account.

```bash
cd "/scratch/$USER"
mkdir -p agents-md-scout
cd agents-md-scout
pwd
mkdir -p scripts data/graphs data/labeled_graphs_cluster logs
ls -R
```

`pwd` confirmed `/scratch/beltrl/agents-md-scout`; the directories were listed.

## 2. Copy the client and one graph

**Another Mac terminal:** these are the commands used, with explicit remote paths so
that the Mac shell does not expand `$USER` into the wrong account name.

```bash
scp -r -o User=beltrl@usi.ch /Users/luca/Documents/Master/Semester3/NCA/agents-md-scout/scripts/label_communities_cluster.py bre.usi.ch:/scratch/beltrl/agents-md-scout/scripts/
scp -r -o User=beltrl@usi.ch /Users/luca/Documents/Master/Semester3/NCA/agents-md-scout/data/graphs/gin-gonic__gin-1805 bre.usi.ch:/scratch/beltrl/agents-md-scout/data/graphs/
```

Remote directory listings confirmed the script and the graph folder containing
`graph.json.gz` and `GRAPH_REPORT.md`. No `.env` or private OpenAI key was needed.

**Cluster terminal:**

```bash
cd "/scratch/$USER/agents-md-scout"
python3 scripts/label_communities_cluster.py gin-gonic__gin-1805 --dry-run
```

Confirmed output:

```text
gin-gonic__gin-1805: 50 communities; sampled input per community
```

This validates the local graph inventory, without loading a model or contacting a server.

## 3. Inspect the available environment

**Cluster terminal:** the following read-only commands were run.

```bash
sinfo -o "%P %G %l %a"
ls -lh /models
ls -lh "/scratch/$USER/images"
ls -lh /models/hub
command -v vllm
command -v apptainer
ls -lh /models/hub/models--Qwen--Qwen3.8-27B/snapshots/
ls -lh /models/hub/models--Qwen--Qwen3.8-27B/snapshots/*/
ls -lh /apps
module avail 2>&1
```

Observed results:

- The `gpu` partition advertises `gpu:rtxpro6000:4`. The supplied hardware information
  reports 96 GB VRAM per GPU; runtime visibility still needs checking after allocation.
- Cache folder names include `Qwen3.6-27B`, `Qwen3.8-27B` and
  `Qwen3-VL-235B-A22B-Instruct-FP8`. The inspected Qwen3.8 snapshot lists 18 safetensors
  symlinks plus tokenizer/config files. These listings do **not** validate model identity,
  complete readable weights, GPU memory requirements or vLLM compatibility.
- `command -v vllm` returned no path in the original environment;
  `command -v apptainer` returned `/usr/bin/apptainer`. The personal image directory
  contained `python_3.12-slim.sif`, which was not used for this run.
- No vLLM module was available; `uv/0.12.7` was available.

## 4. Create the project environment

**Cluster terminal:**

```bash
cd "/scratch/$USER/agents-md-scout"
module load uv/0.12.7
uv venv --python 3.12 .venv-cluster
source .venv-cluster/bin/activate
python --version
uv pip install vllm openai
```

Python reported **3.12.14**. Installation succeeded with **199 packages**, including
`vllm 0.33.0`, `torch 2.14.0` and `transformers 5.20.2`. The hardlink warning meant that
uv copied files instead; it was not an installation failure and needs no reinstall.

The following checks also completed:

```bash
df -h "/scratch/$USER" "$HOME"
du -sh .venv-cluster
uv pip check
```

The filesystems reported approximately 25 TB free for scratch and 20 TB for home;
these are shared filesystem figures, **not personal quotas**. The environment occupied
8.7 GB. `uv pip check` reported all 199 packages compatible. This checks package
requirements, not CUDA runtime or model compatibility.

Installation is local to the project environment: no sudo or global installation was
used. Shared model weights should remain read-only. Run inference only on a node
allocated through Slurm.

## 5. Request the short interactive trial

**Cluster terminal, with the project environment active:** this was the first GPU
resource request submitted, before the smaller batch trial below.

```bash
srun --partition=gpu \
  --nodes=1 \
  --ntasks=1 \
  --gres=gpu:rtxpro6000:1 \
  --cpus-per-task=4 \
  --mem=64G \
  --time=00:15:00 \
  --pty bash
```

Last confirmed output:

```text
srun: job 28427 queued and waiting for resources
```

The request is for **one GPU, four CPUs, 64 GB system RAM and 15 minutes walltime**.
`--mem=64G` is not GPU VRAM. This is an initial trial allocation, not a validated model
requirement. The runtime limit starts when the job starts, rather than when it enters
the queue.

The total computing budget is **$15**. Cluster tariffs have not been established, so
neither this allocation's dollar cost nor queue charging is known. A short walltime
limits runtime; it does not establish a dollar spending cap.

## 6. Check the interactive queue from a second connection

The original terminal remained occupied by the waiting `srun`. The user typed
`hostname`, `echo "$SLURM_JOB_ID"`, `nvidia-smi` and `squeue -u "$USER"` there, but no
outputs appeared: these are **not confirmed executed checks**.

**A second Mac terminal:** this connection succeeded.

```bash
ssh -o User=beltrl@usi.ch bre.usi.ch
```

**Second cluster terminal:**

```bash
squeue -j 28427 -o "%.18i %.9T %.10M %.40R"
squeue --start -j 28427
```

The first command showed `PENDING`, reason `Priority`, elapsed `0:00`. The second
estimated a start on 12 November at 22:01:25 on `node18`, still pending for Priority.
That estimate was not a guaranteed allocation; the original waiting terminal remained
unchanged late on 12 November. The cluster clock's timezone has not been established.

Cancellation was suggested, **not observed**: Ctrl+C in the waiting terminal, or
`scancel 28427` from another cluster connection, cancels that particular request.
`exit` releases an allocated interactive shell. Do not assume the old job ended or was
cancelled when the new batch job was submitted. The suggested historical `sacct` check
for job 28427 was not shown running and has no recorded result.

## 7. Copy and submit the smaller batch trial

[run_labeling.slurm](../run_labeling.slurm) is a smaller, non-interactive alternative
for the same Gin graph: one GPU, two CPUs, 64 GB **system RAM**, ten minutes, no exclusive
node allocation. RAM stays at 64 GB because model loading has not been measured.
It uses the existing environment and first cached Qwen3.8-27B snapshot without downloads,
limits vLLM to 75% GPU memory, a 4,096-token context and one sequence, and disables thinking
through the chat template's `enable_thinking` setting. Model/runtime compatibility is still
unverified. The labeling input cap is 3,000 characters; this is not a tokenizer guarantee.

**Mac terminal:** the copy completed at 100% (1,719 bytes), followed by this SSH login.

```bash
scp -o User=beltrl@usi.ch \
  /Users/luca/Documents/Master/Semester3/NCA/agents-md-scout/run_labeling.slurm \
  bre.usi.ch:/scratch/beltrl/agents-md-scout/
ssh beltrl@usi.ch@bre.usi.ch
```

**Cluster terminal:** these submission commands were actually run.

```bash
cd "/scratch/$USER/agents-md-scout"
mkdir -p logs
sbatch run_labeling.slurm
```

Confirmed output on 13 November, around 10:02 on the Mac clock:

```text
Submitted batch job 29700
```

This confirms submission, not successful model startup or labeling. The batch job is
independent of the SSH session: once allocated, it starts its server and labeling client
automatically, unlike the earlier interactive job, which only requests a shell.

Create `logs` before `sbatch`: Slurm opens `logs/labeling-JOB_ID.out` before executing
the script. Server output goes to `logs/vllm-JOB_ID.out`. The server binds only to
localhost on a job-derived port, with an occupied-port check. Startup waits at most about
five minutes, checking process liveness and `/health`; failure prints the end of the log.
The job runs labeling and exits automatically, cleaning up its own server process.
No interactive terminal, installation, automatic resubmission or OpenAI key is required.

The file passed local `bash -n` and was subsequently submitted as job 29700; runtime
and model compatibility remain unverified. Ten minutes may be insufficient. Tariffs
remain unknown, so this is not a promise of completion or a dollar cost cap within the
$15 budget. No claim is made about whether queue time is charged.

## 8. Check the submitted batch job

**Cluster terminal:** these status commands were run and their outputs observed.

```bash
squeue -j 29700 -o "%.18i %.12T %.10M %.50R"
squeue --start -j 29700
sacct -j 29700 --format=JobID,State,Elapsed,ExitCode
```

The earlier screenshot, around 10:04 on the Mac clock on 13 November, showed
`PENDING (Resources)`, elapsed `0:00` / `00:00:00`. The accounting entry's `ExitCode 0:0`
for this **pending** job does not indicate a completed or successful run.
`squeue --start` estimated `2026-11-13T13:57:44` on `node17`: this is a scheduler estimate,
not a guarantee, and must not be assumed to use the Mac's Europe/Zurich timezone.

### Log checks for the initial batch job

These commands were run after reconnecting, in the screenshot around 14:08 on
13 November. Both `tail` calls returned `No such file or directory` while job 29700
was still pending; no model or labeling log content was available.

```bash
cd "/scratch/$USER/agents-md-scout"
tail -n 60 logs/labeling-29700.out
tail -n 60 logs/vllm-29700.out
```

Use the actual new job ID for a later submission. The paths match the Slurm output
pattern and server log in `run_labeling.slurm`. No model-startup output, healthy endpoint,
completed label run, output validation or measured computing cost has been observed yet.

## 9. Native Graphify labeling job

[run_graphify_labeling.slurm](../run_graphify_labeling.slurm) uses **`graphify label`**
in place of the custom Python labeler. The previous job and scripts remain unchanged.
It keeps the one-GPU, two-CPU, 64-GB RAM, ten-minute request and the same cached-model
vLLM startup. Its GPU/model compatibility and runtime are still unverified on bre.

The Graphify version is `graphifyy==0.9.102`. The following setup and package check
completed in the existing cluster environment before submission:

```bash
cd "/scratch/$USER/agents-md-scout"
module load uv/0.12.7
source .venv-cluster/bin/activate
uv pip install 'graphifyy==0.9.102'
uv pip check
```

The 14:55 screenshot confirms installation of 28 packages, including
`graphifyy==0.9.102`, followed by `uv pip check`: **227 packages checked, all installed
packages compatible**. Package compatibility does not establish model/GPU compatibility.

The copy command for the new file, from the **Mac**, is:

```bash
# Mac terminal
scp -o User=beltrl@usi.ch /Users/luca/Documents/Master/Semester3/NCA/agents-md-scout/run_graphify_labeling.slurm bre.usi.ch:/scratch/beltrl/agents-md-scout/
```

```bash
# Cluster terminal
cd "/scratch/$USER/agents-md-scout"
mkdir -p logs
sbatch run_graphify_labeling.slurm
```

The cluster submission succeeded, as shown in the 13 November screenshot around
14:55 on the Mac clock:

```text
Submitted batch job 30079
```

This is the native Graphify job, distinct from custom-client job 29700. Submission is
not evidence that the model has started or that labeling has completed. The subsequent
status checks in that screenshot still targeted **29700**, showing `PENDING (Resources)`
and zero runtime; they did not show the state of 30079.

The job expands the saved Gin `graph.json.gz` into a separate job-specific folder,
`data/graphify_labeled/gin-gonic__gin-1805-JOB_ID/graphify-out/graph.json`.
Graphify needs this JSON, not just the original Markdown. After its local server is
ready, the job executes the following command (`work` and `url` are set inside the job):

```bash
OPENAI_BASE_URL="$url/v1" OPENAI_API_KEY=local-vllm \
  graphify label "$work" --backend=openai --model=cluster-qwen \
  --batch-size=5 --max-concurrency=1 --no-viz --min-community-size=0
```

Here `openai` selects the protocol used by the **localhost vLLM server**, with a dummy
credential; it does not select a paid OpenAI model or use the private API key.
`--backend=ollama` instead requires an actual Ollama server and a model installed there;
that backend is not interchangeable with the vLLM server prepared in this project.

Graphify 0.9.102 reruns clustering during `label`, remaps IDs by overlap and then names
communities. Original membership/IDs are therefore not guaranteed identical; no source
re-extraction is performed. Small batches limit context use. `--min-community-size=0`
includes thin communities in the regenerated report. The output directory contains
`GRAPH_REPORT.md`, `graph.json`, `.graphify_labels.json` and analysis sidecars. Native
labeling uses representative node names and may fall back to structural names if LLM
batches fail, so inspect the logs and labels rather than treating file existence as
proof of successful model responses.

Slurm output is `logs/graphify-labeling-JOB_ID.out`; the server log remains
`logs/vllm-JOB_ID.out`. This variant passed local `bash -n` and an offline invocation of
the native CLI on a temporary Gin graph copy, with simulated labels: 50 labels and
native graph/report/map outputs were generated. No test files, model runs, remote
commands or API calls were used for that local check. The job was subsequently submitted
on bre as 30079; no model-startup or native-labeling result has been observed yet.

## 10. Check both variants and read the native job logs

These commands were suggested after the 14:55 screenshot; their results have **not**
yet been observed. Run them on the cluster to check both submissions, including jobs
that may have left the queue:

```bash
squeue -j 29700,30079 -o "%.18i %.12T %.10M %.50R"
sacct -j 29700,30079 --format=JobID,State,Elapsed,ExitCode
squeue --start -j 30079
```

If keeping only the native Graphify variant, the optional command below cancels the
older custom-client job. It was recommended, **not confirmed executed**:

```bash
scancel 29700
```

After job 30079 starts, inspect its own logs (future checks, not observed outputs):

```bash
cd "/scratch/$USER/agents-md-scout"
tail -n 60 logs/graphify-labeling-30079.out
tail -n 60 logs/vllm-30079.out
```

On successful completion, the native report and label map are expected at:

```text
data/graphify_labeled/gin-gonic__gin-1805-30079/graphify-out/GRAPH_REPORT.md
data/graphify_labeled/gin-gonic__gin-1805-30079/graphify-out/.graphify_labels.json
```

These files have not been inspected or confirmed to exist on bre. Use the actual job
ID for later submissions; do not resubmit just to check status. The $15 budget and
unknown cluster tariffs still apply.
