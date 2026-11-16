# Solver
Everything about the solver, the coding agent that tries to solve the issues (mini-swe-agent, bash only, with the model chosen in [IDEA.md](IDEA.md)). For the generator of the instruction files, see [GENERATOR.md](GENERATOR.md). This file covers the runs on the Mac; the experiment's runs are on the USI bre cluster, see [SOLVER_CLUSTER.md](SOLVER_CLUSTER.md).

**Status (16 November 2026).** Only the condition without an instruction file is implemented (folder `no_agents_md`). Tested on the Mac with Docker on `gin-gonic__gin-1805` and `django__django-14404`: the gold patches resolve both, a scripted agent that applies the fix is resolved and one that submits an unrelated edit is not, and a real model (`qwen3.5:4b` in Ollama) runs until the step limit. Not run on bre yet.

## The instruction file matches the issue's commit
We generate **one AGENTS.md per issue**, on the issue's own `base_commit`. So the paths and commands in the file were checked on the same code the agent starts from, and the prompt does not need to warn that the file may be out of date.

## 1. What it does
For each issue of [selected_issues.csv](../data/selected_issues.csv), the agent gets the issue text and the repo at `base_commit`, works with bash, and submits a patch. The patch is then evaluated with the issue's tests, as SWE-bench does.

| | |
|---|---|
| Agent | mini-swe-agent 2.4.6, bash only, with the prompt and settings of its SWE-bench config `swebench.yaml` |
| Model | experiment: Qwen3.8-27B served by vLLM on bre (the course template's model). On the Mac: any model, to test the setup |
| Limits | 75 steps (model calls) per run, as the course template; 60 s per command (`swebench.yaml`); a cost cap for models with a price |
| Issues | the 134 of `selected_issues.csv`, read from [swebench_instances.jsonl](../data/swebench_instances.jsonl) |
| Where the commands run | the issue's SWE-bench image: Docker on the Mac, Apptainer on bre |
| Runner | [solver/solve_issues.py](../solver/solve_issues.py); evaluation [solver/evaluate.py](../solver/evaluate.py); summary [solver/summarize.py](../solver/summarize.py) |
| Output | `data/solver_runs/MODEL/no_agents_md/run_K/INSTANCE/` (not tracked by git) |

## 2. Setup
1. Install the dependencies: `pip install -r requirements.txt` (now includes `swebench`, used to grade the tests).
2. Start Docker Desktop. The SWE-bench images exist for x86_64 only: on an ARM Mac, Docker runs them emulated, which is slower but works.
3. Disk: each issue has its own image, 0.2 to 1.2 GB compressed (more once unpacked), and Docker keeps the images it pulls. All 134 would need about 90 GB, so on the Mac run only a few issues and remove their images afterwards (`docker image ls 'swebench/*'`, then `docker image rm IMAGE`).
4. The issues are read from `data/swebench_instances.jsonl`, the dataset rows of the 134 issues (2 MB, tracked by git, with the dataset revision in each row). The runs never download the dataset. To rebuild it, for example after a change of `selected_issues.csv`: `python solver/export_instances.py`.

## 3. How to run
```bash
source .venv/bin/activate
python solver/evaluate.py --gold --instances gin-gonic__gin-1805     # check the evaluation: expected "resolved"
```

With a local model in Ollama (free; the model must support tool calls). `hosted_vllm/` is the litellm provider used on bre, and Ollama has the same OpenAI-compatible API, so this tests the same path:
```bash
MSWEA_COST_TRACKING=ignore_errors python solver/solve_issues.py --model hosted_vllm/qwen3.5:4b \
    --api-base http://localhost:11434/v1 -c model.model_kwargs.drop_params=false \
    --instances gin-gonic__gin-1805 --step-limit 15
```
`MSWEA_COST_TRACKING=ignore_errors` is needed for models without a price (local ones): without it mini stops at the first call. With a paid API model, keep the cost cap low, for example `--model openai/gpt-6-luna --cost-limit 0.2` (the key comes from mini's global config, `mini-extra config set OPENAI_API_KEY ...`, or from the environment; unlike the generator, the solver does not read the project `.env`).

The log prints a `Start` and an `End` line per run; the `End` line gives the exit status, the steps, the size of the patch, the time and whether it was resolved.

| Option | Default | |
|---|---|---|
| `--instances`, `--language`, `--repo` | all 134 | which issues, e.g. `--language Go`, `--repo gin-gonic/gin` |
| `--runs` | `1` | run numbers, e.g. `--runs 1 2 3` for the 3 repetitions; each goes to its own `run_K` folder |
| `--model` | (required) | litellm model name; the provider prefix is required (`openai/`, `hosted_vllm/`, `ollama_chat/`, ...) |
| `--api-base` | none | URL of an OpenAI-compatible server (vLLM, Ollama) |
| `--temperature`, `--reasoning-effort` | the model's | bre uses the template's 1.0 and `medium` |
| `-c KEY=VALUE` or `-c FILE.yaml` | | any other mini setting, merged last, as with `mini -c` |
| `--step-limit` | `75` | model calls per run |
| `--cost-limit` | `0.5` | dollars per run (0: no cap). A local model costs 0 |
| `--command-timeout` | `60` | seconds per agent command (`swebench.yaml`) |
| `--runtime` | `docker` | `apptainer` on bre |
| `--workers` | `1` | runs at the same time |
| `--start-deadline` | `0` (none) | seconds after which no new run starts (used by the Slurm job) |
| `--no-evaluate` | evaluate | skip the evaluation; `evaluate.py` can do it later |
| `--eval-timeout` | `1800` | seconds for the tests of one patch (the official harness's default) |
| `--output` | `data/solver_runs` | root of the outputs |
| `--redo` | off | also repeat the runs that ended |

A new invocation **skips the runs that ended** (their `RUN.json` has `"final": true`) and retries the others, so it can be run again after an interruption.

## 4. How it works
It is mini's SWE-bench setup (`mini-extra swebench`, used by the course template): the prompt of `swebench.yaml`, the issue's `problem_statement` as the task, the repo at `base_commit` in `/testbed` of the issue's SWE-bench image (with git, so that the agent can make its patch with `git diff`), and the submission with `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT && cat patch.txt`. The runner adds:

- **The issues and the repetitions** of the experiment, from `swebench_instances.jsonl`, with one folder per run.
- **A fix for the Go and C/C++ images.** `swebench.yaml` sources `/root/.bashrc` before each command (`BASH_ENV`), which activates the `testbed` conda environment of the Python images. In the Multilingual images that file activates a conda that is not installed: its error line comes first in the output of every command, so mini never recognizes the submission and every run would end at the step limit with no patch. The runner drops `BASH_ENV` when a bare `true` prints something (`"bash_env": false` in `RUN.json`). The Go and C toolchains are on `PATH` in those images anyway.
- **Apptainer** for bre, through the generator's [apptainer_env.py](../generator/apptainer_env.py) (see [SOLVER_CLUSTER.md](SOLVER_CLUSTER.md)).
- **One image download per issue and process**, shared by all its runs and evaluations.
- **Isolation check.** Before the agent starts, the runner checks that the container cannot see this project folder, which holds the gold patches, the tests and the repo clones with their later history. Docker mounts nothing; Apptainer mounts what the cluster's configuration lists. If the folder is visible, the runner stops.
- **Which runs count.** A run is *final* when it ended by itself: `Submitted`, `LimitsExceeded` (step or cost limit), `TimeExceeded`, `RepeatedFormatError` (three answers in a row without a command) or `ContextWindowExceededError` (the conversation no longer fits the model's context). Other exit statuses (errors of the model server, the container or the runner) are not final and are retried.
- **The evaluation** of each final run's patch right after it (§5).

On Docker the agent's commands run as root; on Apptainer as your user (see [SOLVER_CLUSTER.md](SOLVER_CLUSTER.md) §1). All the experiment's runs are on bre, so the two conditions are run the same way.

## 5. Evaluation
[evaluate.py](../solver/evaluate.py) does what SWE-bench's harness does (`run_instance` in `swebench.harness.run_evaluation`), with Docker or Apptainer (the official harness needs Docker, which bre does not have):
1. a fresh container of the issue's image
2. the patch applied with the harness's commands, in order: `git apply --verbose`, `--3way`, `--reject`, then `patch --fuzz=5`. An empty or unappliable patch is not resolved and the tests are not run
3. the issue's eval script from the dataset: it applies the test patch and runs the tests, with 1800 s at most
4. grading with SWE-bench's own code (`swebench.harness.grading`): resolved when all `FAIL_TO_PASS` and `PASS_TO_PASS` tests pass. A timeout is not resolved

To (re)evaluate saved runs, or the gold patches:
```bash
python solver/evaluate.py data/solver_runs/MODEL/no_agents_md/run_1   # the runs of that folder without EVAL.json
python solver/evaluate.py --gold --language Go                         # gold patches, into data/solver_runs/gold
```
The **gold patches** should all be resolved: one that is not points to a problem of the environment (for example a test that behaves differently without root), not of the agent. Check them where the experiment runs, on bre ([SOLVER_CLUSTER.md](SOLVER_CLUSTER.md) §4).

To cross-check with the official harness on the Mac, `preds.json` has the format it reads: `swebench eval verified -p data/solver_runs/MODEL/no_agents_md/run_1/preds.json --run-id check` (for the Python issues; the arguments of `swebench eval` are in the SWE-bench README).

## 6. Outputs
```
data/solver_runs/
├── MODEL/no_agents_md/run_K/        MODEL: the last part of --model, e.g. Qwen3.8-27B
│   ├── preds.json                   the patches of the final runs, in SWE-bench's format
│   └── INSTANCE/
│       ├── trajectory.json          mini's log of the run: every message, command and output (saved after each step)
│       ├── patch.diff               the submitted patch (empty if none)
│       ├── RUN.json                 summary of the run
│       ├── EVAL.json                result of the evaluation, with the status of each test
│       └── test_output.txt          output of the eval script
├── gold/INSTANCE/EVAL.json          evaluations of the gold patches
└── summary.csv                      one row per run, written by summarize.py
```

`RUN.json`: `exit_status`, `final`, `submitted`, `patch_lines`, `steps` (model calls), `prompt_tokens` and `completion_tokens` (summed over the calls), `cost_usd` (0 for a local model), `duration_s` (the agent, without the image download and the evaluation), the limits, and `bash_env` (§4). `EVAL.json`: `resolved`, `patch_exists`, `patch_successfully_applied`, `timed_out`, `tests_status` (which `FAIL_TO_PASS` and `PASS_TO_PASS` tests passed), `eval_duration_s`.

The files of a run are replaced when the run is repeated (a non-final run, or with `--redo`).

## 7. Results
```bash
python solver/summarize.py
```
One line per model, condition and language: final runs, runs still to retry, evaluated, resolved (and their share of the evaluated), and means of steps, input tokens, cost and minutes; then the exit statuses of each group and the gold-patch check. It writes `data/solver_runs/summary.csv`, one row per run, for the analysis.

## 8. Next: the condition with AGENTS.md
Not implemented yet. What it has to change, and only this, so that the two conditions differ only by the file (see [IDEA.md](IDEA.md)):
- copy `data/generated_agents_md/INSTANCE/AGENTS.md` to `/testbed/AGENTS.md` before the agent starts. As an untracked file it stays out of the agent's `git diff`, and the evaluation starts from a fresh container without it
- mention the file in the prompt
- write to `data/solver_runs/MODEL/agents_md/` instead of `no_agents_md/`, with the same model, limits and runs
