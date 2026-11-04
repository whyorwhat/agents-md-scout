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

| Repo | Tokens (all files) | Tokens (code only) | Times over the limit (all / code) | Cost of one pass (all / code) |
|---|---|---|---|---|
| gin-gonic/gin | 252K | 66K | 0.3x / 0.1x | $0.03 / $0.01 |
| fmtlib/fmt | 849K | 231K | 0.9x / 0.3x | $0.17 / $0.02 |
| jqlang/jq | 1.07M | 743K | 1.2x / 0.8x | $0.21 / $0.15 |
| caddyserver/caddy | 1.53M | 839K | 1.7x / 0.9x | $0.31 / $0.17 |
| gohugoio/hugo | 2.95M | 1.26M | 3.2x / 1.4x | $0.59 / $0.25 |
| nlohmann/json | 4.38M | 1.78M | 4.8x / 1.9x | $0.88 / $0.36 |
| sphinx-doc/sphinx | 4.64M | 3.67M | 5.0x / 4.0x | $0.93 / $0.73 |
| valkey-io/valkey | 6.39M | 4.13M | 6.9x / 4.5x | $1.28 / $0.83 |
| redis/redis | 6.72M | 4.65M | 7.3x / 5.0x | $1.34 / $0.93 |
| hashicorp/terraform | 6.85M | 2.93M | 7.4x / 3.2x | $1.37 / $0.59 |
| micropython/micropython | 8.04M | 6.85M | 8.7x / 7.4x | $1.61 / $1.37 |
| django/django | 9.35M | 4.32M | 10.1x / 4.7x | $1.87 / $0.86 |
| sympy/sympy | 10.48M | 5.15M | 11.4x / 5.6x | $2.10 / $1.03 |
| prometheus/prometheus | 10.86M | 2.40M | 11.8x / 2.6x | $2.17 / $0.48 |
| **Total** | **74.4M** | **39.0M** | | **$14.85 / $7.77** |

### What the numbers say
- **Only 2 of 14 repos fit** in the input limit as they are (gin and fmt). The other 12 are between 1.2 and 11.8 times too big, and the median repo has 5.5M tokens.
- **Keeping only code is not enough.** Removing tests and docs makes 4 repos fit (gin, fmt, jq, caddy), but 10 repos are still over the limit, up to 7.4 times (micropython). The median repo still has 2.7M tokens of code.
- **Context and Costs.** One pass over all repos would cost about $15 (or $8 for code only), but most repos cannot be sent in one request at all. Sending a repo in pieces would cost more, since each step of a conversation re-reads its context.
- Each issue starts from an older commit of its repo, so the real sizes differ a little from these numbers. This does not change the conclusion for the repos that are many times over the limit.

# 2. Graphify
TODO
