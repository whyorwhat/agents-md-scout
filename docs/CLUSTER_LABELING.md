# Community labeling on USI bre

Session record, 12–13 November 2026. The client is
[label_communities_cluster.py](../scripts/label_communities_cluster.py), which processes
all JSON communities using sampled symbols/files/relations. It writes separate results
to `data/labeled_graphs_cluster/`; the original graphs and OpenAI outputs stay intact.

**Last confirmed state (13 November, about 10:04 on the Mac clock):** batch job
**29700 was PENDING (Resources), with zero runtime**. Submission succeeded; model
startup, endpoint health, labeling and output validation have not been observed.
The older interactive job 28427 was last observed pending for Priority.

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

The most recent screenshot, around 10:04 on the Mac clock on 13 November, showed
`PENDING (Resources)`, elapsed `0:00` / `00:00:00`. The accounting entry's `ExitCode 0:0`
for this **pending** job does not indicate a completed or successful run.
`squeue --start` estimated `2026-11-13T13:57:44` on `node17`: this is a scheduler estimate,
not a guarantee, and must not be assumed to use the Mac's Europe/Zurich timezone.

### Pending checks after the job starts

These log commands are provided for the next step; **they have not yet been verified
in the session**. Run them from `/scratch/$USER/agents-md-scout` once the files exist.

```bash
tail -n 60 logs/labeling-29700.out
tail -n 60 logs/vllm-29700.out
```

Use the actual new job ID for a later submission. The paths match the Slurm output
pattern and server log in `run_labeling.slurm`. No model-startup output, healthy endpoint,
completed label run, output validation or measured computing cost has been observed yet.
