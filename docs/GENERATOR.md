# Generator
Everything about the generator: the LLM-based agent that writes the instruction file (AGENTS.md) of each repo.

Generator model: `gpt-6-luna` (see [IDEA.md](IDEA.md) for the role of the generator in the experiment).

## 1. Why we do not pass the entire repo
The simplest way to write an AGENTS.md would be to give the whole repo to the LLM. This is **not feasible**, so the input has to be compacted. We use [Graphify](https://github.com/Graphify-Labs/graphify) for this.

### How much would it take
We counted the tokens of the 14 selected repos (see [REPO_SELECTION.md](REPO_SELECTION.md)) with [count_repo_tokens.py](../scripts/count_repo_tokens.py). The full results are in [data/repo_tokens.csv](../data/repo_tokens.csv).

| | |
|---|---|
| Tokenizer | `o200k_base` (tiktoken), an estimate: tiktoken has no mapping for `gpt-6-luna` and the real count may differ |
| Counted files | files tracked by git at the **latest commit** of each clone (the checkout it had when counted, before the checkout of section 3), binary files skipped |
| Model limits | max input 922,000 tokens, max output 128,000 tokens (1.05M window) |
| Price | $0.10 per 1M input tokens, $0.20 above 272,000 input tokens (whole request) |

| Repo | Tokens (all files) | Tokens (code only) | Tokens (docs only) | Times over the limit (all / code) | Cost of one pass (all / code) |
|---|---|---|---|---|---|
| caddyserver/caddy | 1.53M | 839K | 15K | 1.7x / 0.9x | $0.31 / $0.17 |
| django/django | 9.35M | 4.32M | 1.52M | 10.1x / 4.7x | $1.87 / $0.86 |
| fmtlib/fmt | 849K | 231K | 123K | 0.9x / 0.3x | $0.17 / $0.02 |
| gin-gonic/gin | 252K | 66K | 43K | 0.3x / 0.1x | $0.03 / $0.01 |
| gohugoio/hugo | 2.95M | 1.26M | 677K | 3.2x / 1.4x | $0.59 / $0.25 |
| hashicorp/terraform | 6.85M | 2.93M | 73K | 7.4x / 3.2x | $1.37 / $0.59 |
| jqlang/jq | 1.07M | 743K | 264K | 1.2x / 0.8x | $0.21 / $0.15 |
| micropython/micropython | 8.04M | 6.85M | 507K | 8.7x / 7.4x | $1.61 / $1.37 |
| nlohmann/json | 4.38M | 1.78M | 1.31M | 4.8x / 1.9x | $0.88 / $0.36 |
| prometheus/prometheus | 10.86M | 2.40M | 363K | 11.8x / 2.6x | $2.17 / $0.48 |
| redis/redis | 6.72M | 4.65M | 237K | 7.3x / 5.0x | $1.34 / $0.93 |
| sphinx-doc/sphinx | 4.64M | 3.67M | 411K | 5.0x / 4.0x | $0.93 / $0.73 |
| sympy/sympy | 10.48M | 5.15M | 1.52M | 11.4x / 5.6x | $2.10 / $1.03 |
| valkey-io/valkey | 6.39M | 4.13M | 198K | 6.9x / 4.5x | $1.28 / $0.83 |
| **Total** | **74.4M** | **39.0M** | **7.27M** | | **$14.85 / $7.77** |

"All files" = code + tests + docs. The tests column is in [repo_tokens.csv](../data/repo_tokens.csv). The docs column is what Graphify could send to a model (see [section 2](#2-graphify)).

Each file counted by [count_repo_tokens.py](../scripts/count_repo_tokens.py) is put in one category, decided only from its path (the first matching rule wins). Binary files (images, compiled files) are skipped.
- **Tests**: files in a folder named `test`, `tests`, `testdata`, `testing`, `__tests__`, `spec` or `specs`, or with a name like `test_*.py`, `*_test.go` or `*.test.js`.
- **Docs**: files ending in `.md`, `.rst`, `.txt` or `.adoc`, or in a folder named `doc`, `docs` or `documentation`.
- **Code**: everything else. This is not only source code: it also contains config, build, data and generated files, so it is an upper bound for the source code.

### What the numbers say
- **Only 2 of 14 repos fit** in the input limit as they are (gin and fmt). The other 12 are between 1.2 and 11.8 times too big, and the median repo has 5.5M tokens.
- **Keeping only code is not enough.** Removing tests and docs makes 4 repos fit (gin, fmt, jq, caddy), but 10 repos are still over the limit, up to 7.4 times (micropython). The median repo still has 2.7M tokens of code.
- **Context and Costs.** One pass over all repos would cost about $15 (or $8 for code only), but most repos cannot be sent in one request at all. Sending a repo in pieces would cost more, since each step of a conversation re-reads its context.
- **Which commit.** These numbers are for the latest commit of each repo. The graph and the file will be built from the oldest `base_commit` of the repo's issues (section 3), and [run_graphify.py](../scripts/run_graphify.py) has now checked out the clones on that commit, so counting again with [count_repo_tokens.py](../scripts/count_repo_tokens.py) would give the numbers of that commit. They differ (an older commit is usually smaller, for example gin at 2019), but this does not change the conclusion for the repos that are many times over the limit.

# 2. Graphify
[Graphify](https://github.com/Graphify-Labs/graphify) turns a repo into a knowledge graph (functions, classes, imports, calls and how they are linked). The generator receives this compact view instead of the raw files. Everything below comes from the official [documentation](https://docs.graphify.com).

## What it produces
Inside a repo, files in `graphify-out/`: `graph.json` (the full graph), `GRAPH_REPORT.md` (key concepts and connections) and `graph.html` (interactive view). Each link is marked `EXTRACTED` (explicit in the source) or `INFERRED`. The commands `query`, `path` and `explain` read `graph.json` and return only the part of the graph that is asked for (`--budget N` limits its size, default 2000).

## What it costs
| Step | Uses an LLM? | Cost |
|---|---|---|
| Code parsing (tree-sitter) | No, runs locally | $0, no API key. The [CLI quickstart](https://docs.graphify.com/open-source/cli-quickstart.md) reports about 6 seconds for 98 code files, and a [HackerNoon test](https://hackernoon.com/i-tested-graphify-on-a-real-python-repo-heres-what-happened) about 2 seconds for httpx |
| Docs, PDFs, images | Yes (semantic extraction) | Paid, and the heaviest step. Skipped with `--code-only` |
| Naming the communities of the graph | Yes, in batches | Skipped with `--no-label`. Without it, the names come from an LLM |

Using `--code-only` there is no API cost. According to the Graphify documentation, code is parsed locally and never sent to a model: the only files the model would read are docs, PDFs and images (plus the community names). So for the cost we count only the docs of our repos, about 7.3M tokens in total ([repo_tokens.csv](../data/repo_tokens.csv), files `.md`, `.rst`, `.txt`, `.adoc` and folders `docs/`). A full docs pass over all repos at `gpt-6-luna` prices ($0.10 per 1M input tokens) would be about $0.73 of input, plus output and overhead. This is a **rough estimate**: Graphify decides by itself which files are documents, and some files we count as code (for example `.json`, `.yaml`, `.html`) might be sent to the model too. A third-party project reports a larger cost on another setup: about 1.5M LLM tokens for a one-time build over 344 docs and images ([graphify-on-graphify](https://github.com/az9713/graphify-on-graphify)).

## The `query`, `path` and `explain` commands
`graph.json` is too big to read (see the results below), so Graphify has three commands that read it and print only a small part. They run inside a repo and read `graphify-out/graph.json` (or the file given with `--graph PATH`). They call no model. The examples below were run on gin at its latest commit, before `run_graphify.py` checked it out on the oldest `base_commit`: on the graph of that older commit the nodes, lines and numbers are different.

| Command | What it answers | Example |
|---|---|---|
| `graphify query "<question>"` | Which part of the graph relates to this question? | `graphify query "how are routes registered" --budget 300` |
| `graphify path "A" "B"` | How are two nodes connected? | `graphify path "Engine" "Context"` |
| `graphify explain "X"` | What is this node and what is it connected to? | `graphify explain "RouterGroup"` |

### `query`
It matches the words of the question to node names, starts from the matching nodes and follows the links around them (breadth first by default, `--dfs` follows one chain deeply). The output is a list of nodes with their file, line and community:
```
NODE Routes() [src=ginS/gins.go loc=L134 community=Community 76]
NODE RoutesInfo [src=gin.go loc=L83 community=Community 35]
NODE .Routes() [src=gin.go loc=L413 community=Community 35]
NODE New() [src=gin.go loc=L215 community=Community 18]
```
`--budget N` limits the size of the answer in tokens (default 2000). If something is cut, the output says so and tells which budget would show everything. It matches names, not meaning: in this example it also returned test functions from `routes_test.go`.

### `path`
It prints the shortest chain of links between two nodes (`--undirected` ignores the direction of the links). If a name matches more than one node, it prints the candidates and stops: `Engine` matches 4 nodes in different files in gin, so a more specific name is needed. The exit code is 3 for several matches and 4 for no match.

### `explain`
It describes one node: where it is defined, its community, and its connections (the 20 most connected by default, `--all` lists all of them):
```
Node: RouterGroup
  Source:    routergroup.go L76
  Community: Community 26
  Degree:    37

Connections (37):
  --> IRoutes [contains] [EXTRACTED] routergroup.go:L38
  <-- Engine [embeds] [EXTRACTED] gin.go:L100
```
`[EXTRACTED]` means the link is written in the source code, `[INFERRED]` means Graphify worked it out.

### What they are for
They let the generator look inside a graph that does not fit in its input: ask a question, then explain the nodes that look important. The answers point to files and lines but do not contain the code, so the agent still has to open the file to read it.

## Building graphs on all repos (code only, no model)
We built the graph of the 14 repos with [run_graphify.py](../scripts/run_graphify.py). For each repo it:
1. deletes `graphify-out/` if it exists;
2. **checks out the oldest `base_commit` among the selected issues of the repo** (`git checkout`, by commit date), which is the commit the graph and the instruction file are built from (section 3). A repo with changes to tracked files is skipped;
3. runs `graphify extract . --code-only` and then `graphify cluster-only . --no-label` inside the repo.

No model is called. After the run, **each clone in `repos/` is left on that commit** (detached HEAD), with its `graphify-out/` folder (`graph.json`, `GRAPH_REPORT.md`, `graph.html`). The results are in [data/graphify_results.csv](../data/graphify_results.csv), which also has the commit and its date. Tokens are counted as in section 1 (`o200k_base`, an estimate); the "Code tokens" column comes from section 1, so it is for the latest commit, and the "Report / code" ratio is approximate (the graph is of an older, usually smaller, commit).

| Repo | Checked out commit (date) | Time (extract + cluster) | Nodes | Edges | Code tokens (latest commit) | `GRAPH_REPORT.md` tokens | Report / code | `graph.json` tokens |
|---|---|---|---|---|---|---|---|---|
| gin-gonic/gin | `70a0aba3` (2019-03-08) | 2 s | 1,116 | 3,177 | 66K | 3K | 4.9% | 266K |
| fmtlib/fmt | `981b517c` (2020-05-14) | 5 s | 7,000 | 11,629 | 231K | 16K | 6.8% | 1.4M |
| jqlang/jq | `b8816caf` (2023-06-06) | 2 s | 1,407 | 5,162 | 743K | 4K | 0.5% | 491K |
| caddyserver/caddy | `f7be0ee1` (2022-05-06) | 3 s | 2,840 | 11,569 | 839K | 7K | 0.8% | 1.0M |
| gohugoio/hugo | `a322282e` (2024-02-28) | 12 s | 9,834 | 43,688 | 1.3M | 15K | 1.2% | 3.7M |
| nlohmann/json | `3780b41d` (2023-12-06) | 4 s | 4,759 | 9,501 | 1.8M | 11K | 0.6% | 1.1M |
| prometheus/prometheus | `1fb3c1b5` (2021-09-27) | 9 s | 9,493 | 28,781 | 2.4M | 22K | 0.9% | 2.7M |
| hashicorp/terraform | `8faa757e` (2024-01-26) | 30 s | 18,790 | 158,091 | 2.9M | 23K | 0.8% | 12.6M |
| sphinx-doc/sphinx | `ec9af606` (2020-06-29) | 10 s | 10,898 | 24,979 | 3.7M | 19K | 0.5% | 2.7M |
| valkey-io/valkey | `35a18883` (2024-07-19) | 14 s | 14,587 | 50,079 | 4.1M | 23K | 0.6% | 4.6M |
| django/django | `d26b2424` (2019-03-22) | 42 s | 41,481 | 95,466 | 4.3M | 37K | 0.9% | 10.2M |
| redis/redis | `77d3c6bf` (2021-11-03) | 9 s | 10,416 | 36,331 | 4.6M | 19K | 0.4% | 3.3M |
| sympy/sympy | `f57fe3f4` (2017-10-18) | 61 s | 34,294 | 111,033 | 5.2M | 26K | 0.5% | 11.4M |
| micropython/micropython | `cc26bf74` (2022-11-28) | 21 s | 22,090 | 56,746 | 6.8M | 39K | 0.6% | 6.0M |

### Discussion
- **Cost and time are not a problem.** All 14 repos were checked out and built with no API cost, in less than 4 minutes in total. The slowest is sympy (61 s), the largest graph is django (41,481 nodes).
- **`GRAPH_REPORT.md` is small enough.** It has between 3K and 39K tokens, that is 0.4% to 6.8% of the code of the repo, and the largest (micropython) uses about 4% of the 922K input limit. So the report of every repo fits in one request, which was not true for the repos (section 1).
- **`graph.json` is not.** It has 0.3M to 12.6M tokens, and only gin and jq are under the limit. It cannot be given to the generator as it is: it can only be used through the `query`, `path` and `explain` commands.

### What we have seen in the report, and what is still open
- **Communities have no names.** With `--no-label` the communities are only numbered ("Community 0", "Community 1", ...). Names are generated by an LLM, so using them would be the only model call left in this step.
- **No build or test commands.** The sections of the report are: summary, community hubs, "god nodes" (most connected), surprising connections, import cycles, communities, knowledge gaps and suggested questions. There is nothing about how to build or test the project, which an AGENTS.md needs. This has to come from the README, `Makefile` or CI config, given to the generator separately.
- **Tests are in the graph.** In gin the most connected node is `CreateTestContext()`, a test helper, before `Context` and `New()`. We have only looked at this in gin.
- **The graph exists, but its quality is not checked.** Graphs were built for Python, Go, C and C++ repos, but we have not checked that they are correct, or that the report helps to write an AGENTS.md. This needs a read of a few reports and, in the end, the results of the experiment.
- **Checkout.** Each graph is built from the oldest `base_commit` of the repo's issues, not from the latest commit and not from each issue's own `base_commit`. The report writes the commit it was built from (for gin, `70a0aba3`). Because of this, the clone of every repo in `repos/` is now on that commit and not on its default branch (`git checkout master`, or `main`, brings it back).
- **`graphify-out/` must be removed before the agents run.** It is inside each repo, so an agent working there would find it, and the condition "no instruction file" would not be clean.


## `GRAPH_REPORT.md` and `graph.json`: size and role
Both files are written by Graphify in each repo's `graphify-out/` (graphs at the checked out commit of each repo, see above; sizes from [graphify_results.csv](../data/graphify_results.csv); tokens as in section 1; the limit is the 922K input tokens of `gpt-6-luna`).

| Repo | `GRAPH_REPORT.md` size | `GRAPH_REPORT.md` tokens | `GRAPH_REPORT.md` - % of input limit | `graph.json` size | `graph.json` tokens | `graph.json` - Times over the limit |
|---|---|---|---|---|---|---|
| gin-gonic/gin | 11 KB | 3K | 0.4% | 1.1 MB | 266K | 0.3x |
| fmtlib/fmt | 50 KB | 16K | 1.7% | 5.2 MB | 1.4M | 1.5x |
| jqlang/jq | 11 KB | 4K | 0.4% | 1.9 MB | 491K | 0.5x |
| caddyserver/caddy | 22 KB | 7K | 0.7% | 4.0 MB | 1.0M | 1.1x |
| gohugoio/hugo | 51 KB | 15K | 1.6% | 14.9 MB | 3.7M | 4.0x |
| nlohmann/json | 35 KB | 11K | 1.2% | 4.4 MB | 1.1M | 1.2x |
| prometheus/prometheus | 73 KB | 22K | 2.4% | 10.7 MB | 2.7M | 3.0x |
| hashicorp/terraform | 82 KB | 23K | 2.5% | 53.6 MB | 12.6M | 13.6x |
| sphinx-doc/sphinx | 63 KB | 19K | 2.1% | 10.4 MB | 2.7M | 2.9x |
| valkey-io/valkey | 78 KB | 23K | 2.5% | 17.6 MB | 4.6M | 5.0x |
| django/django | 125 KB | 37K | 4.0% | 42.7 MB | 10.2M | 11.1x |
| redis/redis | 63 KB | 19K | 2.0% | 12.5 MB | 3.3M | 3.6x |
| sympy/sympy | 84 KB | 26K | 2.8% | 43.3 MB | 11.4M | 12.4x |
| micropython/micropython | 124 KB | 39K | 4.2% | 21.8 MB | 6.0M | 6.6x |

### What each file is
- **`graph.json`** is the whole graph, for programs: every node (files, functions, classes, imports) and every link with its type, its label (`EXTRACTED` or `INFERRED`), the file and line it comes from, and the community of the node. Nothing is left out. It is not meant to be read: it is what `query`, `path` and `explain` search.
- **`GRAPH_REPORT.md`** is a summary of that graph, for people (and LLMs): statistics, the list of communities, the 10 "god nodes" (most connected), surprising connections, import cycles, the members of each community, knowledge gaps and suggested questions. It is lossy: it keeps the top of each list and drops the rest (in gin, for example, at its latest commit 42 of the 108 communities were left out as "thin").

### How they affect the generation of the AGENTS.md
These are expectations from what the files contain, not results: we have not generated any AGENTS.md from them yet.
- **The report can go in the prompt.** It is between 0.4% and 4.2% of the input limit, so it fits in one request, costs less than a cent, and gives the generator a map of the project: main modules, core abstractions, how the parts depend on each other. This is the kind of information an AGENTS.md uses for "project structure".
- **The report is not enough on its own.** It has no build or test commands, no coding conventions, and the communities are only numbered. Being a summary, it also cannot answer specific questions ("where is the router tested?").
- **`graph.json` cannot go in the prompt.** For 12 of 14 repos it is over the limit, up to 14 times. The generator can only use it by calling `query`, `path` and `explain` (it needs a bash tool, as in the planned mini-swe-agent). Then it can get exact answers (file, line, relation), but each question costs an agent step and its tokens, and the answers contain no code.
- **Likely use:** the report as the starting input, `graph.json` through the three commands when the generator needs to check or detail something, and the README, build files and CI config given separately for the commands. Whether this gives a better AGENTS.md than the agent exploring the repo by itself is what the experiment has to show.


# 3. One instruction file and one graph per repo
**Decision:** we generate **one Graphify graph and one AGENTS.md per repo** (14 of each). The issues of the same repo all get the same file.

## Why
- It is the cheapest option: 14 graphs and 14 generations, instead of 134 of each. A real repo has one AGENTS.md for the whole repo, not one per commit.
- **Rejected: one graph per checkout** (one for the `base_commit` of each issue, 134 graphs). The time is acceptable, about 55 minutes in a row (the build time of each repo times its number of issues, checked on sympy at its oldest and newest commit: about 60 s for both). The disk space is not: each `graphify-out/` folder is between 8 MB and 232 MB, which makes about **11 GB** for 134 graphs. One graph per repo is about 0.8 GB, and it is already on disk.

## The problem it creates
The issues of a repo start from different commits (`base_commit`), up to 6 years apart (in Django, 4,567 files differ between the oldest and the newest). So the shared file can list a path that does not exist at some issue's commit, and, if it is written from a recent commit, it can contain the fix of an older issue.

## How we handle it
- **One commit for the graph and the file.** Both are built from the **oldest `base_commit` of the repo's selected issues** (STILL TO BE DEFINED). Every issue starts at or after it, so the file cannot contain a fix (the generator must not see it, see [IDEA.md](IDEA.md)). The cost is that the file is a bit stale for the later issues. Using the latest commit instead would leak the fixes of the older issues.
- **The generator has no broken paths.** It works on the same checkout the graph was built from, so the paths in the graph are valid. We still tell it to verify before writing, and to look at the code only when the graph is not enough. Draft of the instruction, to adjust when implementing:
  > You are given the graph report of this repository as a map. Use it first. Before you write a path or a command in AGENTS.md, check it: the path must exist and the command must have run successfully. If the report is not enough, or something does not match, look at the code yourself; otherwise do not explore more than needed.

  "Only if needed" is a soft rule: the model decides what is needed. We limit the steps and check in the logs how many commands are not `graphify` calls.
- **The coding agent has them.** It starts from other commits than the one the file was written for, so we tell it that a path may be wrong and to find the correct one itself (see [CODING.md](CODING.md)).
- **We measure the staleness:** for each issue, how many paths in the file do not exist at its `base_commit` (RQ3, and a possible explanation of RQ1).

## To do when implementing it
1. **Done:** the 14 graphs are built at the oldest `base_commit` of each repo, and the clones in `repos/` are left on that commit, by [run_graphify.py](../scripts/run_graphify.py) (see above). If the chosen commit changes, run it again: it deletes the old `graphify-out/` and checks out the new commit.
2. Generate the 14 AGENTS.md from those graphs.
3. At run time, **check out the issue's `base_commit`** (the clones are now on the oldest one, so each issue needs its own checkout), place the file in the repo root, and make sure there is no `graphify-out/` in the repo, in either condition.

## Consequence for the analysis
The issues of the same repo share one file, so they are not independent: the analysis has to take the repo into account (for example by clustering by repo).


# 4. TODO: Generating the instruction file
Not implemented yet. This is the plan, from [IDEA.md](IDEA.md) and the sections above, and the points that are still open.

## The plan
For each of the 14 repos, one run of the generator produces one instruction file.

1. **Setup.** The repo is checked out at the commit chosen in section 3 (the oldest `base_commit` of its selected issues), with the graph built from that commit by [run_graphify.py](../scripts/run_graphify.py) (it does the checkout, so `repos/<repo>` is already there).
2. **The generator.** A mini-swe-agent (bash only) with `gpt-6-luna`, working in the folder of the repo.
3. **Its input.** The instructions of IDEA.md plus the content of `GRAPH_REPORT.md` in the prompt. It can run `graphify query`, `path` and `explain` and any other shell command (see "How they affect the generation" above). Draft of the instruction about the graph is in section 3.
4. **What it must write**, from IDEA.md:
   - the structure of the project, the build and test commands, and the coding conventions;
   - only commands it has run successfully and only paths that exist;
   - nothing useless, and nothing for tool-based agents (the coding agent is bash only).
5. **What it must not see:** the issues, their tests and their fixes. Building at the oldest `base_commit` takes care of the fixes; the issues and tests are simply not given to it.
6. **Output.** The agent writes `AGENTS.md`. The name does not matter for the experiment (`CLAUDE.md` or another name would be the same): the coding agent is mini-swe-agent, which does not read these files by itself, so the file is named in its prompt (see [CODING.md](CODING.md)). We use `AGENTS.md`.
7. **Saving it.** The file is saved outside the repos, for example in `data/instruction_files/<owner>__<repo>/AGENTS.md` (to decide), together with the log of the run (commands, tokens and cost). It is copied into the repo root only when a coding agent runs, after the checkout of the issue's `base_commit`.
8. **Limits.** A maximum number of steps and of spending per run, fixed for all repos.

## Open points
- **The prompt.** Its exact text. As in IDEA.md, it is refined on 5 repos outside the evaluation set and then kept fixed for all repos. IDEA.md says the generator works on the starting version of each issue: it has to be updated to "one file per repo".
- **The environment to run commands.** "Only commands it has run successfully" needs the toolchain of each repo (Python and its dependencies, Go, a C/C++ compiler, `make`...) in the place where the generator runs. The SWE-bench images have it for each issue, but they are x86 and we have not checked how to run the generator in them. This is the main open point: without it the generator cannot verify the commands.
- **Which files it reads besides the report.** The README, `Makefile` and CI configuration are where the build and test commands are, so the generator has to read them (it has bash). The report does not contain them.
- **The limits.** Number of steps and spending per run, to choose after the test runs on the 5 repos.
- **A first test.** One run on gin, the smallest repo, logging every command: how many are `graphify` calls and how many are not, whether the commands in the file work, and whether the paths exist.
- **Checking the file (RQ3).** A script that, for a generated file, tests every listed path and command, and counts how many paths are missing at each issue's `base_commit`.
