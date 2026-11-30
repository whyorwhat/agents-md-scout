# Generator on USI bre

How to run the AGENTS.md generator of [GENERATOR.md](README.md) on the USI bre cluster: one instance per job
(§3 to §10), or all the instances with a job array (§12). It follows the course guides in [guides/](../guides/):
[usi-bre.md](../guides/usi-bre.md),
[mini-swe-agent-cluster.md](../guides/mini-swe-agent-cluster.md) and the job template
([run.slurm](../guides/mini-swe-agent-cluster/run.slurm), [eval.sh](../guides/mini-swe-agent-cluster/eval.sh)).
The runner, prompt and model (`openai/gpt-6-luna` through the OpenAI API) are those of the Mac; the agent's commands
run in Apptainer instead of Docker, in the instance's SWE-bench image.

**Status (30 November 2026).** Update this file with what you observe.
- The full run (§12, job 44112, with `COST_LIMIT=0.05` and a Docker Hub account) ran all 134 instances on 30
  November: 132 wrote `AGENTS.md`, for $2.32 in total (median $0.016 per instance; 10 runs cost more than $0.025, up
  to $0.051, so the default cap would have stopped them before they finished). The two without a file,
  `jqlang__jq-2235` and `micropython__micropython-13039`, were stopped by the agent's 30-minute limit
  (`TimeExceeded`) after only 3 and 4 model calls. Their time went to the OpenAI API, not to the repository: calls
  that got no answer were cut by litellm after 600 s and retried, 3 times for jq and 5 for micropython, which also
  got a `520` error page from `api.openai.com` and one request rejected as `invalid_prompt` (OpenAI's policy filter;
  the retry was accepted). 17 other runs lost one or two calls the same way; two of them, `django__django-13121`
  and `valkey-io__valkey-1842`, also reached the limit, but after writing a complete `AGENTS.md`. Job 44132 reran the
  two failed instances as in §10 (the `litellm.Timeout` row): both submitted in under 5 minutes, for $0.025 and
  $0.023, without timeouts, so all 134 instances now have an `AGENTS.md`.
- The gin pilot of the job array (§12, job 43276) and django (job 43277) ran on 28 November: all 9 wrote `AGENTS.md`,
  but none of the 8 gin runs ended with `Submitted`. Two runner problems, both fixed on 29 November as in the solver:
  Apptainer printed a warning before every command's output, which hid the agent's submission, so it submitted 3 to 9
  times until the cost limit or a `RepeatedFormatError` stopped it; and the container's home was a small in-memory
  filesystem, so Go's build cache filled it and every gin `AGENTS.md` put `GOCACHE=/tmp/...` in its commands (§2,
  §10). Rerun them with the current files as in §12, "Rerun after a change".
- `gin-gonic__gin-1805` works: job 31226 wrote `AGENTS.md`. It ran with a `golang:1.12` image pulled by hand; the job
  script now uses the instance's SWE-bench image instead, so that every instance gets its toolchain and dependencies.
- `django__django-14404` works with its SWE-bench image and the report from before the labeling: job 31263 wrote
  `AGENTS.md`. It was run to measure the costs of a large instance: its graph report is the largest, and django is
  the repo with the most files and instances. §11 uses both runs to estimate the full run.
- The two jobs before 31226 failed. Job 30105: `--fakeroot` failed in `golang:1.12`; the runner and the job script no
  longer use it. Job 30115: every agent command failed because Apptainer could not mount the sandbox at `/work`,
  which does not exist in the image; [apptainer_env.py](apptainer_env.py) now creates it. Its final copy
  to `/projects` also failed: `/projects` does not exist on bre.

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

| | Mac ([GENERATOR.md](README.md)) | bre (this file) |
|---|---|---|
| Runner, prompt, model, cost cap | [generate_agents_md.py](generate_agents_md.py), [generate_agents_md.md](generate_agents_md.md), `openai/gpt-6-luna`, a cost cap of $0.025 per run (the runner's default) | the same; the job scripts pass the cap as `COST_LIMIT` (default 0.025), which can raise it |
| Input | `data/labeled_graphs/INSTANCE/GRAPH_REPORT.md` (or another report with `--report`), the repo in `repos/` at `base_commit` | `data/labeled_graphs_cluster/INSTANCE/graphify-out/GRAPH_REPORT.md`, the layout of the cluster labeling output, copied to bre (the job clones the repo). With `unlabeled` (§6), `data/graphs/INSTANCE/GRAPH_REPORT.md` |
| Agent's commands run in | Docker (`--image`) or the host | Apptainer: `--runtime apptainer --image swebench`, the instance's SWE-bench image, downloaded from Docker Hub by each job |
| Started by | `python generator/generate_agents_md.py ...` in a terminal | Slurm batch job [generate_agents_md.slurm](generate_agents_md.slurm) |

The job script is adapted from the course template. It keeps `module load uv/0.12.7`, Python 3.12 in `.venv`, the uv
caches in `/scratch/nca-course/$USER` (`UV_CACHE_DIR`, `UV_PYTHON_INSTALL_DIR`), the setup inside the job,
`MSWEA_SINGULARITY_EXECUTABLE=apptainer`, `LITELLM_SUPPRESS_DEBUG_INFO` and `MINISWEAGENT_LOG_LEVEL=DEBUG`. It differs
in:

| | Course template | This job | Why |
|---|---|---|---|
| GPU, partition | `--partition=gpu`, `--gres=gpu:1`, `module load cuda/13.2`, vLLM serving Qwen | no GPU, submitted to the `batch` partition (CPU nodes) with `sbatch -p batch` (§6) | the model runs at OpenAI, so a GPU would sit idle and the job would wait for the 2 GPU nodes |
| HF cache | `HF_HOME`, `HF_HUB_CACHE`, `HF_DATASETS_CACHE` set | not set | no local model is loaded |
| mini-swe-agent | cloned at `bc85a45` (version 2.2.8), with `uv init` | 2.4.6 from PyPI, pinned by `requirements.txt` | the same version as the Mac runs, so the same `mini.yaml` prompt. The singularity environment is the same in both versions |
| Apptainer flags | mini's default `--contain --cleanenv --fakeroot` | `--contain --cleanenv --workdir DIR --home DIR/home:$HOME`, without `--fakeroot` | on bre `--fakeroot` runs a fakeroot binary inside the container, which fails in old images (job 30105). The agent's commands run as your user, not as root as in Docker. With `--contain` alone the container's `/tmp` and home are a 64 MB in-memory filesystem: `--workdir` and `--home` put them in a folder of the run's temporary directory, on disk (without `--home`, Go's build cache filled the home in job 43276) |
| Image cache (`APPTAINER_CACHEDIR`) | in `/scratch/nca-course/$USER/.apptainer` | in the job's temporary directory on the node, deleted at the end | each instance has its own SWE-bench image (0.2 to 1.2 GB compressed): keeping them would fill the disk quota |
| Cost tracking | `MSWEA_COST_TRACKING=ignore_errors` | default | keeps the runner's `--cost-limit` enforced; litellm knows the price of `gpt-6-luna` |
| What runs | `mini-extra swebench --environment-class singularity` | `generate_agents_md.py --runtime apptainer` | our runner and prompt, on mini's singularity environment |
| Resources | 2 CPUs, 12 GB, 3 h 50 min | 2 CPUs, 8 GB, 1 h | no model in memory |
| Logs | `log-%j.out`, `error-%j.err` | `logs/generator-%j.out`, `logs/generator-%j.err` | one folder for all the runs |
| Outputs | `results/` in the submission folder | copied to `/projects/nca-course/$USER` when that folder exists | as [usi-bre.md](../guides/usi-bre.md) asks; it did not exist on 13 November |

**Images.** The template's `mini-extra swebench` runs each instance in its SWE-bench image; the generator does the
same with `--image swebench`. The image has the repo in `/testbed`, with the toolchain and dependencies that SWE-bench
uses for that instance (for the Python repos, a conda environment called `testbed`). The runner mounts its repo copy
(at `base_commit`, without git history) both at `/work/repo`, where the agent works, and over `/testbed`, so the
installed dependencies use the copy and the image's git history stays hidden.

**Apptainer.** Like the template, the runner uses mini-swe-agent's singularity environment with the `apptainer`
executable. It goes through a small subclass ([apptainer_env.py](apptainer_env.py)) that adds:
- the system variables the prompt of `mini.yaml` needs; the template's `swebench.yaml` does not use them
- the folders `/work` and your home inside the writable sandbox, which Apptainer cannot create itself (job 30115)
- in the Python images, the `testbed` conda environment first on `PATH`. The images activate it only for root, in
  `/root/.bashrc`, which Apptainer does not read; without this, `python` would lack the repo's dependencies
- the line `Sandbox built from IMAGE in ... s, ... on disk` in the log
- Apptainer's own `WARNING:` and `INFO:` lines removed from the start of each command's output. mini recognizes the
  submission only when `COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` is the first line of the output, and on bre every
  output started with `WARNING: Skipping mount /etc/localtime ...` (job 43276). `FATAL` lines are kept

As with Docker, the container sees only the sandbox (`repo/` and `GRAPH_REPORT.md`) at `/work`, and the image's own
files, and has network access. `--cleanenv` keeps the host environment out of the agent's commands, including the
OpenAI key.

Two differences to keep in mind when comparing with a Mac run:
- the prompt's system line comes from the host: `Linux` on bre, `Darwin` on the Mac (where mini also tells the agent
  to use `sed -i ''`)
- on bre the agent has the toolchain of the SWE-bench image; a Mac run without `--image` has the Mac's toolchain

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
mkdir -p generator data/labeled_graphs_cluster data/graphs logs
```

## 4. Copy the files

**Mac terminal** (a new one; set `U` again if needed), from the project root. Each `scp` asks for the password.

```bash
cd ~/Developer/usi_code/agents-md-scout
R="bre.usi.ch:/scratch/nca-course/$U/agents-md-scout"
scp -o User=$U@usi.ch requirements.txt "$R/"
scp -o User=$U@usi.ch generator/generate_agents_md.py generator/generate_agents_md.md generator/apptainer_env.py generator/generate_agents_md.slurm generator/generate_all.slurm generator/summarize_runs.py "$R/generator/"
scp -o User=$U@usi.ch data/selected_issues.csv "$R/data/"
```

Then the report of each instance to run: the labeled one, or the one from before the labeling for an `unlabeled`
test (§6).

```bash
rsync -a -e "ssh -o User=$U@usi.ch" --include='*/' --include='GRAPH_REPORT.md' --exclude='*' data/labeled_graphs_cluster/gin-gonic__gin-1805/ "$R/data/labeled_graphs_cluster/gin-gonic__gin-1805/"
scp -r -o User=$U@usi.ch data/graphs/django__django-14404 "$R/data/graphs/"
```

Each command is one line: if the destination (`"$R/..."`) is missing, `scp` takes the last file as the destination
and fails with `Not a directory`. Not copied: `.env` (it holds other tokens too; §5 creates one with the OpenAI key
only), `.venv` (macOS binaries) and `repos/` (the job clones each repo, with the full history that `git archive`
needs).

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
sbatch -p batch generator/generate_agents_md.slurm django__django-14404 unlabeled
```

The script takes two arguments:
- the instance (default `gin-gonic__gin-1805`), as in `data/selected_issues.csv`
- which report the agent gets: `labeled` (default), from `data/labeled_graphs_cluster/INSTANCE/graphify-out`, or `unlabeled`, from
  `data/graphs/INSTANCE`, to test an instance whose labeling is not done. The labeled report lists all the
  communities with descriptions, the unlabeled one only the larger communities with their node names, so a labeled
  run reads more and costs more than an `unlabeled` test of the same instance

For example `sbatch -p batch generator/generate_agents_md.slurm gin-gonic__gin-1805` for gin with its labeled report.
Expected: `Submitted batch job JOB_ID`. Submit from the workspace: Slurm writes `logs/generator-JOB_ID.out` and
`.err` relative to it, and `logs/` must already exist (§3). If `scontrol` shows that your group or account is not
allowed on `batch`, ask the course staff before submitting.

The first job also does the setup: it creates `.venv` and installs the packages. Each job clones its repo if it is
not in `repos/` yet (django has a long history: a few minutes) and downloads the instance's SWE-bench image into the
node's temporary directory (for django about 1.2 GB compressed).

| Resource | Request | Why |
|---|---|---|
| Partition, GPU | `batch`, no GPU | the model runs at OpenAI, so a CPU node is enough |
| CPUs | 2 | as in the template; enough to compile and run tests |
| RAM | 8 GB | system RAM for mini, the toolchain and the container |
| Time | 1 h | the clone, the image download and the tests add time to the agent's run. Maximum 4 h |
| Disk | the node's temporary directory | the image download and the unpacked sandbox, several GB for the Python images; deleted at the end |

**Costs.** OpenAI is capped at $0.025 per run by `--cost-limit`, set by the job script; to change it, for example
`COST_LIMIT=0.05 sbatch -p batch generator/generate_agents_md.slurm ...`. mini checks the cap before each model
call, so a run can end slightly above it (by one call). If the cap stops the agent before it writes `AGENTS.md`, the
run produces no `AGENTS.md`. Cluster tariffs are unknown (the budget is $15, see
[CLUSTER_LABELING.md](../labeling/CLUSTER_LABELING.md) §5): the time limit caps the runtime, not the dollars. §8 says where to
read each cost of a run; §11 estimates the costs of all 134 instances.

## 7. Follow the job

**Cluster terminal**, from the workspace; replace `JOB_ID`.

```bash
squeue -u "$USER"                                                  # PENDING, RUNNING, or gone when finished
squeue --start -j JOB_ID                                           # the scheduler's estimate, not a guarantee
tail -f logs/generator-JOB_ID.out logs/generator-JOB_ID.err        # Ctrl+C stops following, not the job
sacct -j JOB_ID --format=JobID,State,Elapsed,MaxRSS,ExitCode
scancel JOB_ID                                                     # only to cancel it
```

The `.out` log shows, with the time of each step: the node, the instance, the report and the image, the free space
in the node's temporary directory, the end of the setup, `Sandbox built from ... in ... s, ... on disk`, the mini
banner and the agent's steps (with mini's debug log). It ends with `Wrote .../AGENTS.md`, the line
`Cost $... | ... model calls | tokens ... | time ...` and where the results are.

Check the output of the agent's **first command** in the `.out` log: it is the first command that runs in the
writable sandbox. If it shows `FATAL` or `WARNING` lines from Apptainer instead of the command's output, the
container is broken: cancel the job (`scancel JOB_ID`) and look it up in §10. In a Python repo, also check that the
first `python` command the agent runs works (no `ModuleNotFoundError` for the repo's dependencies). The `.err` log
always shows `Warning: Input is not a terminal (fd=0).`, which is harmless.

What the [job script](generate_agents_md.slurm) does:
1. loads uv, sets the caches and variables as in the template, and creates a private temporary directory on the
   node, deleted at the end (also when the time limit stops the job); the image download cache goes there
2. checks that the instance is in `data/selected_issues.csv` and that its report exists
3. does the setup, skipping each step already done: `.venv`, packages, clone of the repo
4. checks that `.env` has the key and that the OpenAI API is reachable; if not, it stops before any model call
5. runs `generate_agents_md.py INSTANCE --runtime apptainer --image swebench --report REPORT`. mini downloads the
   image and unpacks it into a writable sandbox in the temporary directory (where `apptainer_env.py` makes the changes
   of §2), then runs each command with `apptainer exec --contain --cleanenv` in `/work/repo`, with 600 s per command
   as with Docker. If the image cannot be built, mini stops before any model call
6. copies the output folder to `/projects/nca-course/$USER/agents-md-scout/generated_agents_md/INSTANCE` if
   `/projects/nca-course` exists; otherwise it prints that the results stay in the workspace

## 8. Get the results

The output (`AGENTS.md`, `trajectory.json`, `COMPLETE.json`, as in [GENERATOR.md](README.md) §5) is in the workspace,
in `/scratch/nca-course/$USER/agents-md-scout/data/generated_agents_md/INSTANCE/`. If `/projects/nca-course` exists,
the job also copies it to `/projects/nca-course/$USER/agents-md-scout/generated_agents_md/`. A new run of the same
instance replaces both. `COMPLETE.json` records which report the agent got (`"report"`).

**Mac terminal:** copy it, with the logs of the job, into a separate, git-ignored folder, so the Mac runs are kept.
Set the instance and replace `JOB_ID`.

```bash
cd ~/Developer/usi_code/agents-md-scout
I=django__django-14404
mkdir -p data/generated_agents_md_cluster
scp -r -o User=$U@usi.ch "bre.usi.ch:/scratch/nca-course/$U/agents-md-scout/data/generated_agents_md/$I" data/generated_agents_md_cluster/
scp -o User=$U@usi.ch "bre.usi.ch:/scratch/nca-course/$U/agents-md-scout/logs/generator-JOB_ID.*" "data/generated_agents_md_cluster/$I/"
```

To count the reads of the report, run the command of [GENERATOR.md](README.md) §6 on
`data/generated_agents_md_cluster/INSTANCE/trajectory.json`.

**Where to read the costs of a run:**

| Cost | Where |
|---|---|
| OpenAI dollars, model calls, tokens | `COMPLETE.json` (`cost_usd`, `api_calls`, `prompt_tokens`, `completion_tokens`); also the `Cost $...` line of the `.out` log |
| Total time on the cluster | `sacct -j JOB_ID --format=JobID,Elapsed` (§7) |
| Time of each part | the times printed in the `.out` log: setup and clone, then the sandbox build (`Sandbox built ... in ... s`), then the agent. `duration_s` in `COMPLETE.json` covers the sandbox build and the agent |
| Memory | `MaxRSS` in `sacct` (on some clusters only filled in for the `.batch` step) |
| Disk on the node | the size in the `Sandbox built ...` line, plus the downloaded image; all deleted at the end |
| Disk quota | `du -sh "/scratch/nca-course/$USER"` (§9): the clone in `repos/` stays, the image does not |

## 9. Clean up

Between runs, keep everything: a new run reuses `.venv`, the uv caches and the clones in `repos/`. When the results
are on the Mac and no more runs are planned, free the shared space as the course guides ask. This also deletes the
`.env` with the key. Keep the caches if another project of yours uses them. `.apptainer` and `images/` are left from
earlier jobs, which kept the image in scratch. Deleting `agents-md-scout` also deletes `dockerhub.env` (§12).

**Cluster terminal:**

```bash
cd "/scratch/nca-course/$USER"
rm -rf agents-md-scout .uv-cache .uv-python .apptainer images
rm -rf "/projects/nca-course/$USER/agents-md-scout"   # if it exists, once the results are on the Mac
du -sh "/scratch/nca-course/$USER"
```

## 10. If something fails

| In the log | Probable cause | What to do |
|---|---|---|
| `invalid partition specified`, `Requested node configuration is not available` or `not allowed` | the partition or the resources are not accepted | check `sinfo -s` and `scontrol show partition batch` (§6), then ask the course staff |
| `... is not in data/selected_issues.csv` or `No data/.../GRAPH_REPORT.md` | a typo in the instance, or the files are not on bre | check the name; copy `data/selected_issues.csv` and the report (§4) |
| `The second argument must be labeled or unlabeled` | a typo in the second argument | §6 |
| `No OPENAI_API_KEY in .env` | the key is missing | §5 |
| `OpenAI API not reachable from this node` | the compute node has no internet | ask the course staff (the template installs packages inside the job, so the nodes should have it) |
| an error in `uv pip install` or `git clone` | no internet, or the disk quota is full | check with `du -sh` as in §9, then ask the course staff |
| `Error building image` (in mini's log, before any model call) | mini could not download or unpack the image | check the free space printed at the start of the log (`No space left on device` means the node's temporary directory is too small) and the internet access; ask the course staff with the log |
| `FATAL: exec /.singularity.d/libs/fakeroot failed: a shared library is likely missing in the image` | `--fakeroot` in an old runner (job 30105) | copy the current [generate_agents_md.py](generate_agents_md.py) to bre (§4) |
| `can't create /work destination automatically` and `destination /work doesn't exist in container` as output of every agent command | an old [apptainer_env.py](apptainer_env.py) (job 30115) | copy the current `apptainer_env.py` to bre (§4) |
| other `FATAL` lines from Apptainer as output of the agent's commands (its `WARNING` and `INFO` lines at the start of an output are removed) | the writable sandbox does not work on the node | cancel the job (`scancel JOB_ID`), then ask the course staff with the log |
| `COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` run several times in `trajectory.json`, each output starting with `WARNING: Skipping mount /etc/localtime`, and the run ending with `LimitsExceeded` or `RepeatedFormatError` | an old [apptainer_env.py](apptainer_env.py), which leaves the warning before the submission (job 43276) | copy the current `apptainer_env.py` (§4) and rerun those instances (§12, "Rerun after a change") |
| `no space left on device` in Go commands, or `GOCACHE=/tmp/...` in the commands of `AGENTS.md` | an old [generate_agents_md.py](generate_agents_md.py) without `--home`: the container's home is in memory (job 43276) | copy the current runner (§4) and rerun those instances (§12, "Rerun after a change") |
| `ModuleNotFoundError` for the repo's dependencies, or a Python version different from the repo's, in a Python repo | the `testbed` conda environment is not on `PATH` | check that bre has the current `apptainer_env.py` (§4); otherwise paste the log |
| `Read-only file system` or `Permission denied` in the first commands of `trajectory.json` | the container sandbox is not writable without `--fakeroot` | cancel the job (`scancel JOB_ID`) and ask the course staff |
| `RepeatedFormatError` at the end | the model answered three times in a row without a command, usually because all its commands failed, or because its submission was not recognized (the `COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT` row above) | look at the output of the first and the last commands in the `.out` log |
| `mkdir: cannot create directory '/projects': Permission denied` | an old job script, from before the `/projects` check; `/projects` does not exist on bre | copy the current job script (§4); the results are in the workspace (§8) |
| `dial tcp` or `cannot find module` in `trajectory.json` | the container cannot download dependencies | as for the OpenAI check: the node needs internet (proxy variables, if set, are passed to the container) |
| `429 Too Many Requests` or `toomanyrequests` near `Error building image` | Docker Hub's download limit (§11) | resubmit after a few hours: the instances done are skipped (§12); or set up a Docker Hub account (§12) |
| `Only ... GB free in the node's temporary directory` (job array) | the node has less free space than `MIN_FREE_GB` | look at the `df` line above it; resubmit (another node may have more space) or lower `PARALLEL` and `MIN_FREE_GB` (§12) |
| `No .venv with mini` (job array) | the setup has not been done | run `generate_agents_md.slurm` once (§6), then resubmit |
| `Nothing to run for ...` (job array) | all the instances of that repo are done, or have no report | `Skipped` lines above it say which |
| `DUE TO TIME LIMIT`, or `TIMEOUT` in `sacct` | 1 hour was not enough | resubmit with `sbatch -p batch --time=02:00:00 generator/generate_agents_md.slurm ...` (maximum 4 h) |
| `TimeExceeded` in `RUN.json` after only a few model calls, and `litellm.Timeout ... Read timed out. Timeout passed=600.0` in the instance's log (`logs/generate-all-ARRAY_ID/INSTANCE.log`) | the OpenAI API did not answer: litellm waits 600 s per call and then retries, so a few lost calls use up the agent's 30 minutes (`WALL_TIME_LIMIT`; job 44112) | a resubmission skips runs stopped by the time limit, so move the instance's folder aside (`mv data/generated_agents_md/INSTANCE "$old/"`, with `old` as in §12, "Rerun after a change") and resubmit its repo's array index; if many runs show it, check status.openai.com first |
| `Agent did not produce AGENTS.md` | the agent stopped early (cost cap, time limit, error) | check `exit_status` in `RUN.json` (`LimitsExceeded`: the cost cap) and the last messages in `trajectory.json` |

## 11. Estimate for all 134 instances

A rough guide from two runs. Correct it with the first jobs of the full run.

**The two runs**

| | `gin-gonic__gin-1805` (job 31226) | `django__django-14404` (job 31263) |
|---|---|---|
| Image | `golang:1.12`, already on bre | SWE-bench image, downloaded by the job (1.2 GB compressed) |
| Report | labeled, in the custom format used before the graphify labeling (4 times the size of the unlabeled report) | unlabeled |
| OpenAI | $0.0148: 19 model calls, 546k tokens in, 5k out | $0.0156: 15 model calls, 402k tokens in, 11k out |
| Time | agent 4 min 9 s | job 14 min 25 s: setup and clone about 30 s, image download and sandbox 17 s, agent about 13.7 min |
| Disk on the node | not measured | sandbox 2.9 GB, plus the downloaded image |
| Memory (`MaxRSS`) | not measured | 88 GB, against 8 GB requested. Slurm adds up the memory of all the job's processes, so this is probably an overcount (django's test runner starts many processes); not checked yet |

**OpenAI.** Prices in litellm's table for `gpt-6-luna`: $0.10 per million input tokens, $0.01 per million cached
input tokens, $0.50 per million output tokens. In both runs about 85% of the input tokens were billed at the cached
price (derived from the costs above): each call resends the whole conversation, and the repeated part is cached.

| Case | Per instance | 134 instances |
|---|---|---|
| like the two runs | $0.015 | about $2 |
| every run stops at the cap of the job scripts | $0.025 (plus at most one model call) | about $3.40 (the hard cap) |

A run that needs more than $0.025, for example because the agent reads 10 times as many input tokens ($0.10 to
$0.13 without the cap), is stopped by the cap, possibly before it writes `AGENTS.md`. With `COST_LIMIT=0.05` the hard cap
is about $6.70.

The main unknown is the size of the labeled reports. The labeling now uses graphify's `label` command with
`--min-community-size=0` ([CLUSTER_LABELING.md](../labeling/CLUSTER_LABELING.md)), which adds the thin communities that the
unlabeled report leaves out (django-14404: 1,297 of 1,887). The gin labeled report above is from the earlier custom
format, so it does not tell how much longer the new reports are. Check the billed amount in the OpenAI usage
dashboard: litellm's cost is computed from its own price table.

**Time.** The agent's time depends mostly on the tests it runs: 4 minutes for gin, 14 for django. With 5 to 15
minutes per instance:

| | 134 instances |
|---|---|
| Job time, one after the other | 11 to 34 hours (22 at 10 minutes each) |
| CPU time, 2 CPUs per job | 22 to 67 CPU-hours |
| Elapsed, 4 jobs at a time | 3 to 8.5 hours, plus the time in the queue |
| Elapsed, 8 jobs at a time | 1.5 to 4.5 hours, plus the time in the queue |

A single job cannot run them all, because a job runs for at most 4 hours (§1): §12 runs them as a job array.

**Image downloads.** Each instance has its own SWE-bench image, 0.2 to 1.2 GB compressed. Downloaded whole by each
job, as the job script does now, the 134 images are 89 GB; images of the same repo share most of their layers, so
downloading each layer once would be 31 GB. Bandwidth is not the problem: django's image was downloaded and unpacked
in 17 seconds. The risk is Docker Hub's limit on downloads: 100 per 6 hours per IP address without an account, which
other course users on bre may share, and 200 per 6 hours with a free account. A refused download
(`429 Too Many Requests`) stops the instance with `Error building image`, before any model call. §12 reuses the
layers within each repo and can log in to Docker Hub.

**Disk.**
- Disk quota in scratch: the clones of the 14 repos, 2.6 GB (the size of the same full clones on the Mac); the
  outputs, under 1 MB per instance (the gin trajectory is 0.75 MB), so about 130 MB; `.venv` and the uv caches
- The node's temporary directory, for each running job: the sandbox (2.9 GB for django) and the downloaded image,
  deleted at the end. Jobs running on the same node add up

**Cluster cost.** Cluster tariffs are unknown; the group budget is $15 ([CLUSTER_LABELING.md](../labeling/CLUSTER_LABELING.md)
§5). The full run uses the CPU time above, on the `batch` partition, without a GPU.

## 12. Run all the instances

[generate_all.slurm](generate_all.slurm) runs all the instances that have a report, with the runner and
the image of §2. It ran all 134 instances on 30 November (job 44112, see the status at the top).

| | How |
|---|---|
| Parallel | a job array with one task per repo (14), at most 4 tasks at the same time (`#SBATCH --array=0-13%4`), the repos with the most instances first. Inside a task, 4 instances of the repo at the same time (`PARALLEL`): up to 16 agents at once |
| Image reuse | each task has one Apptainer image cache, shared by the instances of its repo: the layers their images have in common are downloaded once (31 GB in total instead of 89, §11). The task builds one sandbox at a time from it, which takes seconds, while the agents run in parallel |
| Disk | everything of a task on the node is in its temporary directory: the clone, the image cache and the sandboxes. Each sandbox is deleted when its instance ends, everything else when the task ends (also at the time limit). Only the outputs (`data/generated_agents_md/`) and the logs stay in scratch. A clone already in `repos/` from an earlier job is used instead of a new one |
| OpenAI budget | at most $0.025 per instance (`COST_LIMIT`), about $3.40 for all 134 (§11) |
| Time | each agent starts no new step after 30 minutes (`WALL_TIME_LIMIT`), so that the largest task (django, 18 instances, 4 at a time) fits in the 4 hours of a job |
| Reruns | a new submission skips the instances whose last run used the same report and wrote `AGENTS.md`, or was stopped by the cost or time limit (it would stop again and cost as much). It retries the others, such as those whose image download failed and those still running when the task reached its 4 hours (they have no `RUN.json`). It does not look at the prompt or the runner: after changing them, move the outputs aside first ("Rerun after a change", below) |

Each task requests 8 CPUs, 32 GB and 4 hours on `batch`: 2 CPUs and 8 GB per instance, as for one instance. The
memory per instance is not measured (django's `MaxRSS` in §11 is probably an overcount).

**How much in parallel.** More is possible, but the course guide asks groups not to fill the cluster, and the gain
is small: the largest task sets the total time. With 4 tasks at a time the whole run takes about 2 to 3 hours (the 4
largest repos, about 1 to 1.5 hours each, then the others), with 14 at a time about 1 to 1.5 hours; plus the time in
the queue. Both are estimates from the times of §11. To change it: `sbatch --array=0-13%8 ...` for more tasks at a
time, or `PARALLEL=6 sbatch --cpus-per-task=12 --mem=48G ...` for more instances per task.

### Before submitting

1. **Reports.** The instances without a report are skipped. With the labeled reports (the default), each must be in
   `data/labeled_graphs_cluster/INSTANCE/graphify-out/GRAPH_REPORT.md` on bre: the layout that the labeling writes
   on the Mac side (`data/labeled_graphs_cluster/`). With `REPORT=unlabeled`, the reports from before the labeling are
   used, from `data/graphs/INSTANCE/GRAPH_REPORT.md`. **Mac terminal**, to copy only the reports (set `U` and `R` as
   in §4); `graph.json` and the other files are not needed:
   ```bash
   rsync -a -e "ssh -o User=$U@usi.ch" --include='*/' --include='GRAPH_REPORT.md' --exclude='*' data/labeled_graphs_cluster/ "$R/data/labeled_graphs_cluster/"
   rsync -a -e "ssh -o User=$U@usi.ch" --include='*/' --include='GRAPH_REPORT.md' --exclude='*' data/graphs/ "$R/data/graphs/"
   ```
   The second line is only needed for `REPORT=unlabeled`. The agent gets only this report and the repo.
2. **Files and setup.** Copy the current files (§4). The array does not install anything: tasks starting together
   must not write to `.venv` at the same time. A run of `generate_agents_md.slurm` (§6) does the setup; the earlier
   runs already did it.
3. **Space on the nodes.** Each task needs about 25 GB in the node's temporary directory (django: its image cache
   and 4 sandboxes of 3 GB), and stops at the start if there is less (`MIN_FREE_GB`). The second line of an earlier
   log shows the free space and the type of that directory on a node: `sed -n 2p logs/generator-31263.out`. If the
   type is `tmpfs`, the directory is in memory and the sandboxes would use the job's RAM: ask the course staff
   before submitting.
4. **Docker Hub account (recommended).** The 134 image downloads exceed Docker Hub's 100 per 6 hours for
   downloads without an account, a limit other course users on bre may share. A free account allows 200. Create an
   account on hub.docker.com and an access token with read-only permission (Account settings, Personal access
   tokens). Then, **cluster terminal** (nothing appears while you paste the token):
   ```bash
   cd "/scratch/nca-course/$USER/agents-md-scout"
   read -r -p "Docker Hub username: " u; read -rs -p "Docker Hub access token: " t; echo
   (umask 077; printf 'APPTAINER_DOCKER_USERNAME=%s\nAPPTAINER_DOCKER_PASSWORD=%s\n' "$u" "$t" > dockerhub.env); unset u t
   ```
   The tasks load `dockerhub.env` if it exists. Apptainer uses it only to download the images; `--cleanenv` keeps it
   out of the agent's commands. Without it, the instances whose download is refused fail before any model call:
   resubmit them some hours later.
5. **Your group.** No job of your teammates queued or running (§1, §6).

### Submit

**Cluster terminal.** First a pilot with one repo, then the rest. The array index of each repo:

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
awk -F, 'NR > 1 {print $2}' data/selected_issues.csv | sort | uniq -c | sort -k1,1nr -k2,2 | awk '{print NR-1, $2, $1}'
```

On 14 November: 0 django (18 instances), 1 sympy (17), 2 sphinx (15), 3 caddy (14), 4 redis (12), 5 fmt (11), 6 jq
(9), 7 gin (8), 8 prometheus (8), 9 hugo (7), 10 terraform (5), 11 micropython (5), 12 valkey (4), 13 json (1).

```bash
sbatch --array=7 generator/generate_all.slurm                         # pilot: gin, 8 instances, small images
sbatch generator/generate_all.slurm                                   # all the repos; the pilot's instances are skipped
REPORT=unlabeled sbatch generator/generate_all.slurm                  # or: with the reports from before the labeling
```

The earlier gin run (job 31226) used the old report path, so it is not skipped: the labeled pilot reruns it with the new
report. A labeled pilot needs the reports of step 1 on bre; it costs about $0.12.

Expected: `Submitted batch job ARRAY_ID`. `--array=...` on the command line replaces the one in the script; without
a `%` it runs all the listed tasks at once.

### Follow

**Cluster terminal**, from the workspace; replace `ARRAY_ID`.

```bash
squeue -u "$USER"                                    # one line per task: ARRAY_ID_INDEX, or ARRAY_ID_[...] waiting
tail -f logs/generate-all-ARRAY_ID_0.out             # the log of task 0 (django); Ctrl+C stops following
ls logs/generate-all-ARRAY_ID/                       # one log per instance: the mini output, as in §7
python3 generator/summarize_runs.py                  # status and cost of every run so far, and the total
sacct -j ARRAY_ID --format=JobID,State,Elapsed,MaxRSS
scancel ARRAY_ID                                     # cancels all the tasks; scancel ARRAY_ID_7 only task 7
```

A task's log shows the node, the repo and the settings, the free space, the skipped instances, then a `Start` and
an `End` line per instance (the `End` line ends with the instance's cost line), the summary of the repo's runs and
where the results are. `summarize_runs.py` only reads files, so it can run on the login node; it counts every run,
also those that did not write `AGENTS.md`.

### Results

The outputs are in `data/generated_agents_md/INSTANCE/` in the workspace, as in §8, with `RUN.json` for every run.
**Mac terminal**, to copy all of them and the logs (set `U` as in §3):

```bash
cd ~/Developer/usi_code/agents-md-scout
rsync -a -e "ssh -o User=$U@usi.ch" "bre.usi.ch:/scratch/nca-course/$U/agents-md-scout/data/generated_agents_md/" data/generated_agents_md_cluster/
rsync -a -e "ssh -o User=$U@usi.ch" "bre.usi.ch:/scratch/nca-course/$U/agents-md-scout/logs/" data/generated_agents_md_cluster/logs/
```

### Rerun after a change

After a change of the prompt or the runner, the instances already done would be skipped. **Cluster terminal**, to
move their outputs into a dated folder (here the gin pilot; use `data/generated_agents_md/*` for all):

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
old="data/generated_agents_md_$(date +%Y%m%d-%H%M)"; mkdir -p "$old"
mv data/generated_agents_md/gin-gonic__gin-* "$old/"
```

Then copy the current files from the Mac (§4) and submit as above, for example `sbatch --array=7
generator/generate_all.slurm`. A single instance with [generate_agents_md.slurm](generate_agents_md.slurm) (§6) is
never skipped, so django needs no move: `sbatch -p batch generator/generate_agents_md.slurm django__django-14404
unlabeled`. On the Mac, keep the earlier results apart before copying the new ones, for example by renaming
`data/generated_agents_md_cluster/` to `data/generated_agents_md_cluster_DATE/`.

Then clean up as in §9.
