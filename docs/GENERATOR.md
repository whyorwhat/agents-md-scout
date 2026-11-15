# Generator
How we write an AGENTS.md for a repo with a cheap bash-only agent ([mini-swe-agent](https://mini-swe-agent.com) + GPT-6 Luna), starting from the labeled graph described in [GRAPH_EXTRACTION.md](GRAPH_EXTRACTION.md).

## 1. What it does
The generator is given the repo at the starting commit of an issue (`base_commit`) and the `GRAPH_REPORT.md` of its labeled graph. It explores the repo with bash, runs the build and test commands, and writes an `AGENTS.md` for a coding agent that will later work on that repo. It does not see the issue, its tests, or the fix.

| | |
|---|---|
| Agent | mini-swe-agent (bash only) |
| Model | `openai/gpt-6-luna` |
| Input | repo at `base_commit` (`repos/<name>`, commit from [selected_issues.csv](../data/selected_issues.csv)) and `data/labeled_graphs/<instance>/GRAPH_REPORT.md` |
| Prompt | [generator/generate_agents_md.md](../generator/generate_agents_md.md) |
| Runner | [generator/generate_agents_md.py](../generator/generate_agents_md.py) |
| Output | `data/generated_agents_md/<instance>/` (not tracked by git) |

## 2. Setup
1. Install the dependencies: `pip install -r requirements.txt` (includes `mini-swe-agent`).
2. Set the OpenAI key, in the project `.env` as `OPENAI_API_KEY=...` (loaded by the runner) and/or in mini's global config (`mini-extra config set OPENAI_API_KEY <key>`).
3. Set the default model of mini to `openai/gpt-6-luna` (`mini-extra config setup`). The provider prefix `openai/` is required by litellm.

## 3. How to run
```bash
source .venv/bin/activate
python generator/generate_agents_md.py gin-gonic__gin-1805
```

To let the agent run the build and test commands, run its commands in a Docker container with the toolchain of the language (the Docker daemon must be running):
```bash
python generator/generate_agents_md.py gin-gonic__gin-1805 --image golang:1.12
```
Without `--image` the commands run on the host, which needs the toolchain installed (without it the agent cannot verify build and test commands and leaves them out). The image has to match the repo and its commit (gin's `go.mod` declares Go 1.12). On the bre cluster, which has no Docker, the commands run in Apptainer instead (`--runtime apptainer`): see [GENERATOR_CLUSTER.md](GENERATOR_CLUSTER.md).

| Option | Default | |
|---|---|---|
| `--model` | `openai/gpt-6-luna` | model passed to mini |
| `--cost-limit` | `1.0` | spending cap in dollars for one run |
| `--image` | none (host) | container image in which the agent's commands run (a `.sif` file or `docker://...` with Apptainer). `swebench` uses the instance's SWE-bench image (`swebench/sweb.eval.x86_64.<instance>`, with `__` written as `_1776_`), which has the repo's toolchain and dependencies; the repo copy is also mounted over the image's `/testbed`, where those dependencies are installed |
| `--runtime` | `docker` | container runtime for `--image`: `docker`, or `apptainer` on the bre cluster |
| `--command-timeout` | `600` | seconds allowed per command in the container (mini's default is 30, too short for tests) |
| `--report` | `data/labeled_graphs/<instance>/GRAPH_REPORT.md` | graph report given to the agent; for example `data/graphs/<instance>/GRAPH_REPORT.md`, the report before the labeling, to test an instance that is not labeled yet |
| `--clone` | `repos/<name>` | git clone of the repo to export from (it needs the history up to `base_commit`) |
| `--wall-time-limit` | `0` (none) | seconds after which the agent starts no new step (mini's `agent.wall_time_limit_seconds`); the command running at that moment can still take up to `--command-timeout` |
| `--skip-done` | off | do nothing if the last run in the output folder used the same report and wrote `AGENTS.md`, or was stopped by the cost or time limit (a new run would most likely end the same way and cost as much again) |

## 4. How it works
1. The runner builds a fresh temporary directory (the sandbox). It exports the repo at `base_commit` into `repo/` with `git archive`: the copy has **no git history**, so the agent cannot read later commits or the fix. `GRAPH_REPORT.md` is placed next to `repo/` (not inside it).
2. It runs `mini` in the repo copy (or the sandbox) in yolo mode with the prompt as task.
3. The agent explores, runs commands, writes `AGENTS.md`, then submits with `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT`.
4. The runner copies `AGENTS.md` and the trajectory to the output folder and deletes the sandbox.

Instructions given to the agent (see the prompt file):
- explore the repo, use the report as a navigation aid, and find and run the build and test commands
- include only commands run successfully and paths that exist
- describe structure, where the key logic lives, tests, observed conventions; do not copy the README
- only instructions a bash-only agent can follow
- about 40-120 lines; write it as an ordinary AGENTS.md, never mentioning the graph, the report or the task
- do not look outside the repo copy (except the report) and do not use git history

**Isolation.** Without `--image` mini runs commands on the host with no real sandbox: the agent only starts in the sandbox directory, so check `trajectory.json` for commands that touched other paths. With `--image` the commands run in a container that sees only the sandbox (mounted at `/work`); the container has network access, which dependency downloads need.

## 5. Outputs
```
data/generated_agents_md/<instance>/
├── AGENTS.md          generated file
├── trajectory.json    full log: messages, commands, outputs
├── RUN.json           run summary: cost, model calls, tokens, time (every run that reached the agent)
└── COMPLETE.json      the same summary, only if AGENTS.md was written
```
If the agent does not write the file, the runner prints a message and the trajectory is still saved.

After the run the runner prints cost, model calls, tokens and wall-clock time, and saves them in `RUN.json` (and in `COMPLETE.json` if `AGENTS.md` was written):
```json
{"instance": "...", "model": "...", "image": "...", "report": "...", "cost_limit": 1.0, "agents_md_written": true,
 "duration_s": 0.0, "cost_usd": 0.0, "api_calls": 0, "exit_status": "Submitted", "prompt_tokens": 0,
 "completion_tokens": 0}
```
- `exit_status` is mini's: `Submitted` when the agent finished, `LimitsExceeded` when `--cost-limit` stopped it (the agent may have written `AGENTS.md` before), `TimeExceeded` when `--wall-time-limit` did
- cost and model calls come from `info.model_stats` of the trajectory. The cost is computed by litellm and may be approximate, since it may not know the real price of the model
- tokens are the sum of `prompt_tokens` and `completion_tokens` over the trajectory
- `duration_s` is the time of the `mini` run, measured by the runner (it includes pulling the Docker image, if needed)
- files of a previous run in the same folder are deleted when a new run starts

To see the status and cost of every run, and the total: `python generator/summarize_runs.py [INSTANCE ...]`. It reads the trajectories, so it also counts the runs that did not write `AGENTS.md`.

## 6. Was the graph used?
The agent only gets the graph as `GRAPH_REPORT.md` and reads it with bash, so its use is visible in the commands of `trajectory.json`. To count how many commands touched the report:
```bash
python -I - data/generated_agents_md/<instance>/trajectory.json <<'PY'
import json, sys
cmds = []
for m in json.load(open(sys.argv[1]))["messages"]:
    for tc in m.get("tool_calls") or []:
        try: cmds.append(json.loads(tc["function"]["arguments"])["command"])
        except Exception: pass
hits = [i for i, c in enumerate(cmds, 1) if "GRAPH_REPORT" in c]
print(f"{len(hits)} of {len(cmds)} commands read the report (command numbers: {hits})")
PY
```
One command can contain several reads, and the agent can also work through the shell (`cat`, `sed`), so the count is a lower bound of the reads, not of the lines read.

How to read the result:
- **Read, not necessarily used.** The count shows that the agent opened the report. It does not show that the report shaped `AGENTS.md`: the agent could have rebuilt everything from the source. A command count of 0 means the graph was certainly not used.
- **Order of the commands.** If the report is read first and the agent then opens the files it names, the report was probably used as a navigation aid, which is what the prompt asks for.
- **Only an ablation proves the effect.** To measure whether the graph helps, generate the file with and without the report and compare cost, steps and content (not implemented yet).

Result of the first run on `gin-gonic__gin-1805` (an earlier run, since overwritten, so the numbers are indicative): 7 of about 25 commands read the report. They were the first 7 commands, and the report was read in full (569 lines, in chunks of 100). The agent then read the README, `go.mod`, the Makefile, the CI file and the key source and test files. It spent about $0.012. The generated file listed 49 paths that all exist at `base_commit`, so the repo access gave the paths and the report gave the overview of the areas; with only these numbers we cannot say how much each contributed.
