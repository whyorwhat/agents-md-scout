# Solver on USI bre

How to run the solver of [SOLVER.md](README.md) on the USI bre cluster, without an instruction file, with the
experiment's model: **Qwen3.6-27B** ([IDEA.md](../docs/IDEA.md)) served by vLLM on the job's GPU, set up as in the course
template ([run.slurm](../guides/mini-swe-agent-cluster/run.slurm), [eval.sh](../guides/mini-swe-agent-cluster/eval.sh)),
which uses Qwen3.8-27B. The
course rules of [GENERATOR_CLUSTER.md](../generator/GENERATOR_CLUSTER.md) §1 apply: ssh and scp/rsync only, work in
`/scratch/nca-course/$USER`, one person of the group on the cluster at a time, at most 4 hours per job, models only
from `/models`, clean up at the end.

**Status (16 November 2026).** The gold-patch check (§4) is complete on bre: **134 of 134 resolved**, after two fixes
of the setup (§4, *What the check found*). The agent has
not run on bre yet (pilot, §5). On 16 November `/models/hub` on
bre had `models--Qwen--Qwen3.6-27B` (and `Qwen3.8-27B`, `Qwen3-VL-235B-A22B-Instruct-FP8`,
`perplexity-ai/pplx-decider-v1.3`). Update this file with what you observe.

## 1. What changes compared with the Mac and the course template

| | Course template | This setup | Why |
|---|---|---|---|
| Model | Qwen3.8-27B from `/models` | **Qwen3.6-27B** from `/models` (`MODEL=...` to change it) | the model of [IDEA.md](../docs/IDEA.md). It must be in `/models/hub` (§2) |
| vLLM | `--max-model-len 32768 --max-num-seqs 16`, qwen3 reasoning and tool-call parsers | the same | the course's settings; Qwen3.6 uses the same parsers |
| Agent | `mini-extra swebench -c swebench.yaml`, mini 2.2.8 from git, temperature 1.0, reasoning `medium`, 75 steps | [solve_issues.py](solve_issues.py) with the same prompt and settings, mini 2.4.6 from PyPI | the experiment's issues and repetitions, Apptainer without `--fakeroot`, the fixes of [SOLVER.md](README.md) §4. 2.4.6 is the version the generator uses |
| Issues | `--subset verified --slice 0:10` | the 134 of `selected_issues.csv`, from `data/swebench_instances.jsonl` | no dataset download in the job |
| Evaluation | none | each patch right after its run ([evaluate.py](evaluate.py)) | SWE-bench's harness needs Docker |
| vLLM port | 8200 | derived from the job id, checked free | another job on the node could use 8200 |
| Python environments | one `.venv` with mini and vLLM | `.venv-solver` (mini, swebench) and a vLLM environment (`.venv-vllm`) | vLLM's pinned packages and swebench's never conflict; and no clash with the generator's `.venv` |
| Images | downloaded by each sandbox build, cached in `/scratch` | one `.sif` per issue in the node's temporary directory, used by all its runs and evaluations, deleted after them | Docker Hub limits downloads (§9); the cache would fill the disk quota |
| Resources | 2 CPUs, 12 GB, 1 GPU, 3 h 50 min | 8 CPUs, 64 GB, 1 GPU, 3 h 50 min | 4 agents at a time, each running tests |
| Logs | `log-%j.out` | `logs/solver-%j.out`, `.err`, and `logs/vllm-solver-%j.out` | as the other jobs of the project |

**Apptainer.** As in the generator: a writable sandbox per run, `--contain --cleanenv --workdir`, no `--fakeroot`
(it fails on bre in old images), so **the agent's commands and the tests run as your user, not as root** as in
Docker. A test that needs root, or expects to be refused something that root may do, can then behave differently:
the gold-patch check of §4 finds such issues. For the Python images, `apptainer_env.py` puts the `testbed` conda
environment first on `PATH`.

## 2. Connect and create the workspace
The same workspace as the generator. **Mac terminal**, on the USI wifi or the VPN:

```bash
U=your-usi-username
ssh -o User=$U@usi.ch bre.usi.ch
```

**Cluster terminal:**

```bash
mkdir -p "/scratch/nca-course/$USER/agents-md-scout"
cd "/scratch/nca-course/$USER/agents-md-scout"
chmod 700 .
mkdir -p solver generator data logs
ls /models/hub | grep -i qwen     # expected: models--Qwen--Qwen3.6-27B among them
```

If `models--Qwen--Qwen3.6-27B` is not listed, ask the course staff to add `Qwen/Qwen3.6-27B` (the course guide asks
groups to tell them the models they need) before submitting the jobs of §5 and §6; the gold-patch check of §4 does
not need it.

## 3. Copy the files
**Mac terminal**, from the project root (each command is one line; each asks for the password):

```bash
cd ~/Developer/usi_code/agents-md-scout
R="bre.usi.ch:/scratch/nca-course/$U/agents-md-scout"
scp -o User=$U@usi.ch requirements.txt "$R/"
scp -o User=$U@usi.ch solver/*.py solver/*.slurm solver/cluster_setup.sh "$R/solver/"
scp -o User=$U@usi.ch generator/apptainer_env.py "$R/generator/"
scp -o User=$U@usi.ch data/selected_issues.csv data/swebench_instances.jsonl "$R/data/"
```

No key is needed: the model runs on the job's GPU. The jobs load `dockerhub.env` if it exists
([GENERATOR_CLUSTER.md](../generator/GENERATOR_CLUSTER.md) §12, step 4), which raises Docker Hub's download limit (§9).

## 4. Check the evaluation with the gold patches
**What it is.** Each issue comes with the tests of the pull request that fixed it: the `FAIL_TO_PASS` tests fail on
the original code and pass once the issue is fixed, the `PASS_TO_PASS` tests passed before and must keep passing. An
issue is solved when all of them pass ([SOLVER.md](README.md) §5). This check applies the real fix of each issue
(its *gold patch*, from the dataset) and runs those tests, with no model and no agent. The real fix is correct, so
every issue should come out resolved: one that does not shows a problem of the setup on bre, which would also make
the agent's patches fail. Only once all of them pass does a failed agent patch mean that the agent did not solve the
issue.

First, on a CPU node and without the model: the gold patch of every issue should be resolved. This checks the
images, Apptainer and the grading on bre before any agent run. **Cluster terminal**, from the workspace; check first
that no job of your group is queued or running:

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
squeue -u "$USER"                                               # expected: no jobs (also check your teammates')
sbatch solver/evaluate_cluster.slurm --gold --instances gin-gonic__gin-1805 django__django-14404   # 2 issues first
sbatch solver/evaluate_cluster.slurm --gold                     # then all 134 (the 2 above are skipped)
```

The first job also creates `.venv-solver` (a few minutes). Each issue's line in `logs/solver-eval-JOB_ID.out` says
`resolved` or `NOT resolved`, and the last line counts them; `python solver/summarize.py` shows the same at any time.
For an issue that is not resolved, look at its `data/solver_runs/gold/INSTANCE/EVAL.json` (`apply_output`,
`tests_status`) and `test_output.txt`: a test that fails only here (for example because it does not run as root)
makes the issue unsolvable on bre for any agent. Decide with the course staff whether to fix the environment or to
leave the issue out of the analysis, and write it down here.

134 image downloads: without a Docker Hub account they exceed the 100 per 6 hours, so the last ones fail with
`429 Too Many Requests` (§11); resubmit the same command a few hours later, the issues done are skipped. A rerun
skips every issue with an `EVAL.json`, resolved or not; to evaluate one again (after a fix), add `--redo` and
`--instances ID ...`.

**What the check found (16 November).** Two problems of the setup on bre, both fixed in the solver's code; they
affected the agent's runs as well as the evaluations:

| Job | Result | Cause | Fix |
|---|---|---|---|
| 34047 | gin-gonic__gin-1805 not resolved: all its tests passed, but the test command exited with 1 | Go could not write its build cache (`no space left on device`): in Apptainer, `$HOME` was a small in-memory folder | each container gets a home folder on the node's disk (`--home`, in [common.py](common.py)); resolved in job 34056 |
| 34057 | 129 of 131 resolved; redis__redis-10095 and redis__redis-11279 not resolved | `couldn't open socket: address already in use`: the test suites of redis and valkey always use port 21079, and Apptainer's containers share the node's network (Docker's do not), so two redis evaluations at the same time collide | the evaluations of redis and valkey issues take turns, and the solver interleaves the issues across repos so that two redis or valkey agents rarely run at the same time ([evaluate.py](evaluate.py), [solve_issues.py](solve_issues.py)) |
| 34057 | valkey-io__valkey-790, -928 and -1842 not evaluated | the image download was refused (probably Docker Hub's limit, §9) | retried |

The 5 issues of the last two rows were redone with
`sbatch solver/evaluate_cluster.slurm --gold --redo --instances redis__redis-10095 redis__redis-11279 valkey-io__valkey-790 valkey-io__valkey-928 valkey-io__valkey-1842`:
after it, all **134 of 134 resolved**, both redis issues included. The evaluation on bre is checked for every issue.

One limit remains: two redis or valkey **agents** running at the same time can still collide when both run the test
suite (the interleaving makes it rare, mostly towards the end of a full run). The agent then sees `address already
in use` and may retry; it is the same in both conditions.

## 5. Pilot: one issue with the model
**Cluster terminal:**

```bash
sbatch solver/solve_cluster.slurm --instances gin-gonic__gin-1805
```

The job creates the vLLM environment (`.venv-vllm`) on its first run. If the labeling's `.venv-labeling` (with
vllm 0.32.0) is still there, reuse it to save the disk quota of a second copy:
`VLLM_VENV=.venv-labeling sbatch solver/solve_cluster.slurm ...`.

In `logs/solver-JOB_ID.out` (§7), in order: the node and the free space, `Setup done`, the GPU, `vLLM ready`, the
runner's settings, `Pulled ... into ....sif`, `Sandbox built from ...`, `Start` and `End` lines, the summary table.
Then check in `data/solver_runs/Qwen3.6-27B/no_agents_md/run_1/gin-gonic__gin-1805/`:
- `trajectory.json`: the outputs of the first commands are the commands' own output, without `FATAL` or `WARNING`
  lines from Apptainer, and the model's answers contain bash tool calls
- `RUN.json`: `exit_status`, `steps`, `prompt_tokens`, `duration_s`; `bash_env` is `false` for this Go issue (SOLVER.md §4)
- `EVAL.json`: `resolved`

**Context length.** The course template serves 32,768 tokens of context. On the Mac (`qwen3.5:4b`, 75 steps), the
conversation reached 25,600 tokens on django and 43,000 on gin, passing 32k around step 45: on bre such a run ends
with `ContextWindowExceededError` before the 75 steps. After the pilot and the trial (§6), look at the exit statuses
printed by `summarize.py`: if many runs end that way, the context, not the step limit, is what stops them. A longer
context is possible (`MAX_MODEL_LEN=65536 sbatch ...`; Qwen3.6-27B supports much more): whether it fits next to the
weights on the GPU shows at the start of the vLLM log, and long contexts slow the server when many runs are long.
Decide it before the full run and keep it the same in both conditions.

## 6. Runs
**Cluster terminal**, examples (the arguments go to `solve_issues.py`, see [SOLVER.md](README.md) §3):

```bash
sbatch solver/solve_cluster.slurm --language Go --runs 1 2 3                  # one language, 3 runs each
sbatch solver/solve_cluster.slurm --instances ID1 ID2 ... --runs 1 2 3        # e.g. the trial of IDEA.md
sbatch solver/solve_cluster.slurm --runs 1 2 3                                # all 134 issues, 3 runs each (402 runs)
```

A job runs 4 agents at a time (`WORKERS`), sharing the model server. It does not start new runs after 2.5 hours
(`START_DEADLINE=9000` s), so that most runs going on can end within the 3 h 50 min; the runs stopped by the time
limit are lost and **retried by the next submission** of the same command, which skips the runs that ended. So:
submit, wait for the job to end (§7), submit again, until `summarize.py` shows no run left. Only one job at a time:
they would write the same folders.

| Setting | Default | |
|---|---|---|
| `WORKERS` | 4 | agent runs at the same time; with more, also raise the CPUs and memory (`sbatch --cpus-per-task=12 --mem=96G`) |
| `START_DEADLINE` | 9000 | seconds after which no new run starts |
| `MAX_MODEL_LEN` | 32768 | context length served (§5) |
| `VLLM_VENV` | `.venv-vllm` | vLLM environment (§5) |
| `VLLM_ARGS` | none | more flags for `vllm serve`, e.g. `"--gpu-memory-utilization 0.75 --enforce-eager"` as the labeling job used |
| `MIN_FREE_GB` | 40 | free space needed in the node's temporary directory |

For example `WORKERS=6 MAX_MODEL_LEN=65536 sbatch --cpus-per-task=12 --mem=96G solver/solve_cluster.slurm --runs 1 2 3`.

## 7. Follow the job
**Cluster terminal**, from the workspace; replace `JOB_ID`.

```bash
squeue -u "$USER"
tail -f logs/solver-JOB_ID.out                 # Ctrl+C stops following, not the job
tail -n 30 logs/vllm-solver-JOB_ID.out         # the model server
python solver/summarize.py                     # results so far (reads files only: fine on the login node)
sacct -j JOB_ID --format=JobID,State,Elapsed,MaxRSS,ExitCode
scancel JOB_ID
```

`Failed ...` lines name runs that hit an error before or outside the agent (image download, sandbox, model server):
they are retried by the next submission. The `.err` log holds mini's own messages.

## 8. Get the results
**Mac terminal**: into a separate, git-ignored folder, so that the Mac runs are kept apart.

```bash
cd ~/Developer/usi_code/agents-md-scout
rsync -a -e "ssh -o User=$U@usi.ch" "bre.usi.ch:/scratch/nca-course/$U/agents-md-scout/data/solver_runs/" data/solver_runs_cluster/
rsync -a -e "ssh -o User=$U@usi.ch" --include='solver*' --include='vllm-solver*' --exclude='*' "bre.usi.ch:/scratch/nca-course/$U/agents-md-scout/logs/" data/solver_runs_cluster/logs/
```

`data/solver_runs_cluster/summary.csv` holds one row per run. The jobs also copy `data/solver_runs` to
`/projects/nca-course/$USER/agents-md-scout/` when that folder exists.

## 9. Estimates
To be corrected with the pilot and the first jobs.

- **Time.** Unknown until the pilot: it depends on the model's speed with several runs at a time, and on the tests
  each run starts. Total job time is about runs × minutes per run / `WORKERS`: for 402 runs at 10 minutes each with
  4 at a time, about 17 hours, so 5 jobs of 3 h 50 min, plus vLLM's start (a few minutes per job) and the
  evaluations (seconds to minutes per run).
- **Image downloads.** One per issue per job, whatever the number of runs: 134 for a full pass, plus the issues
  retried in a later job, and 134 for the gold check. Docker Hub allows 100 per 6 hours per IP address without an
  account (shared with the other users of bre), 200 with a free account (`dockerhub.env`).
- **Disk on the node.** Per run going on: the sandbox (up to about 3 GB for the Python images), plus one for the
  evaluation, plus the `.sif` of the issue (0.2 to 1.2 GB). With 4 workers, about 30 GB at most; all deleted at the end.
- **Disk quota in scratch.** `.venv-solver` (small), the vLLM environment (several GB, or none with
  `VLLM_VENV=.venv-labeling`), and the outputs: about 1 MB per run (the trajectory), so about 0.5 GB for 402 runs.

## 10. Clean up
When the results are on the Mac and no more runs are planned:

```bash
cd "/scratch/nca-course/$USER/agents-md-scout"
rm -rf .venv-solver .venv-vllm data/solver_runs logs/solver-* logs/vllm-solver-*
du -sh "/scratch/nca-course/$USER"
```

For the rest of the workspace (caches, generator files) see [GENERATOR_CLUSTER.md](../generator/GENERATOR_CLUSTER.md) §9.

## 11. If something fails

| In the log | Probable cause | What to do |
|---|---|---|
| `No data/... : copy it from the Mac` | a file of §3 is missing | copy it (§3) |
| `Only ... GB free in the node's temporary directory` | the node has little local disk | resubmit, or lower `WORKERS` and `MIN_FREE_GB` |
| `Qwen/Qwen3.6-27B is not in /models/hub` | the model was not added yet | ask the course staff (§2); the message lists the Qwen models that are there |
| `vLLM did not start` with `CUDA out of memory` | the GPU is shared, or the context is too long | `VLLM_ARGS="--gpu-memory-utilization 0.75 --enforce-eager"` (the labeling job's), or a lower `MAX_MODEL_LEN` |
| `Stopped: the container could see the project folder` | bre's Apptainer configuration mounts `/scratch` (or another parent of the workspace) into every container, so the agent could read the gold patches and the repo history | do not run until fixed: ask the course staff how to run Apptainer without that mount. The generator's containers would see the same, so its runs need the same check |
| `Failed ... apptainer ... pull ... failed` with `429` or `toomanyrequests` | Docker Hub's download limit (§9) | resubmit some hours later, or set up `dockerhub.env` |
| `FATAL` or `WARNING` from Apptainer in the outputs of the commands in `trajectory.json` | the sandbox does not work on that node | cancel, and see [GENERATOR_CLUSTER.md](../generator/GENERATOR_CLUSTER.md) §10 for the cases already met |
| many `ContextWindowExceededError` in the exit statuses | the served context is too short for the runs | §5 |
| `... (not final: retried by the next invocation)` with `APIConnectionError` or similar | the model server stopped or did not answer | check `logs/vllm-solver-JOB_ID.out` |
| `DUE TO TIME LIMIT` or `TIMEOUT` in `sacct` | expected for a long run | resubmit the same command (§6) |
| gold patches `NOT resolved` | the environment on bre differs from SWE-bench's Docker (often: not root) | §4 |
| `no space left on device` under `/home/...` in `test_output.txt` or `trajectory.json` | an old `common.py`, from before containers got a home folder on disk | copy the current `solver/common.py` (§3) and redo with `--redo` |
| `couldn't open socket: address already in use` in a redis or valkey `test_output.txt` | an old `evaluate.py`, from before redis and valkey evaluations took turns | copy the current `solver/evaluate.py` and `solver/solve_issues.py` (§3) and redo with `--redo` |
