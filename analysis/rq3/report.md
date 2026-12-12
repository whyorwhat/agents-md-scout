# Statistical analysis of RQ3

RQ3 ([IDEA.md](../../docs/IDEA.md)): how accurate are the generated files (working commands, existing paths, repetition of the README), and which file features are linked to solving issues?

The analysis reuses the methods of Lecture 07 ([evaluation_lecture.md](../../evaluation_lecture.md)) as in RQ1 ([rq1/report.md](../rq1/report.md)) and RQ2 ([rq2/report.md](../rq2/report.md)), with the adjustments listed in §2.3. The results in §4 come from the scripts in this folder (§3), except the ones marked *(check)*, counted once from the scripts' CSV files.

**Status.** Done: existing paths, working commands (the commands of the file that the solver runs, from its trajectories), repetition of the README, length of the files, and the link between these features and solving the issues. Not measured: whether the commands that the solver never runs work, and the clarity and completeness of the files (an LLM-as-judge in IDEA.md); both are future work (§7).

## 1. Data

- **Generated files.** `data/generated_agents_md_cluster/ISSUE/AGENTS.md`: 134 files, one per issue, the file given to the agent in the condition `agents_md`. The generator (mini-swe-agent, bash only, GPT-6 Luna) wrote each file in the issue's SWE-bench image, at the issue's starting code, without seeing the issue. All files have the same four sections: Commands, Code map, Tests, Pitfalls.
- **Repositories.** The clones in `repos/` (one per repository), read at each issue's `base_commit` (field of [data/swebench_instances.jsonl](../../data/swebench_instances.jsonl)) with `git ls-tree` and `git show`: nothing is checked out, and all 134 base commits are in the clones.
- **Reference patch.** The files changed by the issue's reference fix (field `patch` of [data/swebench_instances.jsonl](../../data/swebench_instances.jsonl)), as in RQ2.
- **Runs.** [data/solver_runs_cluster/summary.csv](../../data/solver_runs_cluster/summary.csv), one row per run: 134 issues × 2 conditions × 3 runs = 804 runs (details in [rq1/report.md](../rq1/report.md) §1).
- **Trajectories.** The `trajectory.json` of every run, with the agent's commands and their outputs and exit codes, in the issue's SWE-bench image: the task environment. Nothing is run again.

## 2. Methods

### 2.1 From the lecture to this study

RQ3 has two parts.

- **A. Accuracy of the files.** There is one file per issue, and it exists only in the condition `agents_md`: there is no condition to compare with, so the measures of accuracy are only described (as in RQ2 for the measures that exist only with the file).
- **B. Features linked to solving.**
  - The GEE of slides 12–14, as in RQ1, with the interaction between the condition and a feature of the issue's file (`passed ~ model * feature`), as RQ1 does with the language (`model * language`). The interaction says whether the effect of the file on `passed` changes with the feature.
  - The Wilcoxon test and Cliff's delta of slides 31–34, which compare the Likert scores of the summaries of two LLMs. Here they compare a feature of the files of two groups of issues: those the file helped and those it hurt.

### 2.2 Analyses

| Part | Aspect | Measure per file | Analysis | Slides |
|---|---|---|---|---|
| A | Existing paths | `path_exists_share`: share of the listed paths that exist at the base commit | descriptive | — |
| | Existing symbols | `existing_symbols` / `listed_symbols`: the symbols named after a path (`sympy/core/basic.py:Basic`) that are in that file | descriptive | — |
| | Repetition of the README | `readme_overlap`: share of the file's word 4-grams that are in README and CONTRIBUTING (the 4-gram precision of BLEU); `readme_overlap_other`: the same with the other repositories (chance level); `commands_in_guides`: share of the listed commands in README and CONTRIBUTING | descriptive | 20 (BLEU) |
| | Length | `words`, `lines` | descriptive | — |
| | The code map covers the code to change | `lists_gold_file`: a listed path is a file of the reference patch (1/0) | descriptive | — |
| | Working commands | status of each listed command that the solver runs (works, broken, timeout, unclear), from the outcome of its executions in the trajectories | descriptive | — |
| B | Features and the effect of the file | `passed` per run, with `model * feature` for `words`, `readme_overlap`, `lists_gold_file` | logistic GEE | 12–14 |
| | Issues helped vs hurt | `words`, `readme_overlap` of the two groups' files | Wilcoxon test, Cliff's delta | 31–34 |
| | | `lists_gold_file` of the two groups' files | descriptive | — |

**Definitions** (in [extract_file_features.py](extract_file_features.py) and [wilcoxon_features.R](wilcoxon_features.R)):

- **The commands and paths listed in a file** are those of RQ2 ([rq2/report.md](../rq2/report.md) §2.2), extracted by the same functions ([rq2/extract_file_use.py](../rq2/extract_file_use.py)). A symbol or test after a path is removed (`tests/test_intl.py::test_x` is `tests/test_intl.py`).
- **A listed path exists** if it is a file or a folder of the repository at the issue's base commit.
- **A listed symbol exists** if a path is written with a symbol or a test after it (`src/t_string.c:setCommand`, `tests/test_intl.py::test_x`) and the symbol's last name appears, as a whole word, in that file at the base commit. Line numbers (`testscripts/commands/mod.txt:11`) are not symbols.
- **The guides** are the repository's documents for people at the base commit, README and CONTRIBUTING, in the root or in `.github/`: e.g. `README.rst` and `CONTRIBUTING.rst` in Django, `README.md` and `.github/CONTRIBUTING.md` in Caddy, `README.md` only in jq.
- **`readme_overlap`** is the 4-gram precision of BLEU (slide 20), with the file as the candidate and the guides as the reference: the share of the file's word 4-grams that are in the guides, each counted at most as many times as it appears in them. In the slide's example, 2 of the candidate's 3 four-grams are in the reference. Words are lower-case letters, digits and `_`, so Markdown and punctuation do not count. **`readme_overlap_other`** is the same measure with the guides of each other repository of the same language (mean over them). It is the overlap that common phrases (`go test`, `make check`) give by chance.
- **`commands_in_guides`** is the share of the file's listed commands that appear whole in the guides (spaces normalized).
- **`lists_gold_file`** is 1 if a listed path is a file of the reference patch. The generator did not see the issue, so this says whether its code map happens to cover the code to change.
- **Helped, hurt, unchanged.** For each issue, the solved runs out of 3 with the file and without it. **Helped**: more solved runs with the file. **Hurt**: fewer. **Unchanged**: the same number. The qualitative analysis uses a stricter pair, gained and lost: never solved without the file and solved at least once with it, or the reverse ([qualitative/report.md](../qualitative/report.md) §1).
- **The features of part B** are `words`, `readme_overlap` and `lists_gold_file`. `path_exists_share` is left out: 115 of the 134 files have all their paths existing, and the paths that do not exist are almost never wrong (§4.1), so there is nothing to relate. Whether the commands work is left out too: it is known only for the 21% of the commands that the solver runs, and it depends on the runs (which commands the agent runs, and what it has changed before), so it is not a feature of the file fixed before the runs.

### 2.3 Adjustments to the lecture

1. **3 runs instead of 10**, and the columns renamed to the lecture's (`task_id`, `model`, `run`, `passed`), as in RQ1.
2. **The interaction with a feature of the issue's file** in the GEE, in the place of the language of RQ1 (`model * language`), one model per feature. The continuous features (`words`, `readme_overlap`) are standardized over the 134 files, so that the interaction is per standard deviation and the features can be compared.
3. **A check with the language (not in the slides).** For `lists_gold_file`, also the model `passed ~ model * lists_gold_file + model * language` (Python as reference, as in RQ1), since that feature is more frequent in C/C++ and the effect of the file changes with the language in RQ1.
4. **Wilcoxon test and Cliff's delta on two groups of issues**, in the place of the scores of two LLMs (slide 32): the two groups are different issues, with no natural pairing, so the test is unpaired, as in the slide. The measure is a feature of the file, not a human score. `cliffs_delta` of the package `effectsize` (1.0.3) prints its result as "r (rank biserial)": for two independent samples it is the same number as Cliff's delta.
5. **Only the 4-gram precision of BLEU, as a measure of repetition.** In slide 20, BLEU-4 compares a candidate with a reference that says the same thing in about as many words; here the reference is the guides, which say much more, and the question is how much of the file is already in them. BLEU-4 multiplies the geometric mean of the 1- to 4-gram precisions by a brevity penalty; only the 4-gram precision is kept:
   - the guides are much longer than the files (median 1,925 words, up to 17,492, against about 550), so the brevity penalty would be 0.15 at the median and almost 0 for the longest guides: BLEU would measure the length of the README, not the repetition;
   - 36 files have no 4-gram in the guides, so for them the geometric mean, and BLEU, would be 0 whatever their 1- to 3-grams;
   - 1- and 2-grams are mostly common words (`the`, `test`, `go`, `make`): they measure a shared vocabulary rather than repeated text.

   The 4-gram precision also reads directly as a share of the file.
6. **Measures extracted by scripts (not in the lecture)**, from the files and the repositories, with heuristics (§2.2, §6).
7. **Descriptive tables (not in the slides):** the accuracy of the files per language and per repository, the share of runs solved with and without a gold file in the file's list, and the features per group of issues.

## 3. Scripts and how to run them

Run every script from the repository root. R 4.6.2, packages `readr`, `dplyr`, `geepack`, `effectsize`; Python 3, standard library only, and `git`. The extraction uses the functions of [rq2/extract_file_use.py](../rq2/extract_file_use.py) and [rq2/extract_exploration.py](../rq2/extract_exploration.py).

```
python3 analysis/rq3/extract_file_features.py
python3 analysis/rq3/extract_command_outcomes.py
Rscript analysis/rq3/file_accuracy.R
Rscript analysis/rq3/gee_features.R
Rscript analysis/rq3/wilcoxon_features.R
```

| Script | Analysis |
|---|---|
| [extract_file_features.py](extract_file_features.py) | measures each file against its repository at the base commit (also the length of the guides and the brevity penalty BLEU would apply, not used); writes [file_features.csv](file_features.csv) (one row per issue) and [missing_paths.csv](missing_paths.csv) (the listed paths that do not exist) |
| [extract_command_outcomes.py](extract_command_outcomes.py) | finds, in the trajectories of all the runs, the agent's commands that contain a command listed in the issue's file, and classifies each execution from its exit code and output; writes [command_executions.csv](command_executions.csv) (one row per execution) and [command_outcomes.csv](command_outcomes.csv) (one row per listed command, with its status), and prints the counts per class and status. It uses the functions of [qualitative/flipped_runs.py](../qualitative/flipped_runs.py) too |
| [file_accuracy.R](file_accuracy.R) | the accuracy of the files, overall, per language and per repository; the length of the guides and the brevity penalty BLEU would apply (§2.3) |
| [gee_features.R](gee_features.R) | logistic GEE `passed ~ model * feature`, one per feature; the check with `model * language`; the share of runs solved per condition and `lists_gold_file` |
| [wilcoxon_features.R](wilcoxon_features.R) | Wilcoxon test and Cliff's delta, issues helped vs hurt; the features per group; writes [issue_groups.csv](issue_groups.csv) |

## 4. Results

### 4.1 Accuracy of the files

| | Files | Words | Commands | Paths | Paths that exist | Files with all paths existing | Symbols that exist | `readme_overlap` | chance level | Commands in the guides | Files listing a gold file |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| All | 134 | 517 | 5.2 | 33.3 | 99.4% (4,438 of 4,466) | 115 (85.8%) | 227 of 227 | 0.59% | 0.03% | 3.5% | 56 (41.8%) |
| Python | 50 | 529 | 3.8 | 34.8 | 99.9% | 48 (96.0%) | all | 0.25% | 0.00% | 0.4% | 12 (24.0%) |
| Go | 42 | 520 | 6.1 | 30.0 | 99.0% | 34 (81.0%) | all | 1.02% | 0.07% | 4.4% | 15 (35.7%) |
| C/C++ | 42 | 502 | 5.9 | 34.9 | 99.0% | 33 (78.6%) | all | 0.56% | 0.01% | 6.3% | 29 (69.0%) |

Words, commands, paths and `readme_overlap` are means per file. The 28 listed paths that do not exist ([missing_paths.csv](missing_paths.csv)), read by hand:

| Kind | Paths | Example | Wrong? |
|---|---:|---|---|
| Built by the build, not in the repository | 8 | `src/redis-server`, `src/valkey-unit-tests` (Redis, Valkey) | no: they exist once the code is built, as the generator did |
| Names of Go tests | 8 | `TestMethods/MethodsFromTypes`, `TestCommands/mod` (Hugo) | no: not paths |
| Names of Redis test units | 6 | `unit/type/string`, for `./runtest --single unit/type/string` | no: not paths |
| Go module paths | 3 | `github.com/hashicorp/terraform`, `golang.org/x/net/internal/socket` | no: not paths of the repository |
| The generator's working folder | 3 | `/work/repo`, `/work/repo/django/contrib/admin` (2 Django files, 1 Hugo file) | yes: the agent's repository is in `/testbed` |

- **The paths are accurate.** 99.4% of the listed paths exist at the base commit, and 25 of the other 28 are not wrong paths: files built by the build, names of tests, Go module paths. The only errors are 3 paths to the generator's working folder `/work/repo`, which does not exist in the agent's container (`/testbed`). All 227 symbols named after a path are in their file. The generator was asked to list only paths that exist ([IDEA.md](../../docs/IDEA.md), Generator), and it did.
- **The files hardly repeat the README.** On average 0.59% of a file's 4-grams are in its repository's README and CONTRIBUTING, against 0.03% with the guides of the other repositories, and 3.5% of its commands are in them (most in Terraform, 27.7%, and jq, 23.2%). In Python almost nothing is repeated (0.25%, 0.4% of the commands). Almost all the content of the files is new with respect to the guides.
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

A listed command **works** if at least one of its executions is `ran` or `tests_fail`; it is **broken** if all of them are `not_run`, **timeout** if all are `timeout`, and **unclear** otherwise. Per language *(check)*:

| | Listed commands | Run by the solver | Work | Broken | Timeout | Unclear |
|---|---:|---:|---:|---:|---:|---:|
| All | 691 | 147 (21%) | 139 | 3 | 1 | 4 |
| Python | 188 | 24 (13%) | 24 | 0 | 0 | 0 |
| Go | 257 | 42 (16%) | 41 | 0 | 1 | 0 |
| C/C++ | 246 | 81 (33%) | 74 | 3 | 0 | 4 |

- **When the solver runs a command of the file, it works:** 139 of the 147 commands it runs, and 922 of the 983 executions (94%) are `ran` or `tests_fail`. The 147 commands come from the files of 85 of the 134 issues.
- **The 3 commands that do not work are all in jq**, and in the same way: the file assumes a build configured differently from the task image. `make check TESTS=tests/jqtest` (jq-2598, jq-2681) fails in all its 6 executions: the recursive `make` also enters `modules/oniguruma/test`, where it cannot create `tests/jqtest.log`. The files list it after a `./configure … --with-oniguruma=no`, which the agent does not run, and the generator ran it after that configure. In jq-2728 the file builds out of tree (`mkdir -p /tmp/jq-build && cd /tmp/jq-build && "$srcdir/configure" …`), which fails because the source folder of the image is already configured. The same `make check` in jq-2650 is `unclear` only because one of its executions cuts the output with `| tail -5`. This is the case `jq-2681` of the qualitative analysis ([qualitative/report.md](../qualitative/report.md) §4), which holds for jq in general.
- **One command is too slow for the solver:** `go test ./...` in Prometheus exceeds the solver's 60 seconds per command (the generator had 600).
- **The 4 unclear commands** are a build that fails in fmt-3863 (`cmake --build build -j2`, after the agent's change), the `make check` of jq-2650, and `autoreconf -i` and `./configure` in jq-2750, in a command whose final `make` fails.
- **Most failed executions are not a command that does not work:** the 78 `tests_fail` are tests that fail (before the fix, or the agent's own tests), and the 44 `error` are mostly build errors after the agent's change, tracebacks of the agent's code and wrong arguments (e.g. `--verbosity` without a value).
- **The solver runs few of the listed commands**, fewest in Python (13%): it runs the test command it knows (`python tests/runtests.py`, `pytest`) and not the other commands of the file. In C/C++ it runs a third of them, mostly the build and test commands (RQ2 §4.5).

### 4.2 Features and the effect of the file: GEE

GEE `passed ~ model * feature`, one per feature (134 issues, 804 runs). "OR of the file" is the odds ratio of `agents_md` vs `no_agents_md` at the mean of the feature (for `lists_gold_file`: when the file lists no gold file); "OR of the interaction" is how it is multiplied per standard deviation of the feature (or when the file lists a gold file).

| Feature | SD | OR of the file | Feature (no file) | p | Interaction | Std. err. | p | OR of the interaction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `words` | 50.8 words | 0.95 | −0.078 | 0.613 | −0.000 | 0.077 | 0.995 | 1.00 |
| `readme_overlap` | 0.0073 | 0.95 | +0.003 | 0.984 | +0.107 | 0.071 | 0.130 | 1.11 |
| `lists_gold_file` | — | 0.79 | −0.619 | 0.048 | +0.459 | 0.169 | 0.007 | 1.58 |
| `lists_gold_file`, with `model * language` | — | 0.66 (Python) | −0.704 | 0.042 | +0.459 | 0.202 | 0.023 | 1.58 |

Within-issue correlation: α = 0.66 in the three models (0.65 with the language).

Share of runs solved, by whether the file lists a gold file (descriptive):

| | Lists a gold file | Issues | no_agents_md | agents_md |
|---|---|---:|---:|---:|
| All | no | 78 | 56.4% | 50.4% |
| | yes | 56 | 41.1% | 46.4% |
| Python | no | 38 | 64.0% | 55.3% |
| | yes | 12 | 58.3% | 55.6% |
| Go | no | 27 | 43.2% | 43.2% |
| | yes | 15 | 15.6% | 22.2% |
| C/C++ | no | 13 | 61.5% | 51.3% |
| | yes | 29 | 47.1% | 55.2% |

- **Length and repetition of the README are not linked to the effect of the file** (interactions p = 0.995 and 0.130), nor to solving without it.
- **The file helps when its code map lists a file to change, and hurts when it does not.** With a gold file in the list, the runs solved go from 41.1% to 46.4% (OR of the file 1.24); without, from 56.4% to 50.4% (OR 0.79, p = 0.016). The interaction (OR 1.58, p = 0.007) is the only one below the threshold for the five tests of RQ3 (0.05 / 5 = 0.01).
- **Not an effect of the language.** With `model * language` the interaction is the same (+0.459), with a larger standard error (p = 0.023). The direction is the same in each language (table above): with a gold file listed, the file goes with more solved runs in Go and C/C++ and loses less in Python.
- **The issues whose file lists a gold file are harder** without the file (41.1% vs 56.4% solved; p = 0.048): the feature describes the issue too, not only the file (§6).

### 4.3 Issues helped vs hurt: Wilcoxon test and Cliff's delta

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
- **The difference in `readme_overlap` comes from the languages.** The files of the helped issues repeat more of the README (δ = 0.35, p = 0.045). However, 15 of the 24 hurt issues are in Python, whose files repeat the README least (median 0). Within C/C++ and Go, the files of the hurt issues have the larger overlap (medians 0.0060 vs 0.0044 and 0.0098 vs 0.0080). The GEE, which uses all the issues, finds no interaction (§4.2). So this is not a result, and with p > 0.01 it does not pass the threshold anyway.
- **Two thirds of the helped issues have a gold file in the file's list**, against less than a third of the hurt ones, in the same direction in each language: the pattern of the GEE (§4.2).

## 5. Summary

1. **The files are accurate where it was checked.** 99.4% of the listed paths exist and all the symbols do. The only wrong paths are 3 that point to the generator's working folder. Of the 147 listed commands that the solver runs, 139 work in the task environment; 3 do not, all in jq, and 1 exceeds the solver's 60-second limit. The other 544 listed commands are never run by the solver, so whether they work is not known (§6).
2. **The files hardly repeat the README:** 0.6% of their 4-grams and 3.5% of their commands are in README and CONTRIBUTING.
3. **Length and repetition of the README are not linked to whether the file helps.**
4. **The file helps when its code map happens to list a file to change.**
   - With a gold file listed: OR of the file 1.24. Without: 0.79.
   - Interaction OR 1.58 (p = 0.007), and p = 0.023 with the language in the model.
   - Two thirds of the helped issues have one, against less than a third of the hurt ones.
   - Since the generator does not see the issue, this suggests that a generic file is useful when it covers the code the issue touches, and does not help, or hurts, otherwise. The mechanism is not shown (§6).

## 6. Caveats

- **Working commands only where the solver runs them.** The measure covers the 147 listed commands (21%) that the solver runs; the other 544 are not checked. These are the commands the agent chooses, mostly the simple test commands, so the share that works may be higher than for all the listed commands. Running all of them in each issue's image was left out (§7).
- **Classes of the executions from rules, not checked by hand.** 745 of the 983 executions end with a pipe (`make check 2>&1 | tail`), whose exit code is that of the last program, so the class relies on the output: the last line, the messages of a command that cannot start, and the summaries of the test runners. An execution counts for every listed command in the agent's command, also when an earlier part of it failed and the listed command never ran (e.g. `autoreconf -i && ./configure … && make` in jq-2750). A command `works` if one execution works, so a command that works once and fails in other runs counts as working.
- **Existing is not correct.** A path that exists can still be described wrongly (e.g. as the place of a behavior that is elsewhere); a symbol is checked as a word in the file, not as a definition.
- **Repetition measured on exact 4-grams.** Paraphrases of the README are not caught. The guides are README and CONTRIBUTING only: other documentation (e.g. Django's `docs/internals/contributing/`) and configuration files (`Makefile`, `tox.ini`, `go.mod`, which IDEA.md mentions) are not compared.
- **The features are observed, not assigned.** `lists_gold_file` describes the issue too: whether its code is in files central enough for the generator to describe them. These issues are harder without the file (§4.2). The language was checked (§4.2); the repository was not, with too few issues per repository. In RQ2 the agent hardly follows the paths of the file ([rq2/report.md](../rq2/report.md) §4.5), so it is not shown that the file helps by pointing to the code to change. The qualitative analysis of the issues helped and hurt ([issue_groups.csv](issue_groups.csv)) can look at this.
- **Helped and hurt from 3 runs.** A difference of one solved run out of three can come from the non-determinism of the agent, so some issues are in the groups by chance. The GEE uses all the runs and does not depend on the groups.
- **Few issues.** 134 issues in the GEE, 21 and 24 in the Wilcoxon tests: only large effects can be found.
- **Many tests.** RQ3 has five tests (three interactions, two Wilcoxon tests). Only the interaction with `lists_gold_file` passes the stricter threshold 0.05 / 5 = 0.01, and it does not with the language in the model (p = 0.023).

## 7. Future work

- **The quality of the generated files in more detail.**
  - Run all the listed commands in each issue's image (the task environment), in the order of the file, with a time limit, to measure also the 544 commands that the solver never runs.
  - Score the clarity and completeness of the files with an LLM-as-judge and a fixed rubric (slides 37–38), validated by hand on a sample, with the agreement measured (Cohen's kappa in IDEA.md, not in the slides).
- **The qualitative analysis** ([qualitative/report.md](../qualitative/report.md)) reads the trajectories of the gained and lost issues, a stricter pair than helped and hurt (there, §1). The other helped and hurt issues are in [issue_groups.csv](issue_groups.csv), e.g. the helped issues whose file lists a gold file.
