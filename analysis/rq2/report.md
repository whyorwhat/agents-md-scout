# Statistical analysis of RQ2

RQ2 ([IDEA.md](../../docs/IDEA.md)): how does the file change the way the agent works (number of steps, exploration of the repo, running tests, and use of the commands and paths listed in the file)?

The analysis reuses the methods of Lecture 07 ([evaluation_lecture.md](../../evaluation_lecture.md)) as in RQ1 ([rq1/report.md](../rq1/report.md)), with the adjustments listed in §2.3. The results in §4 come from the scripts in this folder (§3), except the one marked *(check)*, computed once from the generated files.

**Status.** Done: number of steps, exploration of the repository, running the tests, when the agent reads AGENTS.md, use of the commands and paths listed in the file. To do: the manual checks of the classifications and of the extraction from the files (§7).

## 1. Data

- Source: [data/solver_runs_cluster/summary.csv](../../data/solver_runs_cluster/summary.csv), one row per run: 134 issues × 2 conditions × 3 runs = 804 runs (details in [rq1/report.md](../rq1/report.md) §1).
- `steps`: the model calls of a run. A run stops at 75 steps (`LimitsExceeded`): for those runs, 75 is a lower bound, not their real number of steps. Runs that end with `ContextWindowExceededError` stop before the limit.
- **Trajectories.** [extract_exploration.py](extract_exploration.py) reads the bash command of every step from each run's `trajectory.json` (41,821 commands) and writes [exploration.csv](exploration.csv), one row per run. Almost every step has exactly one command. A model call that returns no command is still a step (mini-swe-agent adds a "Tool call error" message), and so is the failed last call of a `ContextWindowExceededError` run: counted this way, the steps of every run match `summary.csv`. [extract_tests.py](extract_tests.py) reads the same commands, counting the steps in the same way, and writes [tests.csv](tests.csv); [extract_file_use.py](extract_file_use.py) reads them too and writes [file_use.csv](file_use.csv).
- **Generated files.** [extract_file_use.py](extract_file_use.py) reads the commands and paths listed in each issue's AGENTS.md (`data/generated_agents_md_cluster/ISSUE/AGENTS.md`, the file given to the agent) and writes them to [agents_md_items.csv](agents_md_items.csv): 2 to 14 commands and 16 to 52 paths per file. All files have the same four sections: Commands, Code map, Tests, Pitfalls.
- **Reference patch.** The files changed by the issue's reference fix (field `patch` of [data/swebench_instances.jsonl](../../data/swebench_instances.jsonl)), available for all 134 issues. They are the same target in both conditions, whatever the agent's own patch.

## 2. Methods

### 2.1 From the lecture to this study

As in RQ1: the two conditions take the place of the LLMs (`no_agents_md` as reference, `agents_md`), the issues the place of the tasks, and 3 runs the place of the 10 repetitions. The binary measures take the place of `passed` (slides 12–14), the continuous ones the place of CodeBLEU (slides 25–26).

### 2.2 Analyses

| Aspect | Measure per run | Analysis | Slides |
|---|---|---|---|
| Steps | `steps` | gaussian GEE | 25–26 |
| Exploration: finding the code to change | `reached_gold`: a command names a file of the reference patch (1/0) | logistic GEE | 12–14 |
| | `first_gold_step`: the step of the first such command, on the runs that reach one | gaussian GEE | 25–26 |
| Exploration: amount | `explore_share`: share of the steps that only explore | gaussian GEE | 25–26 |
| Running the tests | `ran_tests`: the agent ran the repository's tests at least once (1/0) | logistic GEE | 12–14 |
| | `test_steps`: the steps that run the repository's tests | gaussian GEE | 25–26 |
| Use of the file: reading it (runs with the file) | `first_agents_md_step`: the step of the first read of AGENTS.md; `read_before_gold`: whether it comes before the first command naming a file of the reference patch | descriptive | — |
| Use of the file: its commands (both conditions) | `ran_listed_command`: the agent ran at least one command listed in the issue's file (1/0) | logistic GEE | 12–14 |
| Use of the file: its paths (both conditions) | `path_share`: share of the paths listed in the issue's file that the agent names | gaussian GEE | 25–26 |
| All | the same measures per language (and per repository for the tests and the commands of the file) | descriptive | — |

RQ2 compares the conditions on several measures of behavior. To keep the number of tests low, each measure gets one test, the GEE on all the issues; the measures per language are only described. Measures that exist only with the file (e.g. whether the agent reads AGENTS.md) are described, with no test, since there is no condition to compare them with.

**Definitions** (in [extract_exploration.py](extract_exploration.py) and [extract_tests.py](extract_tests.py)):

- **A command names a file** of the reference patch if it contains the file's path from the repository root, as a whole path (e.g. `sed -n '1,50p' /testbed/django/forms/models.py`, `grep -n x django/forms/models.py`, or an edit of the file). A file that appears only in the output of a command (e.g. `grep -r` over the repository) is not named.
- **A step only explores** if all its commands are read-only: `grep`, `find`, `ls`, `cat`, `head`, `tail`, `sed` and `awk` without `-i`, `wc`, `git log/show/diff/status/grep/…`, `xargs` or `find -exec` with a read-only command, and the like, with no redirection to a file. Running code (`python`, `go`, `make`, compilers, test runners), editing, writing files, `git checkout/stash/apply` and the submission are not exploration.
- **The steps that read AGENTS.md** (a read-only command naming it) are left out of `explore_share` and are not counted in `first_gold_step`: the prompt with the file asks to read it first, so that step is not a search. `first_agents_md_step` is the first of them, counted from the first model call as `steps`: step 1 is the agent's first call.
- **A step runs the repository's tests** if one of its commands runs the repository's test runner or test suite: `pytest`, `python -m pytest/unittest`, `tox`; Django's `tests/runtests.py`, Sympy's `bin/test`; `go test`; `make test/check`, `ctest`; Redis's and Valkey's `runtest`; jq's `tests/*test` and MicroPython's `tests/run-tests.py`; the test binaries of the C/C++ builds (`format-test`, `test-udt_cpp11`); and Python code that calls the test runner (`sympy.test(...)`, `pytest.main(...)`) or imports a test function from the repository's test modules. A test the agent adds to the repository and runs with its runner counts. The scripts the agent writes to reproduce the issue (e.g. `python /tmp/test_fix.py`) are not the repository's tests, and the prompt asks for them in both conditions.
- **The commands listed in a file** are, in its sections Commands and Tests, the lines of the shell code blocks (```` ```sh ````, ```` ```bash ````) and the inline code spans that start like a command (`./`, `make`, `go`, `python`, `ctest`, `cmake`, a variable assignment, …), with at least two words. The bodies of heredoc scripts and their first line (e.g. `python3 - <<'PY'`) are left out, and so is the one code block in another language (```` ```go ````). **The agent ran a listed command** if one of its commands contains it whole, with the same words (spaces normalized): `cd /testbed && make check TESTS=tests/jqtest 2>&1 | tail` contains `make check TESTS=tests/jqtest`, and also `make check`. So a listed command also counts when the agent adds arguments after it (e.g. a test name after `python tests/runtests.py`), but not when it changes its words (`go test .` is not in `go test ./caddyconfig`).
- **The paths listed in a file** are the inline code spans of the whole file that contain a `/` and no space, `*` or `://`, without temporary paths (`/tmp/…`) and Go comments (`//go:generate`); a leading `/testbed/` or `./`, a trailing `/` and a symbol or test named after the path are removed (e.g. `caddyconfig/caddyfile/lexer.go`, `modules/caddyhttp`; `sympy/core/basic.py:Basic` and `tests/test_intl.py::test_x` are `sympy/core/basic.py` and `tests/test_intl.py`). **The agent names a listed path** as it names a file of the reference patch (above). A folder counts as named also when the agent names a path inside it.
- **In both conditions** the measures of the file use the same issue's file: without the file they count the listed commands and paths that the agent uses anyway, which is the baseline. The commands that name AGENTS.md are left out (reading the file is not using what it lists).

### 2.3 Adjustments to the lecture

1. **3 runs instead of 10**, and the columns renamed to the lecture's (`task_id`, `model`, `run`), as in RQ1. `task_id` is the issue, as in slide 13 (slide 25 calls it `task_uid`).
2. **Measures extracted from the trajectories (not in the lecture).** The GEEs are those of the slides; the measures come from a heuristic classification of the commands (§2.2), to be checked by hand (§7).
3. **`first_gold_step` only on the runs that reach a file of the reference patch:** the others have no such step.
4. **Descriptive tables (not in the slides):** the measures per language (and per repository for the tests), the share of runs stopped by the step limit, the share of runs that read AGENTS.md and when they first read it. The step of the first read exists only with the file, so it has no condition to compare with and no test.
5. **No test per language**, unlike RQ1 (see §2.2).
6. **A measure of the file in the condition without it.** The commands and paths of the file are counted also in the runs without the file, with the same issue's file, so that the GEE compares the use of the file's content with what the agent does anyway.

## 3. Scripts and how to run them

Run every script from the repository root. R 4.6.2, packages `readr`, `dplyr`, `geepack`; Python 3, standard library only.

```
Rscript analysis/rq2/gee_steps.R
python3 analysis/rq2/extract_exploration.py
Rscript analysis/rq2/gee_exploration.R
Rscript analysis/rq2/agents_md_reading.R
python3 analysis/rq2/extract_tests.py
Rscript analysis/rq2/gee_tests.R
python3 analysis/rq2/extract_file_use.py
Rscript analysis/rq2/gee_file_use.R
```

| Script | Analysis |
|---|---|
| [gee_steps.R](gee_steps.R) | gaussian GEE on the steps; mean steps and share of runs stopped by the limit, overall and per language |
| [extract_exploration.py](extract_exploration.py) | reads the commands of every run; writes [exploration.csv](exploration.csv) (one row per run) and [exploration_check.csv](exploration_check.csv) (100 commands drawn at random, to check the classification by hand) |
| [gee_exploration.R](gee_exploration.R) | logistic GEE on `reached_gold`, gaussian GEEs on `first_gold_step` and `explore_share`; the measures per language |
| [agents_md_reading.R](agents_md_reading.R) | when the agent first reads AGENTS.md, overall and per language (descriptive) |
| [extract_tests.py](extract_tests.py) | finds the steps that run the repository's tests; writes [tests.csv](tests.csv) (one row per run) and [tests_check.csv](tests_check.csv) (50 commands classified as running the tests and 50 commands that run code but are not, to check the classification by hand) |
| [gee_tests.R](gee_tests.R) | logistic GEE on `ran_tests`, gaussian GEE on `test_steps`; the measures per language and per repository |
| [extract_file_use.py](extract_file_use.py) | extracts the commands and paths listed in each file, writes them to [agents_md_items.csv](agents_md_items.csv), and finds those used in each run of both conditions; writes [file_use.csv](file_use.csv) (one row per run) |
| [gee_file_use.R](gee_file_use.R) | logistic GEE on `ran_listed_command`, gaussian GEE on `path_share`; the measures per language and per repository |

## 4. Results

### 4.1 Number of steps

Gaussian GEE, `steps ~ model` (the intercept is the mean number of steps without the file, the coefficient the difference with the file):

| | Estimate | Std. err. | p |
|---|---:|---:|---:|
| (Intercept) | 51.963 | 1.506 | <0.001 |
| agents_md | −0.002 | 0.775 | 0.997 |

Within-issue correlation: α = 0.73.

Mean steps per run and share of runs stopped by the step limit (descriptive):

| | Runs | Mean steps, no_agents_md | agents_md | At the limit, no_agents_md | agents_md |
|---|---:|---:|---:|---:|---:|
| All | 402 | 52.0 | 52.0 | 26.1% | 25.1% |
| Python | 150 | 49.0 | 51.7 | 20.0% | 26.7% |
| Go | 126 | 51.9 | 49.9 | 31.7% | 23.8% |
| C/C++ | 126 | 55.5 | 54.4 | 27.8% | 24.6% |

(Runs per condition.)

- On all the issues the file does not change the number of steps: 52.0 with and without it (p = 0.997).
- By language the differences follow the pattern of RQ1: in Python the file goes with more steps (+2.7) and more runs stopped by the limit (20.0% → 26.7%); in Go and C/C++ with fewer steps and fewer runs at the limit. These differences are not tested.

### 4.2 Exploration of the repository

GEE, one per measure:

| Measure | Intercept | agents_md | Std. err. | p | OR |
|---|---:|---:|---:|---:|---:|
| `reached_gold` (logistic) | 3.399 | 0.270 | 0.192 | 0.160 | 1.31 |
| `first_gold_step` (gaussian, runs that reached it) | 5.213 | +0.375 | 0.215 | 0.081 | — |
| `explore_share` (gaussian) | 0.560 | −0.012 | 0.005 | 0.017 | — |

Within-issue correlation: α = 0.74, 0.48 and 0.70. `first_gold_step` uses 132 issues: in 2 issues no run of either condition named a file of the reference patch.

The measures per run (descriptive):

| | Reached the reference patch, no_agents_md | agents_md | First step on it, no_agents_md | agents_md | Share of exploration steps, no_agents_md | agents_md | Runs that read AGENTS.md |
|---|---:|---:|---:|---:|---:|---:|---:|
| All | 96.8% | 97.5% | 4.87 | 5.38 | 0.560 | 0.548 | 49.8% |
| Python | 98.7% | 98.7% | 4.66 | 4.68 | 0.505 | 0.497 | 38.7% |
| Go | 91.3% | 93.7% | 5.84 | 7.06 | 0.599 | 0.582 | 46.0% |
| C/C++ | 100% | 100% | 4.23 | 4.63 | 0.585 | 0.574 | 66.7% |

- **Finding the code to change.** With and without the file, almost every run names a file of the reference patch (97%), and early: in the median run at the third step. The file changes neither whether the agent gets there (OR 1.31, p = 0.160) nor how soon (+0.4 steps, p = 0.081). Locating the code is not where the agent struggles, so the code map of the file has little room to help.
- **Amount of exploration.** With the file the share of exploration steps drops from 0.560 to 0.548 (p = 0.017): 1.2 percentage points, about 0.6 of the ~51 steps of a run. It drops a little in every language. The difference is statistically significant but small.
- **Reading AGENTS.md.** Only half of the runs with the file read it (§4.4).

### 4.3 Running the tests

GEE, one per measure:

| Measure | Intercept | agents_md | Std. err. | p | OR |
|---|---:|---:|---:|---:|---:|
| `ran_tests` (logistic) | 1.146 | 0.739 | 0.148 | <0.001 | 2.09 |
| `test_steps` (gaussian) | 3.679 | +0.415 | 0.174 | 0.017 | — |

Within-issue correlation: α = 0.41 and 0.52.

The measures per run (descriptive):

| | Ran the tests, no_agents_md | agents_md | Steps running the tests, no_agents_md | agents_md |
|---|---:|---:|---:|---:|
| All | 75.9% | 86.8% | 3.68 | 4.09 |
| Python | 92.7% | 97.3% | 5.21 | 5.39 |
| Go | 84.1% | 88.1% | 3.99 | 4.60 |
| C/C++ | 47.6% | 73.0% | 1.54 | 2.04 |

Ran the tests, per repository (runs per condition):

| Language | Repository | Runs | no_agents_md | agents_md |
|---|---|---:|---:|---:|
| Python | django/django | 54 | 98.1% | 100% |
| | sphinx-doc/sphinx | 45 | 86.7% | 95.6% |
| | sympy/sympy | 51 | 92.2% | 96.1% |
| Go | caddyserver/caddy | 42 | 81.0% | 88.1% |
| | gin-gonic/gin | 24 | 87.5% | 100% |
| | gohugoio/hugo | 21 | 95.2% | 100% |
| | hashicorp/terraform | 15 | 73.3% | 53.3% |
| | prometheus/prometheus | 24 | 83.3% | 87.5% |
| C/C++ | fmtlib/fmt | 33 | 63.6% | 81.8% |
| | jqlang/jq | 27 | 44.4% | 81.5% |
| | micropython/micropython | 15 | 33.3% | 40.0% |
| | nlohmann/json | 3 | 100% | 100% |
| | redis/redis | 36 | 41.7% | 80.6% |
| | valkey-io/valkey | 12 | 33.3% | 41.7% |

- **The file makes the agent run the repository's tests more often:** from 75.9% to 86.8% of the runs, with twice the odds (OR 2.09, p < 0.001). This is the strongest effect of the file in RQ2, and it stays significant against any correction for the number of tests.
- **The effect comes mostly from C/C++** (47.6% → 73.0%), and there from jq (44% → 81%), Redis (42% → 81%) and fmt (64% → 82%), whose test commands are not the obvious ones (`make check` after the build, `./runtest --single`, `ctest` in a build folder). *(check)* Every generated file of the C/C++ repositories names its test runner (jq 9/9, Redis 12/12, fmt 11/11, Valkey 4/4, MicroPython 5/5), yet the runs that run the tests grow much less in MicroPython (33% → 40%) and Valkey (33% → 42%). In Python and Go most runs already run the tests without the file (93% and 84%), with standard runners. Terraform is the only repository with fewer runs that run the tests with the file (11 → 8 of 15).
- **The runs also spend a few more steps on the tests** (+0.4 steps, p = 0.017), out of about 52.
- **Running the tests does not translate into solving more issues:** in C/C++, where the agent runs the tests much more often with the file, pass@1 goes only from 0.516 to 0.540, not a significant difference ([rq1/report.md](../rq1/report.md) §4).

### 4.4 When the agent reads AGENTS.md

Runs with the file (descriptive; the counts after "Read" are among the runs that read it):

| | Runs | Read | At step 1 | By step 3 | Median step | After step 10 | Before naming a file of the reference patch |
|---|---:|---:|---:|---:|---:|---:|---:|
| All | 402 | 200 (49.8%) | 30 | 154 | 2 | 31 | 155 |
| Python | 150 | 58 (38.7%) | 17 | 43 | 2 | 14 | 42 |
| Go | 126 | 58 (46.0%) | 6 | 44 | 3 | 9 | 44 |
| C/C++ | 126 | 84 (66.7%) | 7 | 67 | 2 | 8 | 69 |

Step of the first read, runs that read it:

| Step | 1 | 2 | 3 | 4–5 | 6–10 | >10 |
|---|---:|---:|---:|---:|---:|---:|
| Runs | 30 | 92 | 32 | 6 | 9 | 31 |

- **Half of the runs never read the file**, although the prompt asks to read it first: 61% of the runs in Python, 54% in Go, 33% in C/C++.
- **The runs that read it mostly do so early**, but rarely first: 30 of 200 at step 1, 154 by step 3, typically after one or two commands of their own (124 runs at step 2 or 3). At step 1 the count is by step: in 9 of those 30 runs the first step has two commands, and the file is read by the second.
- **The file arrives in time to guide the search:** 155 of the 200 runs read it before naming any file of the reference patch. So the file does not fail to help the agent find the code (§4.2) because it is read too late, but because the agent finds the code early by itself.
- **31 runs first read it after step 10**, when the agent may be stuck (e.g. looking for how to run the tests): candidates for the qualitative analysis.

### 4.5 Use of the commands and paths listed in the file

GEE, one per measure (in both conditions, with the same issue's file):

| Measure | Intercept | agents_md | Std. err. | p | OR |
|---|---:|---:|---:|---:|---:|
| `ran_listed_command` (logistic) | −1.440 | 1.220 | 0.161 | <0.001 | 3.39 |
| `path_share` (gaussian) | 0.0691 | +0.0054 | 0.0021 | 0.012 | — |

Within-issue correlation: α = 0.50 and 0.77.

The measures per run (descriptive; "share of commands" is the share of the file's listed commands that the agent ran):

| | Ran a listed command, no_agents_md | agents_md | Share of commands, no_agents_md | agents_md | Share of paths named, no_agents_md | agents_md |
|---|---:|---:|---:|---:|---:|---:|
| All | 19.2% | 44.5% | 0.045 | 0.128 | 0.069 | 0.075 |
| Python | 22.7% | 34.0% | 0.062 | 0.096 | 0.059 | 0.069 |
| Go | 27.8% | 42.9% | 0.058 | 0.095 | 0.063 | 0.061 |
| C/C++ | 6.3% | 58.7% | 0.012 | 0.199 | 0.087 | 0.096 |

Ran a listed command, per repository (runs per condition):

| Language | Repository | Runs | no_agents_md | agents_md |
|---|---|---:|---:|---:|
| Python | django/django | 54 | 63.0% | 70.4% |
| | sphinx-doc/sphinx | 45 | 0% | 15.6% |
| | sympy/sympy | 51 | 0% | 11.8% |
| Go | caddyserver/caddy | 42 | 23.8% | 42.9% |
| | gin-gonic/gin | 24 | 62.5% | 79.2% |
| | gohugoio/hugo | 21 | 19.0% | 23.8% |
| | hashicorp/terraform | 15 | 6.7% | 33.3% |
| | prometheus/prometheus | 24 | 20.8% | 29.2% |
| C/C++ | fmtlib/fmt | 33 | 0% | 63.6% |
| | jqlang/jq | 27 | 22.2% | 85.2% |
| | micropython/micropython | 15 | 0% | 66.7% |
| | nlohmann/json | 3 | 0% | 0% |
| | redis/redis | 36 | 0% | 44.4% |
| | valkey-io/valkey | 12 | 16.7% | 33.3% |

- **The agent uses the file's commands.** With the file, 44.5% of the runs run at least one of its commands, against 19.2% that run them anyway without it: 3.4 times the odds (p < 0.001), the largest effect in RQ2. Since only half of the runs with the file read it (§4.4), the share among the runs that read it is higher.
- **Above all in C/C++** (6.3% → 58.7%): without the file the agent almost never writes these commands (0% in fmt, MicroPython and Redis), with it more than half of the runs do. In Python and Go part of the listed commands are the ones the agent runs anyway (`python tests/runtests.py` in Django, `go test ./...`), so the baseline is higher and the increase smaller. This matches the tests (§4.3): the file is used for how to build and test the repository, where that is not obvious.
- **The agent does not follow the file's code map.** The share of the listed paths that the agent names grows from 6.9% to 7.5%: statistically significant (p = 0.012), but about 0.2 of the ~33 paths of a file. As for the exploration (§4.2), the agent finds the code it needs by itself.

## 5. Summary

1. **Steps.** The generated AGENTS.md does not change the number of steps of a run (GEE: −0.002 steps, p = 0.997).
2. **By language** (descriptive), the same direction as the cost in RQ1: more steps and more runs at the limit in Python, fewer in Go and C/C++.
3. **Exploration.** The file does not help the agent find the code to change, which it finds early anyway (97% of the runs, by the third step in the median run). It slightly lowers the share of exploration steps (−1.2 points, p = 0.017).
4. **Tests.** The file makes the agent run the repository's tests more often (75.9% → 86.8% of the runs, OR 2.09, p < 0.001), above all in C/C++ (47.6% → 73.0%), where the test commands are less obvious. It does not make it solve more issues.
5. **The file is often ignored:** half of the runs with the file never read it, fewer in Python (39%) than in C/C++ (67%). The runs that read it do so early (median step 2) and, in 155 of 200, before reaching the code to change.
6. **The file is used as a manual of commands, not as a map.** The agent runs the file's commands (19.2% → 44.5% of the runs, OR 3.39, p < 0.001; in C/C++ 6.3% → 58.7%), but does not follow its code map (paths named 6.9% → 7.5%).

## 6. Caveats

- **Step limit.** About a quarter of the runs stop at 75 steps, so the mean underestimates the steps those runs would have needed; read it with the share of runs at the limit.
- **Context window.** Runs that end with `ContextWindowExceededError` stop early, with fewer steps; they are 21 with the file and 10 without it ([rq1/report.md](../rq1/report.md) §1), which lowers the mean steps with the file.
- **The effect of the file is the effect of offering it.** The conditions are compared as assigned: half of the runs with the file never read it, so any effect of reading the file is diluted. Comparing the runs that read it with those that did not would not be a fair test: the agent chooses whether to read it, so the two groups may differ for other reasons. That comparison can only be described (use of the file, §7). The design choice behind it, and a first description for the solved issues, are in [rq1/report.md](../rq1/report.md) §2.4.
- **Tokens per step (hypothesis).** In Python the file adds 13% of input tokens (RQ1) but only 5.5% of steps (49.0 → 51.7), so the input tokens per step grow too. A possible reason is that the file, once read, stays in the context of every later call; but only 39% of the Python runs with the file read it, so this can explain only part of it. To check.
- **Ceiling.** 97% of the runs reach a file of the reference patch (100% in C/C++), so `reached_gold` leaves little room for an effect, and its within-issue correlation is estimated poorly (α = 0.74 with a standard error of 1.69).
- **GEE intercept and raw mean.** For `first_gold_step` the issues have different numbers of runs (only the runs that reached the patch), so the GEE weighs them differently from the raw mean: its intercept (5.21) is not the raw mean without the file (4.87). The difference between the conditions is what to read.
- **Heuristic measures.** The classification of the commands and the match of the paths are heuristics. A command that names a file by a path relative to another folder (e.g. `cd /testbed/django/forms && cat models.py`) is missed, so `reached_gold` and `first_gold_step` slightly underestimate the contact with the reference patch, in both conditions alike. 11 commands that could not be split into words (unbalanced quotes) count as not exploration. A first reading of the 100 commands of [exploration_check.csv](exploration_check.csv) found no misclassified command; the manual check to report is still to do (§7).
- **Test detection.** The runners are recognized per repository (§2.2), so a run of the tests through an unusual command (e.g. a shell script that calls the runner) is missed. The rule was refined after a first look at a sample, which showed missed Sympy tests run from Python code (`sympy.test(...)`, test functions imported from the repository); [tests_check.csv](tests_check.csv) was drawn again after that. In a first reading, its 50 commands classified as running the tests are all correct, and its 50 other commands show no missed run; the manual check to report is still to do (§7).
- **Extraction from the files.** The commands and paths of the files are read from Markdown with heuristics (§2.2). A few extracted commands are fragments of multi-line scripts (e.g. `tmp=$(mktemp -d /tmp/hugo-smoke.XXXXXX)`), which an agent hardly ever runs whole; bare file names without a folder (e.g. `caddy.go`) are not counted as paths. A listed command counts as run also when the agent adds arguments after it, so a short listed command (`make check`, `go test ./...`) is matched more easily: the baseline without the file absorbs this, since the same match applies to both conditions. The extracted items are in [agents_md_items.csv](agents_md_items.csv), to check against the files (§7).
- **The condition is the file and a prompt line.** With the file, the prompt's first step says that AGENTS.md describes "how to build it and run its tests" ([solver/README.md](../../solver/README.md)). Even an agent that does not open the file reads that line, so part of the effects (e.g. on running the tests) may come from it rather than from the file.
- **Many tests.** RQ2 has eight tests. `ran_tests` and `ran_listed_command` (p < 0.001) pass even the stricter threshold 0.05 / 8 ≈ 0.006; `explore_share`, `test_steps` (p = 0.017) and `path_share` (p = 0.012) do not.

## 7. Still to do

- **Check the classifications by hand:** fill the column `correct` (1/0) of [exploration_check.csv](exploration_check.csv) and [tests_check.csv](tests_check.csv) and report the share of correct classifications.
- **Check the extraction from the files by hand:** for a sample of files (e.g. 10), compare the commands and paths of [agents_md_items.csv](agents_md_items.csv) with the AGENTS.md.
- **Possible extension (postponed): the runs that read AGENTS.md against those that did not**, each compared with the runs without the file of the same issue (descriptive, since the agent chooses whether to read it). It would show whether the effects come from reading the file or also from the prompt line.
- **Possible extension (postponed): editing the files of the reference patch.** Whether the agent's final patch (`patch.diff`) changes a file of the reference patch (a first count: 255 of 402 runs without the file, 247 with it; about 90% of the runs that produce a patch), and the step at which the agent first edits such a file (a first count: median step 19 in both conditions). The second measure is fragile: many edits go through a Python script written in `/tmp` and run a step later, and the first edit is not the change that solves the issue.
