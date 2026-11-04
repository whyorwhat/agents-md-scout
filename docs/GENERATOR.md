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
| Counted files | files tracked by git at the current checkout, binary files skipped |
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
- Each issue starts from an older commit of its repo, so the real sizes differ a little from these numbers. This does not change the conclusion for the repos that are many times over the limit.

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
`graph.json` is too big to read (see the results below), so Graphify has three commands that read it and print only a small part. They run inside a repo and read `graphify-out/graph.json` (or the file given with `--graph PATH`). They call no model. The examples below were run on gin.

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
We built the graph of the 14 repos with [run_graphify.py](../scripts/run_graphify.py), which runs `graphify extract . --code-only` and then `graphify cluster-only . --no-label` inside each repo. No model is called. The results are in [data/graphify_results.csv](../data/graphify_results.csv), and the output of each repo is left in its `graphify-out/` folder (`graph.json`, `GRAPH_REPORT.md`, `graph.html`). Tokens are counted as in section 1 (`o200k_base`, an estimate).

| Repo | Time (extract + cluster) | Nodes | Edges | Code tokens | `GRAPH_REPORT.md` tokens | Report / code | `graph.json` tokens |
|---|---|---|---|---|---|---|---|
| gin-gonic/gin | 2 s | 2,008 | 5,486 | 66K | 5K | 7.8% | 476K |
| fmtlib/fmt | 5 s | 6,601 | 12,860 | 231K | 13K | 5.7% | 1.4M |
| jqlang/jq | 2 s | 1,675 | 5,909 | 743K | 4K | 0.5% | 600K |
| caddyserver/caddy | 6 s | 6,396 | 33,139 | 839K | 13K | 1.6% | 2.9M |
| gohugoio/hugo | 24 s | 13,038 | 60,842 | 1.3M | 18K | 1.4% | 5.2M |
| nlohmann/json | 8 s | 8,128 | 16,953 | 1.8M | 18K | 1.0% | 1.9M |
| prometheus/prometheus | 23 s | 20,161 | 76,738 | 2.4M | 36K | 1.5% | 7.0M |
| hashicorp/terraform | 48 s | 27,698 | 268,303 | 2.9M | 29K | 1.0% | 21.2M |
| sphinx-doc/sphinx | 13 s | 12,580 | 34,232 | 3.7M | 18K | 0.5% | 3.6M |
| valkey-io/valkey | 19 s | 20,957 | 71,327 | 4.1M | 29K | 0.7% | 6.6M |
| django/django | 58 s | 54,828 | 131,757 | 4.3M | 43K | 1.0% | 14.1M |
| redis/redis | 18 s | 18,828 | 67,186 | 4.6M | 29K | 0.6% | 6.1M |
| sympy/sympy | 76 s | 52,941 | 188,683 | 5.2M | 37K | 0.7% | 19.0M |
| micropython/micropython | 28 s | 27,729 | 66,074 | 6.8M | 51K | 0.7% | 7.2M |

### Discussion
- **Cost and time are not a problem.** All 14 repos were built with no API cost, in around 5 minutes in total. The slowest is sympy (76 s), the largest graph is django (54,828 nodes).
- **`GRAPH_REPORT.md` is small enough.** It has between 4K and 51K tokens, that is 0.5% to 7.8% of the code of the repo, and the largest (micropython) uses about 5% of the 922K input limit. So the report of every repo fits in one request, which was not true for the repos (section 1).
- **`graph.json` is not.** It has 0.5M to 21M tokens, and only gin and jq are under the limit. It cannot be given to the generator as it is: it can only be used through the `query`, `path` and `explain` commands.

### What we have seen in the report, and what is still open
- **Communities have no names.** With `--no-label` the communities are only numbered ("Community 0", "Community 1", ...). Names are generated by an LLM, so using them would be the only model call left in this step.
- **No build or test commands.** The sections of the report are: summary, community hubs, "god nodes" (most connected), surprising connections, import cycles, communities, knowledge gaps and suggested questions. There is nothing about how to build or test the project, which an AGENTS.md needs. This has to come from the README, `Makefile` or CI config, given to the generator separately.
- **Tests are in the graph.** In gin the most connected node is `CreateTestContext()`, a test helper, before `Context` and `New()`. We have only looked at this in gin.
- **The graph exists, but its quality is not checked.** Graphs were built for Python, Go, C and C++ repos, but we have not checked that they are correct, or that the report helps to write an AGENTS.md. This needs a read of a few reports and, in the end, the results of the experiment.
- **Checkout.** The graphs are built from the current checkout, not from each issue's `base_commit`. The report writes the commit it was built from.
- **`graphify-out/` must be removed before the agents run.** It is inside each repo, so an agent working there would find it, and the condition "no instruction file" would not be clean.


## `GRAPH_REPORT.md` and `graph.json`: size and role
Both files are written by Graphify in each repo's `graphify-out/` (sizes from [graphify_results.csv](../data/graphify_results.csv); tokens as in section 1; the limit is the 922K input tokens of `gpt-6-luna`).

| Repo | `GRAPH_REPORT.md` size | `GRAPH_REPORT.md` tokens | `GRAPH_REPORT.md` - % of input limit | `graph.json` size | `graph.json` tokens | `graph.json` - Times over the limit |
|---|---|---|---|---|---|---|
| gin-gonic/gin | 18 KB | 5K | 0.6% | 1.9 MB | 476K | 0.5x |
| fmtlib/fmt | 45 KB | 13K | 1.4% | 5.5 MB | 1.4M | 1.5x |
| jqlang/jq | 13 KB | 4K | 0.4% | 2.3 MB | 600K | 0.7x |
| caddyserver/caddy | 47 KB | 13K | 1.5% | 11.6 MB | 2.9M | 3.2x |
| gohugoio/hugo | 62 KB | 18K | 2.0% | 20.8 MB | 5.2M | 5.6x |
| nlohmann/json | 58 KB | 17K | 1.9% | 7.7 MB | 1.9M | 2.1x |
| prometheus/prometheus | 121 KB | 36K | 3.9% | 27.6 MB | 7.0M | 7.6x |
| hashicorp/terraform | 104 KB | 29K | 3.1% | 90.7 MB | 21.2M | 22.9x |
| sphinx-doc/sphinx | 61 KB | 18K | 2.0% | 14.1 MB | 3.6M | 3.9x |
| valkey-io/valkey | 101 KB | 30K | 3.3% | 25.2 MB | 6.6M | 7.2x |
| django/django | 148 KB | 44K | 4.8% | 58.9 MB | 14.1M | 15.3x |
| redis/redis | 94 KB | 28K | 3.0% | 23.2 MB | 6.1M | 6.7x |
| sympy/sympy | 121 KB | 37K | 4.0% | 72.6 MB | 19.0M | 20.6x |
| micropython/micropython | 166 KB | 52K | 5.6% | 26.3 MB | 7.2M | 7.8x |

### What each file is
- **`graph.json`** is the whole graph, for programs: every node (files, functions, classes, imports) and every link with its type, its label (`EXTRACTED` or `INFERRED`), the file and line it comes from, and the community of the node. Nothing is left out. It is not meant to be read: it is what `query`, `path` and `explain` search.
- **`GRAPH_REPORT.md`** is a summary of that graph, for people (and LLMs): statistics, the list of communities, the 10 "god nodes" (most connected), surprising connections, import cycles, the members of each community, knowledge gaps and suggested questions. It is lossy: it keeps the top of each list and drops the rest (in gin, for example, 42 of the 108 communities are left out as "thin").

### How they affect the generation of the AGENTS.md
These are expectations from what the files contain, not results: we have not generated any AGENTS.md from them yet.
- **The report can go in the prompt.** It is between 0.4% and 5.6% of the input limit, so it fits in one request, costs less than a cent, and gives the generator a map of the project: main modules, core abstractions, how the parts depend on each other. This is the kind of information an AGENTS.md uses for "project structure".
- **The report is not enough on its own.** It has no build or test commands, no coding conventions, and the communities are only numbered. Being a summary, it also cannot answer specific questions ("where is the router tested?").
- **`graph.json` cannot go in the prompt.** For 12 of 14 repos it is over the limit, up to 23 times. The generator can only use it by calling `query`, `path` and `explain` (it needs a bash tool, as in the planned mini-swe-agent). Then it can get exact answers (file, line, relation), but each question costs an agent step and its tokens, and the answers contain no code.
- **Likely use:** the report as the starting input, `graph.json` through the three commands when the generator needs to check or detail something, and the README, build files and CI config given separately for the commands. Whether this gives a better AGENTS.md than the agent exploring the repo by itself is what the experiment has to show.
