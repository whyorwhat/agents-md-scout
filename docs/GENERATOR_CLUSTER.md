# Generator on USI bre

How to run the AGENTS.md generator of [GENERATOR.md](GENERATOR.md) on the USI bre cluster for the labeled issue
`gin-gonic__gin-1805`, following the course guides in [guides/](../guides/):
[usi-bre.md](../guides/usi-bre.md), [mini-swe-agent-cluster.md](../guides/mini-swe-agent-cluster.md) and the job
template ([run.slurm](../guides/mini-swe-agent-cluster/run.slurm), [eval.sh](../guides/mini-swe-agent-cluster/eval.sh)).
The runner, prompt and model (`openai/gpt-6-luna` through the OpenAI API) are those of the Mac; the agent's commands
run in Apptainer instead of Docker.

**Status (14 November 2026): works.** Job 31226, run with the fixes below, wrote `AGENTS.md`. Update this file with
what you observe in later runs. The two earlier jobs failed:
- Job 30105 (`batch`, `node13`) completed the setup (`.venv`, packages, gin clone, image pull), found the key and
  reached the OpenAI API. It then stopped at the image check, before any model call: `--fakeroot` failed in
  `golang:1.12`. The runner and the job script no longer use `--fakeroot`.
- Job 30115 (`node13`) built the agent's sandbox, but every agent command failed before bash started: Apptainer could
  not mount the sandbox at `/work`, which does not exist in the image. The agent never saw the repo and stopped
  with `RepeatedFormatError`. [apptainer_env.py](../generator/apptainer_env.py) now
  creates `/work` in the sandbox. The final copy to `/projects` also failed: `/projects` does not exist on bre.

## 1. Course rules that apply here

From the course guides:
- connect from the USI wifi or the VPN, with `ssh`, and copy files with `scp` or `rsync`. Do not connect with VS Code
  or another IDE
- read the bre documentation linked in the course email before the first job
- only one person per group uses the cluster at a time: before submitting, check with your teammates that none of
  their jobs is queued or running
- compute in `/scratch/nca-course/$USER` and store the outputs in `/projects/nca-course/$USER`; both folders are
  shared with the other students. On 13 November `/projects` did not exist on bre (login node and `node13`): ask the
  course staff where outputs should go. Until then the results stay in the scratch workspace (§8)
- the disk quota is limited and shared, so clean up when you are done (§9). A job runs for at most 4 hours
- local models only from `/models/hub`, with `HF_HOME` pointing there. The generator loads no local model (the model
  runs at OpenAI), so this rule does not apply here

## 2. What changes compared with the Mac and the course template

| | Mac ([GENERATOR.md](GENERATOR.md)) | bre (this file) |
|---|---|---|
| Runner, prompt, model, cost cap | [generate_agents_md.py](../generator/generate_agents_md.py), [generate_agents_md.md](../generator/generate_agents_md.md), `openai/gpt-6-luna`, $1 | the same |
| Input | `data/labeled_graphs/gin-gonic__gin-1805/GRAPH_REPORT.md`, `repos/gin` at `base_commit` | the same, copied to bre (the job clones gin) |
| Agent's commands run in | Docker (`--image golang:1.12`) or the host | Apptainer: `--runtime apptainer --image golang_1.12.sif`, the same Docker image converted |
| Started by | `python generator/generate_agents_md.py ...` in a terminal | Slurm batch job [generate_agents_md.slurm](../generator/generate_agents_md.slurm) |

The job script is adapted from the course template. It keeps `module load uv/0.12.7`, Python 3.12 in `.venv`, the
caches in `/scratch/nca-course/$USER` (`UV_CACHE_DIR`, `UV_PYTHON_INSTALL_DIR`, `APPTAINER_CACHEDIR`), the setup inside
the job, `MSWEA_SINGULARITY_EXECUTABLE=apptainer`, `LITELLM_SUPPRESS_DEBUG_INFO` and `MINISWEAGENT_LOG_LEVEL=DEBUG`.
It differs in:

| | Course template | This job | Why |
|---|---|---|---|
| GPU, partition | `--partition=gpu`, `--gres=gpu:1`, `module load cuda/13.2`, vLLM serving Qwen | no GPU, submitted to the `batch` partition (CPU nodes) with `sbatch -p batch` (§6) | the model runs at OpenAI, so a GPU would sit idle and the job would wait for the 2 GPU nodes |
| HF cache | `HF_HOME`, `HF_HUB_CACHE`, `HF_DATASETS_CACHE` set | not set | no local model is loaded |
| mini-swe-agent | cloned at `bc85a45` (version 2.2.8), with `uv init` | 2.4.6 from PyPI, pinned by `requirements.txt` | the same version as the Mac runs, so the same `mini.yaml` prompt. The singularity environment is the same in both versions |
| Apptainer flags | mini's default `--contain --cleanenv --fakeroot` | `--contain --cleanenv`, without `--fakeroot` | on bre `--fakeroot` runs a fakeroot binary inside the container, which fails in `golang:1.12` (job 30105). The agent's commands run as your user, not as root as in Docker; Go builds and tests do not need root |
| Cost tracking | `MSWEA_COST_TRACKING=ignore_errors` | default | keeps the $1 `--cost-limit` of the runner enforced; litellm knows the price of `gpt-6-luna` |
| What runs | `mini-extra swebench --environment-class singularity` | `generate_agents_md.py --runtime apptainer` | our runner and prompt, on mini's singularity environment |
| Resources | 2 CPUs, 12 GB, 3 h 50 min | 2 CPUs, 8 GB, 30 min | no model in memory; the Mac run took 113 s |
| Logs | `log-%j.out`, `error-%j.err` | `logs/generator-%j.out`, `logs/generator-%j.err` | one folder for all the runs |
| Outputs | `results/` in the submission folder | copied to `/projects/nca-course/$USER` when that folder exists | as [usi-bre.md](../guides/usi-bre.md) asks; it did not exist on 13 November |

**Apptainer.** Like the template, the runner uses mini-swe-agent's singularity environment with the `apptainer`
executable. It goes through a small subclass ([apptainer_env.py](../generator/apptainer_env.py)) that adds two
things. First, the system variables the prompt of `mini.yaml` needs; the template's `swebench.yaml` does not use them.
Second, the folders `/work` and your home inside the writable sandbox, which Apptainer cannot create itself (job
30115); the template binds no extra folder, so it does not need this. As with Docker, the
container sees only the sandbox (`repo/` and `GRAPH_REPORT.md`) at `/work` and has network access. `--cleanenv` keeps
the host environment out of the agent's commands, including the OpenAI key.

Two differences to keep in mind when comparing with a Mac run:
- the prompt's system line comes from the host: `Linux` on bre, `Darwin` on the Mac (where mini also tells the agent
  to use `sed -i ''`)
- the last Mac run ran on the host (`"image": null` in its `COMPLETE.json`), so with the Mac's toolchain; on bre the
  agent has Go 1.12, the version declared in gin's `go.mod`

## 3. Connect and create the workspace

**Mac terminal**, on the USI wifi or the VPN: set your USI username (the part before `@usi.ch`); the later Mac
commands use it too.

```bash
U=your-usi-username
ssh -o User=$U@usi.ch bre.usi.ch
```

**Cluster terminal:** here `$USER` is your cluster account.

```bash
mkdir -p "/scratch/nca-course/$USER/agents-md-scout"
cd "/scratch/nca-course/$USER/agents-md-scout"
chmod 700 .   # the parent folder is shared with the course: keep the workspace, and the key of §5, private
mkdir -p generator data/labeled_graphs logs
```

## 4. Copy the files

**Mac terminal** (a new one; set `U` again if needed), from the project root. Each `scp` asks for the password.

```bash
cd ~/Developer/usi_code/agents-md-scout
R="bre.usi.ch:/scratch/nca-course/$U/agents-md-scout"
scp -o User=$U@usi.ch requirements.txt "$R/"
scp -o User=$U@usi.ch generator/generate_agents_md.py generator/generate_agents_md.md generator/apptainer_env.py generator/generate_agents_md.slurm "$R/generator/"
scp -o User=$U@usi.ch data/selected_issues.csv "$R/data/"
scp -r -o User=$U@usi.ch data/labeled_graphs/gin-gonic__gin-1805 "$R/data/labeled_graphs/"
```

Each command is one line: if the destination (`"$R/..."`) is missing, `scp` takes the last file as the destination
and fails with `Not a directory`. Not copied: `.env` (it holds other tokens too; §5 creates one with the OpenAI key
only), `.venv` (macOS binaries) and `repos/gin` (the job clones it, with the full history that `git archive` needs).

## 5. Add the OpenAI key

The cluster needs its own `.env` holding only `OPENAI_API_KEY`. Both ways below keep the key off the screen and out
of the shell history.

**Mac terminal**, from the project root: sends only the key line of the Mac `.env`.

```bash
grep '^OPENAI_API_KEY=' .env | ssh -o User=$U@usi.ch bre.usi.ch "umask 077; cat > /scratch/nca-course/$U/agents-md-scout/.env"
```

**Or, cluster terminal:** paste the key at the prompt (nothing appears while you paste), then press Enter.

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
read -rs -p "OpenAI API key: " key; echo
(umask 077; printf 'OPENAI_API_KEY=%s\n' "$key" > .env); unset key
```

**Check, cluster terminal:**

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
ls -l .env                        # expected: -rw------- (only you can read it)
grep -c '^OPENAI_API_KEY=.' .env  # expected: 1 (counts the line without printing the key)
```

The runner loads `.env` as on the Mac. `mini-extra config setup` is not needed: the job sets `MSWEA_CONFIGURED=true`,
so mini skips its interactive first-run setup, which would block a batch job.

## 6. Submit the job

**Partition.** `sinfo -s` on 13 November 2026 listed three partitions:

| Partition | Nodes | Use |
|---|---|---|
| `batch` (default, marked `*`) | 15 CPU nodes, `node[3-16,19]` | **this job**: it needs no GPU |
| `gpu` | 2 GPU nodes, `node[17-18]` | jobs that need a GPU, such as the template and the labeling; both nodes were busy |
| `vsc` | 2 nodes, `node[1-2]` | purpose unknown: do not use it |

The job script keeps the template's `#SBATCH --partition=gpu`; `-p batch` on the command line overrides it. Without
`-p batch` the job would wait for the GPU nodes without using them.

**Cluster terminal.** Replace `TEAMMATE_USER` with your teammates' cluster accounts, separated by commas: no job of
your group may be queued or running (§1).

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
squeue -u "$USER,TEAMMATE_USER"                 # expected: no jobs
scontrol show partition batch | grep -i allow   # expected: AllowGroups=ALL and AllowAccounts=ALL (or yours listed)
sbatch -p batch generator/generate_agents_md.slurm gin-gonic__gin-1805
```

In the `sbatch` line, `gin-gonic__gin-1805` is the instance to generate for (the script's `$1`, also its default).
Expected: `Submitted batch job JOB_ID`. Submit from the workspace: Slurm writes `logs/generator-JOB_ID.out` and
`.err` relative to it, and `logs/` must already exist (§3). If `scontrol` shows that your group or account is not
allowed on `batch`, ask the course staff before submitting.

The first run also does the setup: it creates `.venv`, installs the packages, clones gin and pulls `golang:1.12` into
`/scratch/nca-course/$USER/images/golang_1.12.sif`, which takes a few minutes. Later runs skip what already exists.

| Resource | Request | Why |
|---|---|---|
| Partition, GPU | `batch`, no GPU | the model runs at OpenAI, so a CPU node is enough |
| CPUs | 2 | as in the template; enough to compile and test Go |
| RAM | 8 GB | system RAM for mini, Go and the container; not measured |
| Time | 30 min | the Mac run took 113 s; the setup, building the sandbox, downloading Go modules and running tests add time. Maximum 4 h |

**Costs.** OpenAI is capped at $1 per run by `--cost-limit`. Cluster
tariffs are unknown (the budget is $15, see [CLUSTER_LABELING.md](CLUSTER_LABELING.md) §5): the time limit caps the
runtime, not the dollars.

## 7. Follow the job

**Cluster terminal**, from the workspace; replace `JOB_ID`.

```bash
squeue -u "$USER"                                                  # PENDING, RUNNING, or gone when finished
squeue --start -j JOB_ID                                           # the scheduler's estimate, not a guarantee
tail -f logs/generator-JOB_ID.out logs/generator-JOB_ID.err        # Ctrl+C stops following, not the job
sacct -j JOB_ID --format=JobID,State,Elapsed,ExitCode
scancel JOB_ID                                                     # only to cancel it
```

The logs show the node and the instance, the setup, the Go version (the image works), the mini banner and the
agent's steps (with mini's debug log). They end with `Wrote .../AGENTS.md`, the line
`Cost $... | ... model calls | tokens ... | time ...` and where the results are.

Check the output of the agent's **first command** in the `.out` log: it is the first command that runs in the
writable sandbox. If it shows `FATAL` or `WARNING` lines from Apptainer instead of the command's output, the
container is broken: cancel the job (`scancel JOB_ID`) and look it up in §10. The `.err` log always shows
`Warning: Input is not a terminal (fd=0).`, which is harmless.

What the [job script](../generator/generate_agents_md.slurm) does:
1. loads uv, sets the caches and variables as in the template, and creates a private temporary directory on the
   node, deleted at the end (also when the time limit stops the job)
2. does the setup, skipping each step already done: `.venv`, packages, gin clone, image
3. checks that `.env` has the key, that the OpenAI API is reachable and that the image runs and has Go; if not, it
   stops before any model call. The check uses the read-only image, so it does not test the agent's sandbox
4. runs `generate_agents_md.py INSTANCE --runtime apptainer --image .../golang_1.12.sif`. mini unpacks the image into a
   writable sandbox in the temporary directory (where `apptainer_env.py` creates `/work` and your home), then runs
   each command with `apptainer exec --contain --cleanenv` in `/work/repo`, with 600 s per command as with Docker
5. copies the output folder to `/projects/nca-course/$USER/agents-md-scout/generated_agents_md/INSTANCE` if
   `/projects/nca-course` exists; otherwise it prints that the results stay in the workspace

## 8. Get the results

The output (`AGENTS.md`, `trajectory.json`, `COMPLETE.json`, as in [GENERATOR.md](GENERATOR.md) §5) is in the workspace,
in `/scratch/nca-course/$USER/agents-md-scout/data/generated_agents_md/gin-gonic__gin-1805/`. If `/projects/nca-course`
exists, the job also copies it to `/projects/nca-course/$USER/agents-md-scout/generated_agents_md/`. A new run
replaces both.

**Mac terminal:** copy it, with the logs of the job, into a separate, git-ignored folder, so the Mac run is kept.
Replace `JOB_ID`.

```bash
cd ~/Developer/usi_code/agents-md-scout
mkdir -p data/generated_agents_md_cluster
scp -r -o User=$U@usi.ch "bre.usi.ch:/scratch/nca-course/$U/agents-md-scout/data/generated_agents_md/gin-gonic__gin-1805" data/generated_agents_md_cluster/
scp -o User=$U@usi.ch "bre.usi.ch:/scratch/nca-course/$U/agents-md-scout/logs/generator-JOB_ID.*" data/generated_agents_md_cluster/gin-gonic__gin-1805/
```

To count the reads of the report, run the command of [GENERATOR.md](GENERATOR.md) §6 on
`data/generated_agents_md_cluster/gin-gonic__gin-1805/trajectory.json`.

## 9. Clean up

Between runs, keep everything: a new run reuses `.venv`, the caches and the image. When the results are on the Mac and
no more runs are planned, free the shared space as the course guides ask. This also deletes the `.env` with the key.
Keep the caches if another project of yours uses them.

**Cluster terminal:**

```bash
cd "/scratch/nca-course/$USER"
rm -rf agents-md-scout .uv-cache .uv-python .apptainer images/golang_1.12.sif
rm -rf "/projects/nca-course/$USER/agents-md-scout"   # if it exists, once the results are on the Mac
du -sh "/scratch/nca-course/$USER"
```

## 10. If something fails

| In the log | Probable cause | What to do |
|---|---|---|
| `invalid partition specified`, `Requested node configuration is not available` or `not allowed` | the partition or the resources are not accepted | check `sinfo -s` and `scontrol show partition batch` (§6), then ask the course staff |
| `No OPENAI_API_KEY in .env` | the key is missing | §5 |
| `OpenAI API not reachable from this node` | the compute node has no internet | ask the course staff (the template installs packages inside the job, so the nodes should have it) |
| an error in `uv pip install`, `git clone` or `apptainer pull` | no internet, or the disk quota is full | check with `du -sh` as in §9, then ask the course staff |
| `FATAL: exec /.singularity.d/libs/fakeroot failed: a shared library is likely missing in the image` | `--fakeroot` in the job script or the runner (job 30105) | copy the current [generate_agents_md.py](../generator/generate_agents_md.py) and [generate_agents_md.slurm](../generator/generate_agents_md.slurm) to bre (§4): they no longer use it |
| another error on the `go version` step | the image cannot run on the node | check that the `.sif` exists, then ask the course staff |
| `can't create /work destination automatically` and `destination /work doesn't exist in container` as output of every agent command | the old [apptainer_env.py](../generator/apptainer_env.py), which does not create `/work` in the sandbox (job 30115) | copy the current `apptainer_env.py` to bre (§4) |
| other `FATAL` or `WARNING` lines from Apptainer as output of the agent's commands | the writable sandbox does not work on the node | cancel the job (`scancel JOB_ID`), then ask the course staff with the log |
| `Read-only file system` or `Permission denied` in the first commands of `trajectory.json` | the container sandbox is not writable without `--fakeroot` | cancel the job (`scancel JOB_ID`) and ask the course staff |
| `RepeatedFormatError` at the end | the model answered three times in a row without a command, usually because all its commands failed | look at the output of the first commands in the `.out` log |
| `mkdir: cannot create directory '/projects': Permission denied` | an older job script, from before the `/projects` check; `/projects` does not exist on bre | copy the current job script (§4); the results are in the workspace (§8) |
| `Error building image` | mini could not unpack the image | check that the `.sif` exists and the free space in the node's `/tmp` |
| `dial tcp` or `cannot find module` in `trajectory.json` | the container cannot download Go modules | as for the OpenAI check: the node needs internet (proxy variables, if set, are passed to the container) |
| `DUE TO TIME LIMIT`, or `TIMEOUT` in `sacct` | 30 minutes were not enough | resubmit with `sbatch -p batch --time=01:00:00 generator/generate_agents_md.slurm ...` (maximum 4 h) |
| `Agent did not produce AGENTS.md` | the agent stopped early (cost cap, error) | check `info.exit_status` and the last messages in `trajectory.json` |
