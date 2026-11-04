# How did we select the issues
The repos are explained in [REPO_SELECTION.md](REPO_SELECTION.md). This file explains which issues of those repos are used in the experiment.

The final list is [data/selected_issues.csv](../data/selected_issues.csv) (134 issues), created by [select_issues.py](../scripts/select_issues.py).

## Terminology
SWE-bench calls each task an *instance*: a GitHub issue together with the pull request (PR) that fixed it. In this project "issue" and "instance" are the same thing. Each one is identified by its `instance_id`, which has the form `{owner}__{repo}-{PR number}` (for example `django__django-14404` is PR #14404 of django/django).

## What is selected

| Language | Source | Repos | Issues | How |
|---|---|---|---|---|
| Python | SWE-Bench Verified | django, sympy, sphinx | 50 | random sample with the 20 easy / 20 medium / 10 hard split |
| Go | SWE-Bench Multilingual | 5 | 42 | all of them |
| C/C++ | SWE-Bench Multilingual | 6 | 42 | all of them |

### Python
For each repo and difficulty bin, `select_issues.py` takes a random sample of the quota computed by [select_py_repos.py](../scripts/select_py_repos.py):

| Repo | Easy | Medium | Hard | Total |
|---|---|---|---|---|
| django/django | 7 | 7 | 4 | 18 |
| sympy/sympy | 7 | 7 | 3 | 17 |
| sphinx-doc/sphinx | 6 | 6 | 3 | 15 |

- The difficulty is the official `difficulty` field of Verified, a human estimate of the time needed to fix the issue (easy = `<15 min fix`, medium = `15 min - 1 hour`, hard = `1-4 hours` and `>4 hours`).
- The sample is random but **reproducible**: the pool is sorted by `instance_id` and sampled with a fixed seed (`SEED = 0`). Running the script again gives the same file.

### Go and C/C++
The Multilingual split has exactly 42 issues for each of the two languages, so no sampling is needed: every issue of the selected repos is kept (per-repo counts in [REPO_SELECTION.md](REPO_SELECTION.md)). Multilingual has no difficulty field, so the `difficulty` column is empty for these issues and no difficulty split is imposed.

## Columns of `selected_issues.csv`

| Column | Meaning |
|---|---|
| `language` | Python, Go or C/C++ |
| `repo` | `owner/repo`, matches the folders cloned by [clone_repos.py](../repos/clone_repos.py) |
| `instance_id` | Unique id of the issue. Use it to load the rest of the data |
| `difficulty` | easy / medium / hard (Python only) |
| `difficulty_label` | The original Verified label (Python only) |
| `base_commit` | Commit to check out: the code *before* the fix, where the agent starts |
| `created_at` | Date of the PR |
| `version` | Version of the repo, used by SWE-bench to pick the environment |
| `n_fail_to_pass` | Number of tests that fail before the fix and pass after it. The issue is solved when they all pass |
| `n_pass_to_pass` | Number of tests that passed before and must still pass |
| `pr_url` | The PR that fixed the issue, on GitHub |

The issue text, the gold patch and the test lists are not copied in the CSV. Load them from the dataset using `instance_id`:

```python
from datasets import load_dataset

rows = {}
for name in ["SWE-bench/SWE-bench_Verified", "SWE-bench/SWE-bench_Multilingual"]:
    for r in load_dataset(name, split="test"):
        rows[r["instance_id"]] = r

issue = rows["django__django-14404"]
issue["problem_statement"]   # the issue text given to the agent
issue["test_patch"]          # test changes, applied before running the tests
issue["FAIL_TO_PASS"]        # tests that must pass for the issue to count as solved
```

## How to use one issue
1. In the cloned repo, check out `base_commit`.
2. Give the agent `problem_statement` (not the gold `patch`, and not `test_patch`).
3. After the agent finishes, apply `test_patch` and run the tests.
4. The issue is solved if all `FAIL_TO_PASS` and `PASS_TO_PASS` tests pass.

## Reproduce
```
python3 scripts/select_py_repos.py   # repo ranking and quotas
python3 scripts/select_issues.py     # writes data/selected_issues.csv
```
