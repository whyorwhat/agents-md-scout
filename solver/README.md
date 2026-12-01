# Solver
Everything about the solver, the coding agent that tries to solve the issues (mini-swe-agent, bash only, with the model chosen in [IDEA.md](../docs/IDEA.md)). For the generator of the instruction files, see [GENERATOR.md](../generator/README.md). This file covers the runs on the Mac; the experiment's runs are on the USI bre cluster, see [SOLVER_CLUSTER.md](SOLVER_CLUSTER.md).

**Status (1 December 2026).** Both conditions are implemented: without an instruction file (folder `no_agents_md`) and with the generated AGENTS.md (`--agents-md`, folder `agents_md`, §8). The condition without a file ran once on all 134 issues on bre ([SOLVER_CLUSTER.md](SOLVER_CLUSTER.md) §6). The condition with the file is not tested yet: start with the pilot of [SOLVER_CLUSTER.md](SOLVER_CLUSTER.md) §6.

## The instruction file matches the issue's commit
We generate **one AGENTS.md per issue**, on the issue's own `base_commit`. So the paths and commands in the file were checked on the same code the agent starts from, and the prompt does not need to warn that the file may be out of date.

## 1. What it does
For each issue of [selected_issues.csv](../data/selected_issues.csv), the agent gets the issue text and the repo at `base_commit`, works with bash, and submits a patch. The patch is then evaluated with the issue's tests, as SWE-bench does.

| | |
|---|---|
| Agent | mini-swe-agent 2.4.6, bash only, with the prompt and settings of its SWE-bench config `swebench.yaml` |
| Model | experiment: **Qwen3.6-27B** ([IDEA.md](../docs/IDEA.md)), served by vLLM on bre. On the Mac: a smaller Qwen served by Ollama (default `qwen3.5:4b`), to test the setup; Qwen3.6-27B does not fit in 24 GB next to Docker. No OpenAI or other paid model |
| Limits | 75 steps (model calls) per run, as the course template; 60 s per command (`swebench.yaml`); 65,536 tokens of context on both machines (the course template's 32,768 stopped the pilot on bre before it submitted: [SOLVER_CLUSTER.md](SOLVER_CLUSTER.md) §5). The models are local, so there is no cost cap: the cost of a run is its tokens and its time |
| Issues | the 134 of `selected_issues.csv`, read from [swebench_instances.jsonl](../data/swebench_instances.jsonl) |
| Where the commands run | the issue's SWE-bench image: Docker on the Mac, Apptainer on bre |
| Runner | [solver/solve_issues.py](solve_issues.py), started by [solve_local.sh](solve_local.sh) on the Mac and [solve_cluster.slurm](solve_cluster.slurm) on bre, with the same agent settings; evaluation [solver/evaluate.py](evaluate.py); summary [solver/summarize.py](summarize.py) |
| Output | `data/solver_runs/MODEL/CONDITION/run_K/INSTANCE/`, with `no_agents_md` or `agents_md` as CONDITION (not tracked by git) |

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

Then the agent, with a small Qwen in Ollama (the Ollama app must be running, and the model pulled: `ollama pull qwen3.5:4b`):
```bash
solver/solve_local.sh --instances gin-gonic__gin-1805            # the arguments go to solve_issues.py
MODEL=OTHER_QWEN_TAG solver/solve_local.sh --language Go         # another Ollama model with tool calls
```
[solve_local.sh](solve_local.sh) uses the agent settings of the bre job (temperature 1.0, 75 steps, the `hosted_vllm/` provider of litellm: Ollama serves the same OpenAI-compatible API as vLLM). Ollama serves 4,096 tokens of context by default, so the script creates once a variant of the model with the 65,536 of bre (`qwen3.5:4b-ctx65536`, same weights, no extra disk; `CONTEXT=...` to change it). One difference remains: past the context, Ollama cuts the prompt, while vLLM on bre refuses it and the run ends with `ContextWindowExceededError`.

The log prints a `Start` and an `End` line per run; the `End` line gives the exit status, the steps, the size of the patch, the time and whether it was resolved.

**How long on the Mac** (M4 Pro, 24 GB, `qwen3.5:4b`, measured on 16 November): a run to the 75-step limit took 4.5 minutes on `django__django-14404` and 10 minutes on `gin-gonic__gin-1805` (each step gets slower as the conversation grows: 43k tokens at step 75 on gin); the evaluation 4 s (gin) and 25 s (django); the first download of an image 23 s (gin, 0.26 GB) and 53 s (django, 1.2 GB). All 134 issues once would take about 10 to 25 hours (402 runs for 3 repetitions: 30 to 75 hours), Ollama answering one request at a time, and need the images removed as you go (§2, step 3). Use the Mac to test the setup on a few issues; the experiment runs on bre.

| Option | Default | |
|---|---|---|
| `--instances`, `--language`, `--repo` | all 134 | which issues, e.g. `--language Go`, `--repo gin-gonic/gin` |
| `--runs` | `1` | run numbers, e.g. `--runs 1 2 3` for the 3 repetitions; each goes to its own `run_K` folder |
| `--agents-md [DIR]` | off | the condition with the instruction file: `DIR/INSTANCE/AGENTS.md` for each issue (`DIR` defaults to `data/generated_agents_md`, the generator's outputs; on the Mac the cluster's copy is `data/generated_agents_md_cluster`), §8 |
| `--model` | (required) | litellm model name: `hosted_vllm/Qwen/Qwen3.6-27B` on bre, `hosted_vllm/OLLAMA_MODEL` on the Mac |
| `--api-base` | none | the model server's OpenAI-compatible URL: vLLM on bre, Ollama (`http://localhost:11434/v1`) on the Mac |
| `--temperature`, `--reasoning-effort` | the model's | both scripts use the template's temperature 1.0; bre also reasoning `medium` |
| `-c KEY=VALUE` or `-c FILE.yaml` | | any other mini setting, merged last, as with `mini -c` |
| `--step-limit` | `75` | model calls per run |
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
- **Which runs count.** A run is *final* when it ended by itself: `Submitted`, `LimitsExceeded` (the step limit), `TimeExceeded`, `RepeatedFormatError` (three answers in a row without a command) or `ContextWindowExceededError` (the conversation no longer fits the model's context). Other exit statuses (errors of the model server, the container or the runner) are not final and are retried.
- **The evaluation** of each final run's patch right after it (§5).

On Docker the agent's commands run as root; on Apptainer as your user (see [SOLVER_CLUSTER.md](SOLVER_CLUSTER.md) §1). All the experiment's runs are on bre, so the two conditions are run the same way.

## 5. Evaluation
[evaluate.py](evaluate.py) does what SWE-bench's harness does (`run_instance` in `swebench.harness.run_evaluation`), with Docker or Apptainer (the official harness needs Docker, which bre does not have):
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
├── MODEL/CONDITION/run_K/           MODEL: the last part of --model: Qwen3.6-27B (bre), qwen3.5_4b-ctx65536 (Mac);
│   │                                CONDITION: no_agents_md, or agents_md with --agents-md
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

`RUN.json`: `condition`, `agents_md` and `agents_md_sha256` (the file given to the agent and its hash, `null` without a file), `exit_status`, `final`, `submitted`, `patch_lines`, `steps` (model calls), `prompt_tokens` and `completion_tokens` (summed over the calls), `duration_s` (the agent, without the image download and the evaluation), `step_limit`, and `bash_env` (§4). With local models these tokens and times are the cost of a run. `EVAL.json`: `resolved`, `patch_exists`, `patch_successfully_applied`, `timed_out`, `tests_status` (which `FAIL_TO_PASS` and `PASS_TO_PASS` tests passed), `eval_duration_s`.

The files of a run are replaced when the run is repeated (a non-final run, or with `--redo`).

## 7. Results
```bash
python solver/summarize.py
```
One line per model, condition and language: final runs, runs still to retry, evaluated, resolved (and their share of the evaluated), and means of steps, input and output tokens and minutes; then the exit statuses of each group and the gold-patch check. It writes `data/solver_runs/summary.csv`, one row per run, for the analysis.

## 8. The condition with AGENTS.md
`--agents-md` changes three things, and only these, so that the two conditions differ only by the file (see [IDEA.md](../docs/IDEA.md)):
- **The file.** Before the agent starts, the runner copies `DIR/INSTANCE/AGENTS.md` (default `data/generated_agents_md/`) to `/testbed/AGENTS.md`, the repository root, and checks that the container sees it. As an untracked file it stays out of the agent's `git diff`, and the evaluation starts from a fresh container without it. None of the 134 repos has an `AGENTS.md` of its own at its `base_commit`, so nothing is overwritten. The runner stops before any run if a selected issue has no file.
- **The prompt.** `swebench.yaml`'s prompt recommends a workflow of five steps. The first one, `1. Analyze the codebase by finding and reading relevant files`, becomes (`AGENTS_MD_STEP` in [solve_issues.py](solve_issues.py)):
  ```
  1. Read /testbed/AGENTS.md, which describes this repository: how to build it and run its tests, where the code and the tests of each behavior are, and pitfalls. Then analyze the codebase by finding and reading relevant files
  ```
  This line is the only change to the prompt; the other four steps and the rest of the prompt are the same in both conditions. The step asks the agent to read the file first because agents that load AGENTS.md by themselves (Claude Code, Codex) have it in their context from the start; mini does not load it. Reading it costs the agent one step. The runner stops if the prompt does not have that first step exactly once.
- **The outputs** go to `data/solver_runs/MODEL/agents_md/` instead of `no_agents_md/`, and `RUN.json` records which file was given (`agents_md`, `agents_md_sha256`). The model, limits and run numbers are the same as without the file.
