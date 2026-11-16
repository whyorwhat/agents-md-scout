# Graph Extraction
How we turn each repo into a compact Graphify knowledge graph and label its communities: the input of the generator that writes the instruction file, described in [GENERATOR.md](../generator/README.md).

## 1. Why we do not pass the entire repo
The simplest way to write an AGENTS.md would be to give the whole repo to the LLM. This is **not feasible**, so the input has to be compacted. We use [Graphify](https://github.com/Graphify-Labs/graphify) for this.

### How much would it take
We counted the tokens of the 14 selected repos (see [REPO_SELECTION.md](../selection/REPO_SELECTION.md)) with [count_repo_tokens.py](../selection/count_repo_tokens.py). The full results are in [data/repo_tokens.csv](../data/repo_tokens.csv).

| | |
|---|---|
| Tokenizer | `o200k_base` (tiktoken), an estimate: tiktoken has no mapping for `gpt-6-luna` and the real count may differ |
| Counted files | files tracked by git at the commit each clone is checked out on: the oldest `base_commit` of the repo's selected issues, the commit of the first graphs, one per repo ([section 3](#3-how-many-graphs-do-we-need-to-extract)). Binary files skipped |
| Model limits | max input 922,000 tokens, max output 128,000 tokens (1.05M window) |
| Price | $0.10 per 1M input tokens, $0.20 above 272,000 input tokens (whole request) |

| Repo | Tokens (all files) | Tokens (code only) | Tokens (docs only) | Times over the limit (all / code) | Cost of one pass (all / code) |
|---|---|---|---|---|---|
| caddyserver/caddy | 592K | 468K | 43K | 0.6x / 0.5x | $0.12 / $0.09 |
| django/django | 7.46M | 3.53M | 1.47M | 8.1x / 3.8x | $1.49 / $0.71 |
| fmtlib/fmt | 903K | 131K | 169K | 0.98x / 0.1x | $0.18 / $0.01 |
| gin-gonic/gin | 146K | 42K | 34K | 0.2x / <0.1x | $0.01 / <$0.01 |
| gohugoio/hugo | 2.82M | 786K | 1.28M | 3.1x / 0.9x | $0.56 / $0.16 |
| hashicorp/terraform | 5.58M | 2.73M | 368K | 6.0x / 3.0x | $1.12 / $0.55 |
| jqlang/jq | 790K | 616K | 142K | 0.9x / 0.7x | $0.16 / $0.12 |
| micropython/micropython | 6.63M | 5.83M | 361K | 7.2x / 6.3x | $1.33 / $1.17 |
| nlohmann/json | 1.74M | 500K | 400K | 1.9x / 0.5x | $0.35 / $0.10 |
| prometheus/prometheus | 9.75M | 3.61M | 194K | 10.6x / 3.9x | $1.95 / $0.72 |
| redis/redis | 3.15M | 2.34M | 158K | 3.4x / 2.5x | $0.63 / $0.47 |
| sphinx-doc/sphinx | 3.38M | 2.88M | 178K | 3.7x / 3.1x | $0.68 / $0.58 |
| sympy/sympy | 8.67M | 6.10M | 419K | 9.4x / 6.6x | $1.73 / $1.22 |
| valkey-io/valkey | 4.44M | 3.17M | 178K | 4.8x / 3.4x | $0.89 / $0.63 |
| **Total** | **56.0M** | **32.7M** | **5.40M** | | **$11.19 / $6.53** |

"All files" = code + tests + docs. The tests column is in [repo_tokens.csv](../data/repo_tokens.csv). The docs column is what Graphify could send to a model (see [section 2](#2-graphify)).

Each file counted by [count_repo_tokens.py](../selection/count_repo_tokens.py) is put in one category, decided only from its path (the first matching rule wins). Binary files (images, compiled files) are skipped.
- **Tests**: files in a folder named `test`, `tests`, `testdata`, `testing`, `__tests__`, `spec` or `specs`, or with a name like `test_*.py`, `*_test.go` or `*.test.js`.
- **Docs**: files ending in `.md`, `.rst`, `.txt` or `.adoc`, or in a folder named `doc`, `docs` or `documentation`.
- **Code**: everything else. This is not only source code: it also contains config, build, data and generated files, so it is an upper bound for the source code.

### What the numbers say
- **Only 4 of 14 repos fit** in the input limit as they are (gin, caddy, fmt and jq). The other 10 are between 1.9 and 10.6 times too big, and the median repo has 3.3M tokens.
- **Keeping only code is not enough.** Removing tests and docs makes 6 repos fit (the four above plus hugo and nlohmann/json), but 8 repos are still over the limit, up to 6.6 times (sympy). The median repo still has 2.5M tokens of code.
- **Context and Costs.** One pass over all repos would cost about $11 (or $7 for code only), but most repos cannot be sent in one request at all. Sending a repo in pieces would cost more, since each step of a conversation re-reads its context.
- **Which commit.** These numbers are for the oldest `base_commit` of each repo's issues, the commit of the first graphs (one per repo, see [section 3](#3-how-many-graphs-do-we-need-to-extract)); the graphs and the files are now built from each issue's own `base_commit`. They were first counted at the latest commit (74.4M tokens in total, 39.0M of code).

## 2. Graphify
[Graphify](https://github.com/Graphify-Labs/graphify) turns a repo into a knowledge graph (functions, classes, imports, calls and how they are linked). The generator receives this compact view instead of the raw files. Everything below comes from the official [documentation](https://docs.graphify.com).

### What it produces
Inside a repo, files in `graphify-out/`: `graph.json` (the full graph), `GRAPH_REPORT.md` (key concepts and connections) and `graph.html` (interactive view). Each link is marked `EXTRACTED` (explicit in the source) or `INFERRED`. The commands `query`, `path` and `explain` read `graph.json` and return only the part of the graph that is asked for (`--budget N` limits its size, default 2000).

### What it costs
| Step | Uses an LLM? | Cost |
|---|---|---|
| Code parsing (tree-sitter) | No, runs locally | $0, no API key. The [CLI quickstart](https://docs.graphify.com/open-source/cli-quickstart.md) reports about 6 seconds for 98 code files, and a [HackerNoon test](https://hackernoon.com/i-tested-graphify-on-a-real-python-repo-heres-what-happened) about 2 seconds for httpx |
| Docs, PDFs, images | Yes (semantic extraction) | Paid, and the heaviest step. Skipped with `--code-only` |
| Naming the communities of the graph | Yes, in batches | Skipped with `--no-label`. Without it, the names come from an LLM |

Using `--code-only` there is no API cost. According to the Graphify documentation, code is parsed locally and never sent to a model: the only files the model would read are docs, PDFs and images (plus the community names). So for the cost we count only the docs of our repos, about 5.4M tokens in total ([repo_tokens.csv](../data/repo_tokens.csv), files `.md`, `.rst`, `.txt`, `.adoc` and folders `docs/`). A full docs pass over all repos at `gpt-6-luna` prices ($0.10 per 1M input tokens) would be about $0.54 of input, plus output and overhead. This is a **rough estimate**: Graphify decides by itself which files are documents, and some files we count as code (for example `.json`, `.yaml`, `.html`) might be sent to the model too. A third-party project reports a larger cost on another setup: about 1.5M LLM tokens for a one-time build over 344 docs and images ([graphify-on-graphify](https://github.com/az9713/graphify-on-graphify)).

### The `query`, `path` and `explain` commands
`graph.json` is too big to read (see the results below), so Graphify has three commands that read it and print only a small part. They run inside a repo and read `graphify-out/graph.json` (or the file given with `--graph PATH`). They call no model. The examples below were run on gin at its latest commit, before `run_graphify.py` checked it out on the oldest `base_commit`: on the graph of that older commit the nodes, lines and numbers are different.

| Command | What it answers | Example |
|---|---|---|
| `graphify query "<question>"` | Which part of the graph relates to this question? | `graphify query "how are routes registered" --budget 300` |
| `graphify path "A" "B"` | How are two nodes connected? | `graphify path "Engine" "Context"` |
| `graphify explain "X"` | What is this node and what is it connected to? | `graphify explain "RouterGroup"` |

#### `query`
It matches the words of the question to node names, starts from the matching nodes and follows the links around them (breadth first by default, `--dfs` follows one chain deeply). The output is a list of nodes with their file, line and community:
```
NODE Routes() [src=ginS/gins.go loc=L134 community=Community 76]
NODE RoutesInfo [src=gin.go loc=L83 community=Community 35]
NODE .Routes() [src=gin.go loc=L413 community=Community 35]
NODE New() [src=gin.go loc=L215 community=Community 18]
```
`--budget N` limits the size of the answer in tokens (default 2000). If something is cut, the output says so and tells which budget would show everything. It matches names, not meaning: in this example it also returned test functions from `routes_test.go`.

#### `path`
It prints the shortest chain of links between two nodes (`--undirected` ignores the direction of the links). If a name matches more than one node, it prints the candidates and stops: `Engine` matches 4 nodes in different files in gin, so a more specific name is needed. The exit code is 3 for several matches and 4 for no match.

#### `explain`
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

#### What they are for
They let the generator look inside a graph that does not fit in its input: ask a question, then explain the nodes that look important. The answers point to files and lines but do not contain the code, so the agent still has to open the file to read it.

## 3. How many graphs do we need to extract?
We built the graphs twice, for two different reasons: first **one per repo**, to measure how big they are, and then **one per issue**, which are the ones the generator uses.

| | First build | Second build |
|---|---|---|
| Graphs | 14, one per repo | 134, one per issue |
| Built at | the oldest `base_commit` of the repo's issues | the issue's own `base_commit` |
| Used for | counting tokens: how big are the report and `graph.json` | the input of the generator |
| Results | [graphify_results_per_repo.csv](../data/graphify_results_per_repo.csv) | [graphify_results.csv](../data/graphify_results.csv) and `data/graphs/<instance_id>/` |

### Why one per repo first
Before building anything we needed the count of tokens of the graphs: does the report fit in the input of the generator, and does `graph.json`? (The limit, 922K tokens, is in [section 1](#1-why-we-do-not-pass-the-entire-repo).) This is a measurement, and one graph per repo is enough for it and the cheapest way to get it: 14 builds instead of 134. The graphs of a repo come from the same code base, so the size of one is an approximate estimate of the size of the others (the per-issue build shows how much it moves: the graph of sympy goes from 34K to 55K nodes). These graphs are not given to the generator, we keep only their numbers.

### Why one per issue then
The generator writes the instruction file of an issue from its graph, and the file has to describe the code the coding agent will start from: [IDEA.md](../docs/IDEA.md) asks for verified content only, that is commands that were run and paths that exist. The issues of a repo start from different commits (`base_commit`), more than five years apart in sympy (2017-10-18 to 2023-01-21), and the code changes a lot in between: in Django, 4,567 files differ between its oldest and its newest `base_commit` (`git diff --name-only`). So one graph per repo does not work, whatever commit it is built from:
- **From the oldest commit** (what the first build did), the graph, and the file written from it, would list paths that do not exist at the commit of the later issues. For those issues the content is not verified.
- **From a newer commit**, the graph would contain the fixes of the older issues, and the generator must not see them.

A graph at the issue's own `base_commit` avoids both: it is the code before the fix, so no fix can leak, and it is exactly the code the coding agent starts from. It costs little because no model is called: 134 graphs in 52 minutes, and 165 MB on disk, since only `GRAPH_REPORT.md` and a gzipped `graph.json` are kept (see the second build below). The instruction file is then generated per issue too (see [GENERATOR.md](../generator/README.md)).

### First build: one graph per repo (code only, no model)
We built the graph of the 14 repos with a first version of [run_graphify.py](run_graphify.py) (commit `9c67e18`). For each repo it:
1. deleted `graphify-out/` if it existed;
2. **checked out the oldest `base_commit` among the selected issues of the repo** (`git checkout`, by commit date). A repo with changes to tracked files was skipped;
3. ran `graphify extract . --code-only` and then `graphify cluster-only . --no-label` inside the repo.

The results are in [data/graphify_results_per_repo.csv](../data/graphify_results_per_repo.csv), which also has the commit and its date. The numbers below describe these 14 graphs; the graphs per issue are in the second build below. Tokens are counted as in section 1 (`o200k_base`, an estimate); the "Code tokens" column is the one of section 1, counted on the same commit as the graph.

| Repo | Checked out commit (date) | Time (extract + cluster) | Nodes | Edges | Code tokens | `GRAPH_REPORT.md` tokens | Report / code | `graph.json` tokens |
|---|---|---|---|---|---|---|---|---|
| gin-gonic/gin | `70a0aba3` (2019-03-08) | 2 s | 1,116 | 3,177 | 42K | 3K | 7.8% | 266K |
| fmtlib/fmt | `981b517c` (2020-05-14) | 5 s | 7,000 | 11,629 | 131K | 16K | 12.0% | 1.4M |
| caddyserver/caddy | `f7be0ee1` (2022-05-06) | 3 s | 2,840 | 11,569 | 468K | 7K | 1.4% | 1.0M |
| nlohmann/json | `3780b41d` (2023-12-06) | 4 s | 4,759 | 9,501 | 500K | 11K | 2.2% | 1.1M |
| jqlang/jq | `b8816caf` (2023-06-06) | 2 s | 1,407 | 5,162 | 616K | 4K | 0.6% | 491K |
| gohugoio/hugo | `a322282e` (2024-02-28) | 12 s | 9,834 | 43,688 | 786K | 15K | 1.9% | 3.7M |
| redis/redis | `77d3c6bf` (2021-11-03) | 9 s | 10,416 | 36,331 | 2.3M | 19K | 0.8% | 3.3M |
| hashicorp/terraform | `8faa757e` (2024-01-26) | 30 s | 18,790 | 158,091 | 2.7M | 23K | 0.8% | 12.6M |
| sphinx-doc/sphinx | `ec9af606` (2020-06-29) | 10 s | 10,898 | 24,979 | 2.9M | 19K | 0.7% | 2.7M |
| valkey-io/valkey | `35a18883` (2024-07-19) | 14 s | 14,587 | 50,079 | 3.2M | 23K | 0.7% | 4.6M |
| django/django | `d26b2424` (2019-03-22) | 42 s | 41,481 | 95,466 | 3.5M | 37K | 1.0% | 10.2M |
| prometheus/prometheus | `1fb3c1b5` (2021-09-27) | 9 s | 9,493 | 28,781 | 3.6M | 22K | 0.6% | 2.7M |
| micropython/micropython | `cc26bf74` (2022-11-28) | 21 s | 22,090 | 56,746 | 5.8M | 39K | 0.7% | 6.0M |
| sympy/sympy | `f57fe3f4` (2017-10-18) | 61 s | 34,294 | 111,033 | 6.1M | 26K | 0.4% | 11.4M |

#### Discussion
- **Cost and time are not a problem.** All 14 repos were checked out and built with no API cost, in less than 4 minutes in total. The slowest is sympy (61 s), the largest graph is django (41,481 nodes).
- **`GRAPH_REPORT.md` is small enough.** It has between 3K and 39K tokens, that is 0.4% to 12.0% of the code of the repo, and the largest (micropython) uses about 4% of the 922K input limit. So the report of every repo fits in one request, which was not true for the repos (section 1).
- **`graph.json` is not.** It has 0.3M to 12.6M tokens, and only gin and jq are under the limit. It cannot be given to the generator as it is: it can only be used through the `query`, `path` and `explain` commands.

### Second build: one graph per issue (code only, no model)
The graphs actually used are one per issue, built by the current [run_graphify.py](run_graphify.py). For each issue it:
1. deletes `graphify-out/` in the repo, if it exists;
2. checks out the issue's `base_commit`;
3. runs `graphify extract . --code-only` and then `graphify cluster-only . --no-label`, as in the first build;
4. keeps `GRAPH_REPORT.md` and a gzipped `graph.json` in `data/graphs/<instance_id>/` (not in git), and deletes `graphify-out/` (`graph.html` and the cache are not kept).

After the issues of a repo, the clone goes back to the commit it was on, without `graphify-out/`. The results are in [data/graphify_results.csv](../data/graphify_results.csv), one row per issue: commit and date, build time, nodes, edges, communities, tokens of `GRAPH_REPORT.md`, size of `graph.json` and of its gzipped copy. The oldest issue of each repo has the same commit as the first build, and the same graph (same nodes, edges and communities).

Ranges are over the issues of each repo; time is the sum over its issues.

| Repo | Issues | Commit dates | Time | Nodes | Communities | `GRAPH_REPORT.md` tokens | `data/graphs/` |
|---|---|---|---|---|---|---|---|
| gin-gonic/gin | 8 | 2019-03-08 – 2024-06-15 | 15 s | 1,116–1,579 | 47–74 | 3K–4K | 0.8 MB |
| jqlang/jq | 9 | 2023-06-06 – 2023-10-03 | 19 s | 1,391–1,559 | 53–65 | 4K | 0.9 MB |
| caddyserver/caddy | 14 | 2022-05-06 – 2024-08-07 | 46 s | 2,840–3,810 | 145–189 | 7K–9K | 3.6 MB |
| nlohmann/json | 1 | 2023-12-06 | 7 s | 4,759 | 218 | 11K | 0.2 MB |
| fmtlib/fmt | 11 | 2020-05-14 – 2024-03-19 | 50 s | 5,649–7,000 | 220–291 | 12K–16K | 3.5 MB |
| gohugoio/hugo | 7 | 2024-02-28 – 2024-08-14 | 98 s | 9,834–10,719 | 289–345 | 15K–16K | 5.7 MB |
| sphinx-doc/sphinx | 15 | 2020-06-29 – 2023-08-13 | 151 s | 10,390–11,256 | 624–711 | 16K–20K | 9.2 MB |
| redis/redis | 12 | 2021-11-03 – 2024-08-20 | 133 s | 10,416–14,141 | 358–456 | 18K–23K | 9.8 MB |
| prometheus/prometheus | 8 | 2021-09-27 – 2024-10-13 | 88 s | 9,493–14,398 | 458–663 | 22K–29K | 6.5 MB |
| valkey-io/valkey | 4 | 2024-07-19 – 2025-03-12 | 54 s | 14,587–15,516 | 434–494 | 22K–25K | 4.0 MB |
| hashicorp/terraform | 5 | 2024-01-26 – 2024-08-19 | 148 s | 18,729–19,630 | 481–526 | 21K–23K | 10.2 MB |
| micropython/micropython | 5 | 2022-11-28 – 2024-09-26 | 111 s | 22,090–24,264 | 1,645–1,900 | 39K–44K | 6.6 MB |
| django/django | 18 | 2019-03-22 – 2023-07-07 | 15 min | 41,481–48,228 | 1,693–1,887 | 35K–40K | 51.6 MB |
| sympy/sympy | 17 | 2017-10-18 – 2023-01-21 | 21 min | 34,294–54,752 | 791–1,010 | 26K–33K | 50.3 MB |
| **Total** | **134** | | **52 min** | | **88,255** | | **165 MB** |

- **Time and disk are not a problem.** 52 minutes in a row with no API cost, and 165 MB on disk: `graph.json` takes 3.1 GB unzipped and about 19 times less gzipped, and `graph.html` and the cache are not kept.
- **The graphs change between issues of the same repo**, which is why each issue has its own: sympy goes from 34K to 55K nodes in 5 years, prometheus from 9K to 14K in 3.
- **Every report still fits in the prompt.** The largest is 44K tokens (micropython), 4.8% of the 922K input limit.

## 4. Labeling the communities
The cluster workflow now also uses native **`graphify label`**, through
[labeling/graphify_one.slurm](graphify_one.slurm), submitted on bre as
job **30079**. This connects to local vLLM with `--backend=openai --model=cluster-qwen`,
reads a separate copy of the saved JSON and regenerates Graphify's Markdown report
and label map. The backend name selects the local server protocol, not a paid OpenAI
model. Native `label` also reruns clustering, so membership/IDs can change.
See the [cluster command record](CLUSTER_LABELING.md#9-native-graphify-labeling-job)
for installation, submission, monitoring and output paths. Model startup and completed
cluster outputs remain unverified. The OpenAI script below is a separate method.

The graphs were built with `--no-label`. [label_communities.py](label_communities.py)
labels **all communities in the saved JSON**, including thin communities omitted from the
Graphify report. For example, `django__django-16315` has 1,737 communities in JSON but only
549 in its report. No repository checkout, extraction or dataset clone changes are needed.

The script calls OpenAI directly at `https://api.openai.com/v1`, using `gpt-6-luna`,
Responses API, strict Structured Outputs and `reasoning.effort=none`. It reads only
`OPENAI_API_KEY` for authentication, never prints it, and ignores `OPENAI_BASE_URL`.
It loads `.env` from the project root automatically; already exported environment
variables take precedence. The `.env` file is ignored by Git.
The endpoint/model capabilities and schema format follow the official
[GPT-6 Luna documentation](https://developers.openai.com/api/docs/models/gpt-6-luna) and
[Structured Outputs guide](https://developers.openai.com/api/docs/guides/structured-outputs).

### Installation and first trial
Run these commands from the project root:

```bash
.venv/bin/python -m pip install -r requirements.txt

# Entirely offline: no key, SDK import, API calls or output writes.
.venv/bin/python labeling/label_communities.py gin-gonic__gin-1805 --dry-run

# Fill OPENAI_API_KEY= in the project-root .env file, then run one small graph.
# Keep .env private; do not commit the key.
.venv/bin/python labeling/label_communities.py gin-gonic__gin-1805

# Resume: repeat exactly the same command.
.venv/bin/python labeling/label_communities.py gin-gonic__gin-1805

# Inspect all saved issues for one repository, or every saved graph.
.venv/bin/python labeling/label_communities.py gin-gonic/gin --dry-run
.venv/bin/python labeling/label_communities.py --dry-run

# Label all saved graphs (paid).
.venv/bin/python labeling/label_communities.py
```

Multiple repo/issue selectors may be combined. Unknown selectors fail explicitly.
`--graphs-dir` and `--output-dir` accept separate, non-nested directories;
`--input-budget` defaults to 48,000 estimated input tokens, minimum 12,000.
`--model` overrides the model explicitly; the default remains `gpt-6-luna`.

### Inputs, coverage and estimates
Each community receives every node's ID, name, source file and location, and every
incident link's endpoints, relation and community IDs. Links between communities are
included on both sides. Only these compact properties are sent: source code and other
Graphify properties are not read. A bounded 1,000-byte opening excerpt of the report is
secondary context, never the community inventory.

Large communities are divided into chunks without sampling away records. Every chunk
gets a partial label/description, followed by recursive synthesis over all child summaries.
Independent tasks are grouped within the input budget, at most eight per request.
A single oversized record fails explicitly and requires a larger budget in a new output
directory. Labels and descriptions are English. Evidence references must identify nodes
from the supplied task in the same community; the final map resolves them to original
node IDs, paths and locations. Duplicate, missing or foreign task IDs, wrong community IDs,
and invalid evidence reject the whole response before it becomes reusable output.

Token planning uses UTF-8 byte counts as a conservative upper estimate, with room for
schema and instructions. It needs no tokenizer download and works offline. Dry run prints
node/community coverage, chunk and synthesis tasks, estimated requests, estimated input
and an output planning allowance. Synthesis estimates use maximum-length synthetic
summaries, so actual requests and token usage may be substantially smaller. These are
**not a price quote** and exclude retries. Actual usage comes from each API response.
Summaries are lossy; evidence validation checks references, not the semantic truth of a label.

### Outputs, recovery and provenance
Originals in `data/graphs/` are preserved. Results go to the git-ignored
`data/labeled_graphs/<instance_id>/`:

- `checkpoint.json`: every valid task, API attempt, response ID/model, input hash and usage,
  plus graph/report/plan/schema/prompt hashes, prompt version, model and budget.
- `community_labels.json`: complete community-to-label/description/evidence map and
  cumulative input/output/total token usage (including returned invalid responses).
- `graph.json.gz`: a copy with only node `community_name` fields updated semantically.
- `GRAPH_REPORT.md`: a labeled entry for every community, followed by the original report
  clearly marked as unmodified context. Old names inside that appended context remain.
- `COMPLETE.json`: written last, with output file hashes. Require this marker before
  consuming the bundle; individual files and checkpoints are replaced atomically.

Resume revalidates saved results and refuses changed input, prompt, model or budget;
use a new `--output-dir` for a different configuration. One process per graph is enforced
with an OS lock. Ctrl-C/SIGTERM retain completed checkpoints; an in-flight call may still
be billed and cannot be recovered if interrupted before its response is saved.
Transient network errors, HTTP 408/409/429/5xx and invalid model output use bounded
exponential backoff (`--retries 3`, in addition to the first attempt); authentication and
other non-retryable errors fail immediately. SDK retries are disabled. Failed graphs
are reported, later graphs continue, and the command exits nonzero if any failed.
Responses are requested with `store=False`. HTTP error bodies and secrets are not logged.
If the API supplies no response/usage, its possible billable usage cannot be measured locally.

## 5. `GRAPH_REPORT.md` and `graph.json`: size and role
Both files are written by Graphify in each repo's `graphify-out/` (the first graphs, one per repo at its oldest `base_commit`, see above; sizes from [graphify_results_per_repo.csv](../data/graphify_results_per_repo.csv); tokens as in section 1; the limit is the 922K input tokens of `gpt-6-luna`).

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
