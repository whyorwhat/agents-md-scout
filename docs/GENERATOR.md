# Generator
How we write an AGENTS.md for a repo with a cheap bash-only agent ([mini-swe-agent](https://mini-swe-agent.com) + GPT-6 Luna), starting from the labeled graph described in [GRAPH_EXTRACTION.md](GRAPH_EXTRACTION.md).

## 1. What it does
The generator is given **only** the `GRAPH_REPORT.md` of a labeled repo (no source code, no issue, no tests, no fix). It reads the report with bash and writes an `AGENTS.md` for a coding agent that will later work on that repo.

| | |
|---|---|
| Agent | mini-swe-agent (bash only) |
| Model | `openai/gpt-6-luna` |
| Input | `data/labeled_graphs/<instance>/GRAPH_REPORT.md` |
| Prompt | [generator/generate_agents_md.md](../generator/generate_agents_md.md) |
| Runner | [generator/generate_agents_md.py](../generator/generate_agents_md.py) |
| Output | `data/generated_agents_md/<instance>/` |

This is the report-only variant of the generator. The full design in [IDEA.md](IDEA.md) lets the generator also explore the repo at the starting commit and run commands; that is not done here.

## 2. Setup
1. Install the dependencies: `pip install -r requirements.txt` (includes `mini-swe-agent`).
2. Set the OpenAI key, in the project `.env` as `OPENAI_API_KEY=...` (loaded by the runner) and/or in mini's global config (`mini-extra config set OPENAI_API_KEY <key>`).
3. Set the default model of mini to `openai/gpt-6-luna` (`mini-extra config setup`). The provider prefix `openai/` is required by litellm.

## 3. How to run
```bash
source .venv/bin/activate
python generator/generate_agents_md.py gin-gonic__gin-1805
```

| Option | Default | |
|---|---|---|
| `--model` | `openai/gpt-6-luna` | model passed to mini |
| `--cost-limit` | `1.0` | spending cap in dollars for one run |

## 4. How it works
1. The runner copies `GRAPH_REPORT.md` into a fresh temporary directory (the sandbox).
2. It runs `mini` there in yolo mode with the prompt as task.
3. The agent reads the report in chunks and writes `AGENTS.md` in the sandbox, then submits with `echo COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT`.
4. The runner copies `AGENTS.md` and the trajectory to the output folder and deletes the sandbox.

Instructions given to the agent (see the prompt file):
- use only what the report supports: project and components, where the key logic lives, where the tests live, conventions visible in the report
- do not invent build/test commands or other facts; omit or mark as unknown what is not known
- stay concise (about 40-120 lines)
- do not look at files outside the current directory

**Isolation.** mini runs commands locally, there is no real sandbox: the agent only starts in a directory that contains the report. Check `trajectory.json` after a run to verify that no command touched other paths.

## 5. Outputs
```
data/generated_agents_md/<instance>/
├── AGENTS.md          generated file
└── trajectory.json    full log: messages, commands, outputs
```
If the agent does not write the file, the runner prints a message and the trajectory is still saved.

Cost, steps, tokens and time are in the trajectory:
- cost and number of model calls: `info.model_stats.instance_cost` and `info.model_stats.api_calls`. The cost is computed by litellm and may be approximate, since it may not know the real price of the model
- tokens: `prompt_tokens` and `completion_tokens` inside each assistant message, to be summed
- time: not reported, can be derived from the message timestamps

## 6. First test: gin-gonic__gin-1805
| | |
|---|---|
| Input | labeled report, 50 communities, about 47 KB |
| Steps | 15 model calls (13 reads of the report, 1 write, 1 submit) |
| Cost | about $0.0056 |
| Output | 5 KB, about 50 lines |
| Isolation | all commands were reads of `GRAPH_REPORT.md` and the final write; no other path was touched |

What the file contains: project overview, key implementation areas (engine and routing, context and responses, binding, middleware), test layout, and a notes/unknowns section.

Observed problems:
- **No build/test commands.** The report does not contain them, so the file correctly lists none, but this is the most useful content for a coding agent and a report-only generator cannot provide it.
- **Leaked meta-text.** The file mentions "the graph report" and "the graph", which a coding agent will not have. The prompt must ask to write as if the report did not exist.
- **Paths not verified.** File names come from the report and were not checked against the repo at the base commit (this is RQ3 in [IDEA.md](IDEA.md)).
- **Generic coverage.** The areas are described evenly, with nothing specific to an issue; this is expected, since the generator does not see the issue.
