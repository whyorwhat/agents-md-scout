# How did we select the repos
Due to the natural connection with mini-SWE-bench, repos will be selected from both SWE-Bench Verified and SWE-Bench Multilingual.

Counts below come from the datasets on Hugging Face (`SWE-bench/SWE-bench_Verified`, `SWE-bench/SWE-bench_Multilingual`).

## Python (from SWE-Bench Verified)

Target: 50 issues, split 20 easy / 20 medium / 10 hard, using the official `difficulty` field of Verified
(easy = `<15 min fix`, medium = `15 min - 1 hour`, hard = `1-4 hours` + `>4 hours`).

Motivation:
- A single Python repo would make the Python vs Go/C++ comparison depend on that repo (for example Django is very common in LLM training data, and 50 issues from one codebase are not independent). So we use **the 3 repos with the most issues** in Verified, and take different issues from each. [This script](../scripts/select_py_repos.py) ranks the repos and computes the issues per repo.
- The 3 largest repos are enough for the 20/20/10 split=
- The target is split as evenly as possible among the repos, and the issues are sampled at random inside each repo and difficulty bin.

| Repo | Easy | Medium | Hard | Total in Verified | Issues to select (easy / medium / hard) |
|---|---|---|---|---|---|
| django/django | 92 | 117 | 22 | 231 | 18 (7 / 7 / 4) |
| sympy/sympy | 25 | 43 | 7 | 75 | 17 (7 / 7 / 3) |
| sphinx-doc/sphinx | 22 | 17 | 5 | 44 | 15 (6 / 6 / 3) |

Limitation: three repos are still fewer than the 5-6 used for the other two languages. However, since Python has [already been tested](https://arxiv.org/abs/2602.11988) on many repos, here it serves as a reference point, and the Python vs Go/C++ comparison should be read as indicative.

## Go and C/C++ (from SWE-Bench Multilingual)

Motivation:
- The languages come from the lowest resolution rates on the Multilingual page (see [LANGUAGES.md](LANGUAGES.md)): C/C++ 28.57% (12/42) and Go 30.95% (13/42).
- The Multilingual split has only **42 instances for C/C++ and 42 for Go**, so there is nothing to sample from: we keep every repo, so that all 42 instances of each language are covered.
- Multilingual has no difficulty field and the pool is too small to stratify, so no difficulty split is imposed on these two languages.

| Language | Repo | Instances |
|---|---|---|
| Go | caddyserver/caddy | 14 |
| Go | prometheus/prometheus | 8 |
| Go | gin-gonic/gin | 8 |
| Go | gohugoio/hugo | 7 |
| Go | hashicorp/terraform | 5 |
| C | redis/redis | 12 |
| C | jqlang/jq | 9 |
| C | micropython/micropython | 5 |
| C | valkey-io/valkey | 4 |
| C++ | fmtlib/fmt | 11 |
| C++ | nlohmann/json | 1 |

Note: `nlohmann/json` has a single instance, drop it if it is hard to build.

## Repos to clone
Paste into `REPOS` in [clone_repos.py](../repos/clone_repos.py):

```python
REPOS = [
    # Python
    "django/django",
    "sympy/sympy",
    "sphinx-doc/sphinx",
    # Go
    "caddyserver/caddy",
    "prometheus/prometheus",
    "gin-gonic/gin",
    "gohugoio/hugo",
    "hashicorp/terraform",
    # C / C++
    "redis/redis",
    "jqlang/jq",
    "micropython/micropython",
    "valkey-io/valkey",
    "fmtlib/fmt",
    "nlohmann/json",
]
```
