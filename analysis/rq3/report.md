# Statistical analysis of RQ3

RQ3 ([IDEA.md](../../docs/IDEA.md)): how accurate are the generated files (working commands, existing paths, repetition of the README), and which file features are linked to solving issues?

The analysis reuses the methods of Lecture 07 ([evaluation_lecture.md](../../evaluation_lecture.md)) as in RQ1 ([rq1/report.md](../rq1/report.md)) and RQ2 ([rq2/report.md](../rq2/report.md)), with the adjustments listed in §2.3. The results in §4 come from the scripts in this folder (§3), except the ones marked *(check)*, counted once from the scripts' CSV files.

**Status.** Done: existing paths, working commands (the commands of the file that the solver runs, from its trajectories), repetition of the README, length of the files, the link between these features and solving the issues, and the measures of RQ2 and RQ3 on the runs of the issues gained and lost. Not done: reading the trajectories of the gained and lost issues (§7). Not measured: whether the commands that the solver never runs work, and the clarity and completeness of the files (an LLM-as-judge in IDEA.md); both are future work (§7).

## 1. Data

- **Generated files.** `data/generated_agents_md_cluster/ISSUE/AGENTS.md`: 134 files, one per issue, the file given to the agent in the condition `agents_md`. The generator (mini-swe-agent, bash only, GPT-6 Luna) wrote each file in the issue's SWE-bench image, at the issue's starting code, without seeing the issue. All files have the same four sections: Commands, Code map, Tests, Pitfalls.
- **Repositories.** The clones in `repos/` (one per repository), read at each issue's `base_commit` (field of [data/swebench_instances.jsonl](../../data/swebench_instances.jsonl)) with `git ls-tree` and `git show`: nothing is checked out, and all 134 base commits are in the clones.
- **Reference patch.** The files changed by the issue's reference fix (field `patch` of [data/swebench_instances.jsonl](../../data/swebench_instances.jsonl)), as in RQ2.
- **Runs.** [data/solver_runs_cluster/summary.csv](../../data/solver_runs_cluster/summary.csv), one row per run: 134 issues × 2 conditions × 3 runs = 804 runs (details in [rq1/report.md](../rq1/report.md) §1).
- **Trajectories.** The `trajectory.json` of every run, with the agent's commands and their outputs and exit codes, in the issue's SWE-bench image: the task environment. Nothing is run again.

## 2. Methods

### 2.1 From the lecture to this study

RQ3 has two parts, and a closer look at the clearest cases of the second.

- **A. Accuracy of the files.** There is one file per issue, and it exists only in the condition `agents_md`: there is no condition to compare with, so the measures of accuracy are only described (as in RQ2 for the measures that exist only with the file).
- **B. Features linked to solving.** The Wilcoxon test and Cliff's delta of slides 31–34, which compare the Likert scores of the summaries of two LLMs. Here they compare a feature of the files of two groups of issues: those the file helped and those it hurt.
- **C. A closer look at the gained and lost issues.** The issues where the file makes the difference between never solving the issue and solving it at least once, a subset of the helped and hurt ones. For their runs, the measures of RQ2 and RQ3 are put side by side, to show what changes with the file and which trajectories to read. Descriptive only: 9 and 11 issues are too few for a test.

### 2.2 Analyses

| Part | Aspect | Measure per file | Analysis | Slides |
|---|---|---|---|---|
| A | Existing paths | `path_exists_share`: share of the listed paths that exist at the base commit | descriptive | — |
| | Existing symbols | `existing_symbols` / `listed_symbols`: the symbols named after a path (`sympy/core/basic.py:Basic`) that are in that file | descriptive | — |
| | Repetition of the README | `readme_overlap`: share of the file's word 4-grams that are in README and CONTRIBUTING (the 4-gram precision of BLEU); `commands_in_guides`: share of the listed commands in README and CONTRIBUTING | descriptive | 20 (BLEU) |
| | Length | `words`, `lines` | descriptive | — |
| | The code map covers the code to change | `lists_gold_file`: a listed path is a file of the reference patch (1/0) | descriptive | — |
| | Working commands | status of each listed command that the solver runs (works, broken, timeout, unclear), from the outcome of its executions in the trajectories | descriptive | — |
| B | Issues helped vs hurt | `words`, `readme_overlap` of the two groups' files | Wilcoxon test, Cliff's delta | 31–34 |
| | | `lists_gold_file` of the two groups' files | descriptive | — |
| C | Issues gained and lost | for each run: read the file, ran its commands and their outcome, reached a gold file, stopped at the step limit | descriptive | — |

**Definitions** (in [extract_file_features.py](extract_file_features.py) and [wilcoxon_features.R](wilcoxon_features.R)):

- **The commands and paths listed in a file** are those of RQ2 ([rq2/report.md](../rq2/report.md) §2.2), extracted by the same functions ([rq2/extract_file_use.py](../rq2/extract_file_use.py)). A symbol or test after a path is removed (`tests/test_intl.py::test_x` is `tests/test_intl.py`).
- **A listed path exists** if it is a file or a folder of the repository at the issue's base commit.
- **A listed symbol exists** if a path is written with a symbol or a test after it (`src/t_string.c:setCommand`, `tests/test_intl.py::test_x`) and the symbol's last name appears, as a whole word, in that file at the base commit. Line numbers (`testscripts/commands/mod.txt:11`) are not symbols.
- **The guides** are the repository's documents for people at the base commit, README and CONTRIBUTING, in the root or in `.github/`: e.g. `README.rst` and `CONTRIBUTING.rst` in Django, `README.md` and `.github/CONTRIBUTING.md` in Caddy, `README.md` only in jq.
- **`readme_overlap`** is the 4-gram precision of BLEU (slide 20), with the file as the candidate and the guides as the reference: the share of the file's word 4-grams that are in the guides, each counted at most as many times as it appears in them. In the slide's example, 2 of the candidate's 3 four-grams are in the reference. Words are lower-case letters, digits and `_`, so Markdown and punctuation do not count.
- **`commands_in_guides`** is the share of the file's listed commands that appear whole in the guides (spaces normalized).
- **`lists_gold_file`** is 1 if a listed path is a file of the reference patch. The generator did not see the issue, so this says whether its code map happens to cover the code to change.
- **Helped, hurt, unchanged.** For each issue, the solved runs out of 3 with the file and without it. **Helped**: more solved runs with the file. **Hurt**: fewer. **Unchanged**: the same number.
- **Gained and lost** (part C). An issue is solved in a condition if at least one of its 3 runs is solved. **Gained**: never solved without the file, solved at least once with it. **Lost**: solved at least once without the file, never with it. Every gained issue is helped and every lost issue is hurt: the other 12 helped issues go from 1 to 2 or from 2 to 3 solved runs (6 each), the other 13 hurt issues from 3 to 2 (10), from 3 to 1 (2) or from 2 to 1 (1). Part B wants as many issues as possible in each group, for its test; part C keeps the cases where the file makes the difference between solving the issue and not solving it at all, few enough to read their trajectories. The helped and hurt issues that are not gained or lost are solved in both conditions, so a difference of one run there says less about the file.
- **The features of part B** are `words`, `readme_overlap` and `lists_gold_file`. `path_exists_share` is left out: 115 of the 134 files have all their paths existing, and the paths that do not exist are almost never wrong (§4.1), so there is nothing to relate. Whether the commands work is left out too: it is known only for the 21% of the commands that the solver runs, and it depends on the runs (which commands the agent runs, and what it has changed before), so it is not a feature of the file fixed before the runs.

### 2.3 Adjustments to the lecture

1. **3 runs instead of 10**, and the columns renamed to the lecture's (`task_id`, `model`, `run`, `passed`), as in RQ1.
2. **Wilcoxon test and Cliff's delta on two groups of issues**, in the place of the scores of two LLMs (slide 32): the two groups are different issues, with no natural pairing, so the test is unpaired, as in the slide. The measure is a feature of the file, not a human score. `cliffs_delta` of the package `effectsize` (1.0.3) prints its result as "r (rank biserial)": for two independent samples it is the same number as Cliff's delta.
3. **Only the 4-gram precision of BLEU, as a measure of repetition.** In slide 20, BLEU-4 compares a candidate with a reference that says the same thing in about as many words; here the reference is the guides, which say much more, and the question is how much of the file is already in them. BLEU-4 multiplies the geometric mean of the 1- to 4-gram precisions by a brevity penalty; only the 4-gram precision is kept:
   - the guides are much longer than the files (median 1,925 words, up to 17,492, against about 550), so the brevity penalty would be 0.15 at the median and almost 0 for the longest guides: BLEU would measure the length of the README, not the repetition;
   - 36 files have no 4-gram in the guides, so for them the geometric mean, and BLEU, would be 0 whatever their 1- to 3-grams;
   - 1- and 2-grams are mostly common words (`the`, `test`, `go`, `make`): they measure a shared vocabulary rather than repeated text.

   The 4-gram precision also reads directly as a share of the file.
4. **Measures extracted by scripts (not in the lecture)**, from the files and the repositories, with heuristics (§2.2, §6).
5. **Descriptive tables (not in the slides):** the accuracy of the files per language and per repository, and the features per group of issues.

## 3. Scripts and how to run them

Run every script from the repository root, in this order, after the scripts of RQ2. R 4.6.2, packages `readr`, `dplyr`, `effectsize`; Python 3, standard library only, and `git`. The extraction uses the functions of [rq2/extract_file_use.py](../rq2/extract_file_use.py) and [rq2/extract_exploration.py](../rq2/extract_exploration.py); `flipped_runs.py` also reads the CSV files of RQ2 (`exploration.csv`, `tests.csv`, `file_use.csv`).

```
python3 analysis/rq3/extract_file_features.py
python3 analysis/rq3/extract_command_outcomes.py
Rscript analysis/rq3/file_accuracy.R
Rscript analysis/rq3/wilcoxon_features.R
Rscript analysis/rq3/flipped_issues.R
python3 analysis/rq3/flipped_runs.py
```

| Script | Analysis |
|---|---|
| [extract_file_features.py](extract_file_features.py) | measures each file against its repository at the base commit (also the length of the guides and the brevity penalty BLEU would apply, not used); writes [file_features.csv](file_features.csv) (one row per issue) and [missing_paths.csv](missing_paths.csv) (the listed paths that do not exist) |
| [extract_command_outcomes.py](extract_command_outcomes.py) | finds, in the trajectories of all the runs, the agent's commands that contain a command listed in the issue's file, and classifies each execution from its exit code and output; writes [command_executions.csv](command_executions.csv) (one row per execution) and [command_outcomes.csv](command_outcomes.csv) (one row per listed command, with its status), and prints the counts per class and status |
| [file_accuracy.R](file_accuracy.R) | the accuracy of the files, overall, per language and per repository; the length of the guides and the brevity penalty BLEU would apply (§2.3) |
| [wilcoxon_features.R](wilcoxon_features.R) | Wilcoxon test and Cliff's delta, issues helped vs hurt; the features per group; writes [issue_groups.csv](issue_groups.csv) |
| [flipped_issues.R](flipped_issues.R) | finds the gained and lost issues; for each one, the solved runs out of 3 in each condition and which runs; writes [flipped_issues.csv](flipped_issues.csv) |
| [flipped_runs.py](flipped_runs.py) | for the 120 runs of these issues (6 per issue), writes [flipped_runs.csv](flipped_runs.csv), one row per run with the measures of RQ2 and RQ3 (§4.3), and [flipped_listed_commands.csv](flipped_listed_commands.csv), the rows of [command_executions.csv](command_executions.csv) of these issues, with their set; prints the counts of §4.3 per set and per issue |
| [plots/gold_file_by_group.R](plots/gold_file_by_group.R) | figure of the report: share of the issues helped, unchanged and hurt whose file lists a gold file, per language (`ggplot2`); writes `report/figures/rq3_gold_file.pdf` |

## 4. Results

### 4.1 Accuracy of the files

| | Files | Words | Commands | Paths | Paths that exist | Files with all paths existing | Symbols that exist | `readme_overlap` | Commands in the guides | Files listing a gold file |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 134 | 517 | 5.2 | 33.3 | 99.4% (4,438 of 4,466) | 115 (85.8%) | 227 of 227 | 0.59% | 3.5% | 56 (41.8%) |
| Python | 50 | 529 | 3.8 | 34.8 | 99.9% | 48 (96.0%) | all | 0.25% | 0.4% | 12 (24.0%) |
| Go | 42 | 520 | 6.1 | 30.0 | 99.0% | 34 (81.0%) | all | 1.02% | 4.4% | 15 (35.7%) |
| C/C++ | 42 | 502 | 5.9 | 34.9 | 99.0% | 33 (78.6%) | all | 0.56% | 6.3% | 29 (69.0%) |

Words, commands, paths and `readme_overlap` are means per file. The 28 listed paths that do not exist ([missing_paths.csv](missing_paths.csv)), read by hand:

| Kind | Paths | Example | Wrong? |
|---|---:|---|---|
| Built by the build, not in the repository | 8 | `src/redis-server`, `src/valkey-unit-tests` (Redis, Valkey) | no: they exist once the code is built, as the generator did |
| Names of Go tests | 8 | `TestMethods/MethodsFromTypes`, `TestCommands/mod` (Hugo) | no: not paths |
| Names of Redis test units | 6 | `unit/type/string`, for `./runtest --single unit/type/string` | no: not paths |
| Go module paths | 3 | `github.com/hashicorp/terraform`, `golang.org/x/net/internal/socket` | no: not paths of the repository |
| The generator's working folder | 3 | `/work/repo`, `/work/repo/django/contrib/admin` (2 Django files, 1 Hugo file) | yes: the agent's repository is in `/testbed` |

- **The paths are accurate.** 99.4% of the listed paths exist at the base commit, and 25 of the other 28 are not wrong paths: files built by the build, names of tests, Go module paths. The only errors are 3 paths to the generator's working folder `/work/repo`, which does not exist in the agent's container (`/testbed`). All 227 symbols named after a path are in their file. The generator was asked to list only paths that exist ([IDEA.md](../../docs/IDEA.md), Generator), and it did.
- **The files hardly repeat the README.** On average 0.59% of a file's 4-grams are in its repository's README and CONTRIBUTING (median 0.45%, at most 3.5%), and 36 of the 134 files share no 4-gram with them: a file repeats 3 four-word sequences of the guides at the median, and 22 at most (gin-gonic__gin-1805). 3.5% of its commands are in the guides (most in Terraform, 27.7%, and jq, 23.2%). In Python almost nothing is repeated (0.25%, 0.4% of the commands). Almost all the content of the files is new with respect to the guides.
- **The files have similar lengths:** 380 to 658 words (median 514), 28 to 86 lines. The generator's prompt gives every file the same four sections.
- **The code map covers the code to change in 42% of the files:** 69% in C/C++, 36% in Go, 24% in Python. Since the generator does not see the issue, this depends on whether the issue's code is among the parts of the repository the file describes.

**Working commands.** When the solver runs a command listed in the issue's file, does it work in the task environment? An execution is a command of the agent that contains a listed command whole, as in RQ2 ([rq2/report.md](../rq2/report.md) §2.2), in the runs of both conditions: whether a command works depends on the environment, not on the condition. Each execution gets a class from its exit code and its output ([extract_command_outcomes.py](extract_command_outcomes.py)):

| Class | Meaning | With the file | Without | All |
|---|---|---:|---:|---:|
| `ran` | exit code 0 and no error on the last line of the output | 574 | 270 | 844 |
| `tests_fail` | the output has the summary of a test runner, with failing tests: the runner ran | 65 | 13 | 78 |
| `error` | another failure: a build error, a traceback, a wrong argument, which may come from what the agent changed | 37 | 7 | 44 |
| `not_run` | the command could not start or do its job: a missing program or file, no make rule, a failed `configure`, a file the test harness cannot create | 11 | 0 | 11 |
| `timeout` | the command did not finish within the solver's limit of 60 seconds per command | 4 | 2 | 6 |
| All | | 691 | 292 | 983 |

A listed command **works** if at least one of its executions is `ran` or `tests_fail`; it is **broken** if all of them are `not_run`, **timeout** if all are `timeout`, and **unclear** otherwise. Per language ([file_accuracy.R](file_accuracy.R)):

| | Listed commands | Run by the solver | Work | Broken | Timeout | Unclear |
|---|---:|---:|---:|---:|---:|---:|
| All | 691 | 147 (21%) | 139 | 3 | 1 | 4 |
| Python | 188 | 24 (13%) | 24 | 0 | 0 | 0 |
| Go | 257 | 42 (16%) | 41 | 0 | 1 | 0 |
| C/C++ | 246 | 81 (33%) | 74 | 3 | 0 | 4 |

- **When the solver runs a command of the file, it works:** 139 of the 147 commands it runs, and 922 of the 983 executions (94%) are `ran` or `tests_fail`. The 147 commands come from the files of 85 of the 134 issues.
- **The 3 commands that do not work are all in jq**, and in the same way: the file assumes a build configured differently from the task image. `make check TESTS=tests/jqtest` (jq-2598, jq-2681) fails in all its 6 executions: the recursive `make` also enters `modules/oniguruma/test`, where it cannot create `tests/jqtest.log`. The files list it after a `./configure … --with-oniguruma=no`, which the agent does not run, and the generator ran it after that configure. In jq-2728 the file builds out of tree (`mkdir -p /tmp/jq-build && cd /tmp/jq-build && "$srcdir/configure" …`), which fails because the source folder of the image is already configured. The same `make check` in jq-2650 is `unclear` only because one of its executions cuts the output with `| tail -5`. jq-2681 is also one of the gained issues (§4.3): the command does not prevent the gain.
- **One command is too slow for the solver:** `go test ./...` in Prometheus exceeds the solver's 60 seconds per command (the generator had 600).
- **The 4 unclear commands** are a build that fails in fmt-3863 (`cmake --build build -j2`, after the agent's change), the `make check` of jq-2650, and `autoreconf -i` and `./configure` in jq-2750, in a command whose final `make` fails.
- **Most failed executions are not a command that does not work:** the 78 `tests_fail` are tests that fail (before the fix, or the agent's own tests), and the 44 `error` are mostly build errors after the agent's change, tracebacks of the agent's code and wrong arguments (e.g. `--verbosity` without a value).
- **The solver runs few of the listed commands**, fewest in Python (13%): it runs the test command it knows (`python tests/runtests.py`, `pytest`) and not the other commands of the file. In C/C++ it runs a third of them, mostly the build and test commands (RQ2 §4.5).

### 4.2 Issues helped vs hurt: Wilcoxon test and Cliff's delta

Issues: 21 helped, 24 hurt, 89 unchanged ([issue_groups.csv](issue_groups.csv)).

| Feature | Median, helped | Median, hurt | W | p | Cliff's δ [95% CI] | Magnitude (slide 34) |
|---|---:|---:|---:|---:|---|---|
| `words` | 508 | 506.5 | 253.5 | 0.982 | 0.01 [−0.32, 0.33] | negligible |
| `readme_overlap` | 0.0049 | 0 | 339 | 0.045 | 0.35 [0.02, 0.61] | medium |

Files listing a gold file (descriptive):

| | Helped | Hurt | Unchanged |
|---|---:|---:|---:|
| All | 14 of 21 (67%) | 7 of 24 (29%) | 35 of 89 (39%) |
| Python | 2 of 6 | 4 of 15 | 6 of 29 |
| Go | 3 of 6 | 0 of 3 | 12 of 33 |
| C/C++ | 9 of 9 | 3 of 6 | 17 of 27 |

- **The length does not differ** between the files of the issues helped and hurt (δ = 0.01).
- **The difference in `readme_overlap` comes from the languages.** The files of the helped issues repeat more of the README (δ = 0.35, p = 0.045). However, 15 of the 24 hurt issues are in Python, whose files repeat the README least (median 0). Within C/C++ and Go, the files of the hurt issues have the larger overlap (medians 0.0060 vs 0.0044 and 0.0098 vs 0.0080). So this is not a result.
- **Two thirds of the helped issues have a gold file in the file's list**, against less than a third of the hurt ones, and the direction is the same in each language.

### 4.3 A closer look at the gained and lost issues

20 of the 134 issues change result: 9 gained, 11 lost ([flipped_issues.csv](flipped_issues.csv)).

| Set | Python | Go | C/C++ | All |
|---|---:|---:|---:|---:|
| Gained | 5 | 2 | 2 | 9 |
| Lost | 8 | 2 | 1 | 11 |

**Gained** (solved runs out of 3, and which runs):

| Language | Issue | Without the file | With the file | Runs solved with the file |
|---|---|---:|---:|---|
| C/C++ | fmtlib__fmt-2457 | 0 | 2 | 1, 3 |
| C/C++ | jqlang__jq-2681 | 0 | 1 | 1 |
| Go | caddyserver__caddy-4774 | 0 | 1 | 1 |
| Go | caddyserver__caddy-5995 | 0 | 1 | 2 |
| Python | django__django-14053 | 0 | 1 | 3 |
| Python | django__django-14534 | 0 | 1 | 2 |
| Python | django__django-16315 | 0 | 2 | 2, 3 |
| Python | sphinx-doc__sphinx-9591 | 0 | 2 | 1, 3 |
| Python | sympy__sympy-13878 | 0 | 1 | 3 |

**Lost:**

| Language | Issue | Without the file | With the file | Runs solved without the file |
|---|---|---:|---:|---|
| C/C++ | fmtlib__fmt-3750 | 1 | 0 | 3 |
| Go | caddyserver__caddy-6051 | 1 | 0 | 1 |
| Go | gohugoio__hugo-12204 | 1 | 0 | 3 |
| Python | django__django-13121 | 1 | 0 | 2 |
| Python | django__django-13297 | 2 | 0 | 1, 2 |
| Python | django__django-13401 | 1 | 0 | 1 |
| Python | django__django-15503 | 1 | 0 | 2 |
| Python | sphinx-doc__sphinx-8056 | 2 | 0 | 1, 2 |
| Python | sphinx-doc__sphinx-8548 | 1 | 0 | 3 |
| Python | sphinx-doc__sphinx-9258 | 2 | 0 | 1, 2 |
| Python | sympy__sympy-20916 | 1 | 0 | 1 |

- **Mostly a change of one run.** 14 of the 20 issues change by one solved run out of three, which can come from the non-determinism of the agent. Only 6 change by two runs: `fmt-2457`, `django-16315` and `sphinx-9591` gained; `django-13297`, `sphinx-8056` and `sphinx-9258` lost. No issue goes from 0 to 3 or from 3 to 0.
- **The lost issues are mostly in Python** (8 of 11), as in RQ1, where the file goes with fewer solved runs in Python ([rq1/report.md](../rq1/report.md)).

**Their runs.** [flipped_runs.csv](flipped_runs.csv) has one row per run:

| Group | Columns | Source |
|---|---|---|
| Result | `resolved`, `exit_status`, `steps` | summary.csv |
| Reading the file | `first_agents_md_step` (empty if never) | RQ2, exploration.csv |
| Running the tests | `ran_tests` | RQ2, tests.csv |
| Commands of the file | `listed_commands`, `used_commands` | RQ2, file_use.csv |
| | `listed_command_runs`, and the executions per class: `ran`, `tests_fail`, `error`, `not_run`, `timeout` | RQ3, command_executions.csv (§4.1) |
| The file to change | `lists_gold_file`: the file lists a file of the reference patch | RQ3, file_features.csv |
| | `reached_gold`, `first_gold_step`, `read_before_gold` | RQ2, exploration.csv |

As in RQ2, the runs without the file use the same issue's file as a baseline, and `read_before_gold` is 1 also when the agent reads the file and never names a gold file. In the counts below, "after reading the file" also requires `reached_gold` = 1.

Per set and condition (runs; "after reading the file": runs that read AGENTS.md before naming a gold file):

| Set | Condition | Solved | Read the file | Run its commands | Reach a gold file | …after reading the file | At the step limit |
|---|---|---:|---:|---:|---:|---:|---:|
| Gained | no_agents_md | 0 of 27 | — | 5 | 24 | — | 16 |
| | agents_md | 12 of 27 | 14 | 12 | 26 | 10 | 9 |
| Lost | no_agents_md | 14 of 33 | — | 9 | 32 | — | 11 |
| | agents_md | 0 of 33 | 20 | 11 | 32 | 16 | 23 |

The executions of a command of the file in these runs, per class (no execution is `timeout`):

| Set | Condition | Executions | `ran` | `tests_fail` | `error` | `not_run` |
|---|---|---:|---:|---:|---:|---:|
| Gained | no_agents_md | 20 | 17 | 3 | 0 | 0 |
| | agents_md | 50 | 41 | 5 | 1 | 3 |
| Lost | no_agents_md | 69 | 62 | 3 | 4 | 0 |
| | agents_md | 82 | 64 | 13 | 5 | 0 |

- **The file to change is found anyway.** In every group, almost all runs name a file of the reference patch (24 to 32 of 27 to 33), with or without the file. The change of result comes mostly after that: in the fix, or in running out of steps.
- **The runs of the lost issues with the file run out of steps.** 23 of 33 stop at the step limit, against 11 of 33 without the file; in the gained issues it is the reverse (9 against 16 of 27). A run at the limit is rarely solved, so this partly restates the result: what to read is what fills the steps. For example, in `django-15503` the agent runs the file's test command (`python tests/runtests.py`) 42 times in its 3 runs with the file, against 21 without; in `sphinx-9258`, `sympy-20916` and `hugo-12204` every run with the file stops at the limit.
- **Not every gain can come from the content of the file.** 4 of the 12 solved runs with the file never read it: `fmt-2457` run 1, `caddy-4774` run 1, `django-14534` run 2, `sympy-13878` run 3. In `caddy-4774` and `django-14534` no run with the file reads it. These gains come from chance or, at most, from the prompt line that mentions the file.
- **Candidates for "the file guides the agent to the right file"**: solved runs that read the file before naming a file of the reference patch that the file lists.
  - `jq-2681` run 1: reads the file at step 1, names the gold file at step 4.
  - `django-16315` run 2: steps 3 and 7.
  - `sphinx-9591` runs 1 and 3 read the file at steps 2 and 1 but reach the gold file only at steps 23 and 25, so the link is weaker there.

  Only the trajectory says whether the agent followed the file's code map or found the file with its own search.
- **The commands of the file work.** 184 of the 221 executions ([flipped_listed_commands.csv](flipped_listed_commands.csv)) are `ran` and 24 are `tests_fail`: the runner ran and tests failed, before the fix or in the agent's own tests (`FAILED (failures=1)`, `1 failed, 44 passed`). The 10 `error` all come from what the agent adds to the command, none from the command of the file: arguments (3: `--settings=tests.…` → `No module named 'tests'`, `--verbosity` without a value), test files it writes and runs with the runner (2), a `| grep` on the output that hides the summary of failing tests (3, in `django-15503`) or finds nothing (1), and a test that raises an error (1). More executions end with failing tests in the lost issues with the file (13 of 82) than in the other groups; whether they are tests that fail before the fix or after a wrong fix is in the trajectories.
- **Only one command does not work, in `jq-2681`:** its 3 `not_run` executions. The file gives `make check TESTS=tests/jqtest` after the build line `./configure --with-oniguruma=no --disable-valgrind --disable-docs`, which the agent never runs, so the command fails in all 3 runs with the file (§4.1; the exit code is 0 because of `| tail`). In run 1, the only one solved, the agent then runs the test script directly (`tests/jqtest`, step 65), which works: the command does not prevent the gain.

## 5. Summary

1. **The files are accurate where it was checked.** 99.4% of the listed paths exist and all the symbols do. The only wrong paths are 3 that point to the generator's working folder. Of the 147 listed commands that the solver runs, 139 work in the task environment; 3 do not, all in jq, and 1 exceeds the solver's 60-second limit. The other 544 listed commands are never run by the solver, so whether they work is not known (§6).
2. **The files hardly repeat the README:** 0.6% of their 4-grams and 3.5% of their commands are in README and CONTRIBUTING.
3. **Length and repetition of the README are not linked to whether the file helps:** the files of the issues helped and hurt have the same length, and the difference in repetition comes from the languages.
4. **The file helps when its code map happens to list a file to change.** Two thirds of the helped issues have one, against less than a third of the hurt ones, in every language. Since the generator does not see the issue, this suggests that a generic file is useful when it covers the code the issue touches, and does not help, or hurts, otherwise. This is descriptive, with no test, and the mechanism is not shown (§6).
5. **In the gained and lost issues the file changes how the run ends, not whether the agent finds the code to change.** Almost all their runs name a file of the reference patch in both conditions. The runs of the lost issues with the file stop at the step limit twice as often as without it (23 against 11 of 33), and 4 of the 12 solved runs of the gained issues never read the file. The commands of the file work in these runs, except one in jq-2681.

## 6. Caveats

- **Working commands only where the solver runs them.** The measure covers the 147 listed commands (21%) that the solver runs; the other 544 are not checked. These are the commands the agent chooses, mostly the simple test commands, so the share that works may be higher than for all the listed commands. Running all of them in each issue's image was left out (§7).
- **Classes of the executions from rules, not checked by hand.** 745 of the 983 executions end with a pipe (`make check 2>&1 | tail`), whose exit code is that of the last program, so the class relies on the output: the last line, the messages of a command that cannot start, and the summaries of the test runners. An execution counts for every listed command in the agent's command, also when an earlier part of it failed and the listed command never ran (e.g. `autoreconf -i && ./configure … && make` in jq-2750). A command `works` if one execution works, so a command that works once and fails in other runs counts as working.
- **Existing is not correct.** A path that exists can still be described wrongly (e.g. as the place of a behavior that is elsewhere); a symbol is checked as a word in the file, not as a definition.
- **Repetition measured on exact 4-grams.** Paraphrases of the README are not caught. The guides are README and CONTRIBUTING only: other documentation (e.g. Django's `docs/internals/contributing/`) and configuration files (`Makefile`, `tox.ini`, `go.mod`, which IDEA.md mentions) are not compared.
- **The features are observed, not assigned.** `lists_gold_file` describes the issue too: whether its code is in files central enough for the generator to describe them. The comparison does not control for the language: files that list a gold file are more frequent in C/C++ (69%) than in Python (24%), although the direction is the same in each language (§4.2). In RQ2 the agent hardly follows the paths of the file ([rq2/report.md](../rq2/report.md) §4.5), so it is not shown that the file helps by pointing to the code to change. §4.3 finds only 3 candidate cases among the gained issues; only their trajectories can show it.
- **Helped and hurt from 3 runs.** A difference of one solved run out of three can come from the non-determinism of the agent, so some issues are in the groups by chance.
- **Few issues.** 21 helped and 24 hurt issues in the Wilcoxon tests: only large effects can be found.
- **Gained and lost, measured but not read.** §4.3 puts side by side measures computed by rules, as in the rest of RQ3; nobody read the trajectories, so it shows where to look, not why the result changes.

## 7. Future work

- **The quality of the generated files in more detail.**
  - Run all the listed commands in each issue's image (the task environment), in the order of the file, with a time limit, to measure also the 544 commands that the solver never runs.
  - Score the clarity and completeness of the files with an LLM-as-judge and a fixed rubric (slides 37–38), validated by hand on a sample, with the agreement measured (Cohen's kappa in IDEA.md, not in the slides).
- **Read the trajectories of the gained and lost issues** (§4.3), starting from the 6 issues that change by two runs, `jq-2681`, the candidates for guidance, and the lost runs that stop at the step limit. Note when the file guides the agent to the right file ([IDEA.md](../../docs/IDEA.md) "Analysis": whether agents "open the listed files/folders"). The other helped and hurt issues are in [issue_groups.csv](issue_groups.csv), e.g. the helped issues whose file lists a gold file.
