# Qualitative analysis: issues whose result changes with the file

The qualitative analysis ([IDEA.md](../../docs/IDEA.md) "Analysis") looks in detail at the issues whose result changes with the file: those solved only with it and those solved only without it. This report:
- lists them (§3);
- gathers, for each of their runs, what RQ2 and RQ3 already measure, among them the outcome of the commands of the file that the agent runs (§4).

The aim of §4 is to show which trajectories to open and where to look in them. Reading them is still to do (§5).

## 1. Data and definitions

- Source: [data/solver_runs_cluster/summary.csv](../../data/solver_runs_cluster/summary.csv), one row per run: 134 issues × 2 conditions × 3 runs (details in [rq1/report.md](../rq1/report.md) §1). For §4, the trajectories of the runs (`trajectory.json`) and the measures of [RQ2](../rq2/report.md) and [RQ3](../rq3/report.md).
- **An issue is solved in a condition** if at least one of its 3 runs is solved.
- **Gained:** never solved without the file, solved at least once with it.
- **Lost:** solved at least once without the file, never with it.
- **Gained and lost, against helped and hurt of RQ3** ([rq3/report.md](../rq3/report.md) §4.2). RQ3 groups the issues by any difference in the solved runs out of 3: **helped**, more solved runs with the file (21 issues); **hurt**, fewer (24). Gained and lost are their subsets in which the issue goes from never solved to solved at least once, or the reverse: every gained issue is helped, every lost issue is hurt. The other 12 helped issues go from 1 to 2 or from 2 to 3 solved runs (6 each); the other 13 hurt issues from 3 to 2 (10), from 3 to 1 (2) or from 2 to 1 (1). The two definitions serve two purposes:
  - RQ3 compares the features of the files of two groups with a test, so it wants as many issues as possible in each group;
  - the qualitative analysis follows the schema of [IDEA.md](../../docs/IDEA.md) "Analysis": an issue whose result goes from 0 (not solved without the file) to 1 (solved with it), and the reverse. It looks for the cases where the file makes the difference between solving the issue and not solving it at all, and keeps them few enough to read their trajectories. The issues that are helped or hurt but not gained or lost are solved in both conditions, so a difference of one run there says less about the file.
- **An execution of a command of the file** and **its class** are those of RQ3 ([rq3/report.md](../rq3/report.md) §4.1, [command_executions.csv](../rq3/command_executions.csv)): a command of the agent that contains a command listed in the issue's file, as in RQ2, also in the runs without the file, with the same issue's file. Each execution is one of:
  - `ran`: exit code 0 and no error on the last line of the output;
  - `tests_fail`: the test runner ran and reported failing tests;
  - `error`: another failure (a build error, a traceback, a wrong argument), which may come from what the agent changed;
  - `not_run`: the command could not start or do its job (a missing program or file, no make rule, a failed `configure`, a file the test harness cannot create);
  - `timeout`: it exceeded the solver's 60 seconds per command.

  `ran` and `tests_fail` mean that the command worked; `not_run` and `timeout` that it did not.

## 2. Scripts and how to run them

Run them from the repository root, in this order, after the scripts of RQ2 and RQ3 (R, packages `readr`, `dplyr`; Python 3, standard library only). `flipped_runs.py` uses the CSV files of RQ2 and RQ3, among them [rq3/command_executions.csv](../rq3/command_executions.csv), written by [rq3/extract_command_outcomes.py](../rq3/extract_command_outcomes.py).

```
Rscript analysis/qualitative/flipped_issues.R
python3 analysis/qualitative/flipped_runs.py
```

| Script | What it does |
|---|---|
| [flipped_issues.R](flipped_issues.R) | finds the two sets; for each issue, the solved runs out of 3 in each condition and which runs; writes [flipped_issues.csv](flipped_issues.csv) |
| [flipped_runs.py](flipped_runs.py) | for the 120 runs of these issues (6 per issue), writes [flipped_runs.csv](flipped_runs.csv), one row per run (§4), and [flipped_listed_commands.csv](flipped_listed_commands.csv), the executions of a command of the file of these issues (the rows of RQ3's command_executions.csv, with the set of the issue): step, listed command, the agent's command, exit code, last lines of the output, class. Prints the counts of §4 per set and per issue |

## 3. The two sets

20 of the 134 issues change result: 9 gained, 11 lost.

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

## 4. The runs of these issues

[flipped_runs.csv](flipped_runs.csv) has one row per run.

| Group | Columns | Source |
|---|---|---|
| Result | `resolved`, `exit_status`, `steps` | summary.csv |
| Reading the file | `first_agents_md_step` (empty if never) | RQ2, exploration.csv |
| Running the tests | `ran_tests` | RQ2, tests.csv |
| Commands of the file | `listed_commands`, `used_commands` | RQ2, file_use.csv |
| | `listed_command_runs`, and the executions per class: `ran`, `tests_fail`, `error`, `not_run`, `timeout` | RQ3, command_executions.csv |
| The file to change | `lists_gold_file`: the file lists a file of the reference patch | RQ3, file_features.csv |
| | `reached_gold`, `first_gold_step`, `read_before_gold` | RQ2, exploration.csv |

As in RQ2, `read_before_gold` is 1 also when the agent reads the file and never names a gold file. In the counts below, "after reading the file" also requires `reached_gold` = 1.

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

What the table suggests to look for:

- **The file to change is found anyway.** In every group, almost all runs name a file of the reference patch (24 to 32 of 27 to 33), with or without the file. The change of result comes mostly after that: in the fix, or in running out of steps.
- **The runs of the lost issues with the file run out of steps.** 23 of 33 stop at the step limit, against 11 of 33 without the file; in the gained issues it is the reverse (9 against 16 of 27). A run at the limit is rarely solved, so this partly restates the result: what to read is what fills the steps. For example, in `django-15503` the agent runs the file's test command (`python tests/runtests.py`) 42 times in its 3 runs with the file, against 21 without; in `sphinx-9258`, `sympy-20916` and `hugo-12204` every run with the file stops at the limit.
- **Not every gain can come from the content of the file.** 4 of the 12 solved runs with the file never read it: `fmt-2457` run 1, `caddy-4774` run 1, `django-14534` run 2, `sympy-13878` run 3. In `caddy-4774` and `django-14534` no run with the file reads it. These gains come from chance or, at most, from the prompt line that mentions the file.
- **Candidates for "the file guides the agent to the right file"**: solved runs that read the file before naming a file of the reference patch that the file lists.
  - `jq-2681` run 1: reads the file at step 1, names the gold file at step 4.
  - `django-16315` run 2: steps 3 and 7.
  - `sphinx-9591` runs 1 and 3 read the file at steps 2 and 1 but reach the gold file only at steps 23 and 25, so the link is weaker there.

  Only the trajectory says whether the agent followed the file's code map or found the file with its own search.
- **The commands of the file work.** 184 of the 221 executions ([flipped_listed_commands.csv](flipped_listed_commands.csv)) are `ran` and 24 are `tests_fail`: the runner ran and tests failed, before the fix or in the agent's own tests (`FAILED (failures=1)`, `1 failed, 44 passed`). The 10 `error` all come from what the agent adds to the command, none from the command of the file: arguments (3: `--settings=tests.…` → `No module named 'tests'`, `--verbosity` without a value), test files it writes and runs with the runner (2), a `| grep` on the output that hides the summary of failing tests (3, in `django-15503`) or finds nothing (1), and a test that raises an error (1). More executions end with failing tests in the lost issues with the file (13 of 82) than in the other groups; whether they are tests that fail before the fix or after a wrong fix is in the trajectories.
- **Only one command does not work, in `jq-2681`:** its 3 `not_run` executions.
  - The file gives `make check TESTS=tests/jqtest` to run one test module, after the build line `./configure --with-oniguruma=no --disable-valgrind --disable-docs`.
  - The agent never runs `./configure`.
  - In all 3 runs with the file, `make check TESTS=tests/jqtest` fails. The recursive `make` also enters `modules/oniguruma/test`, where it cannot create `tests/jqtest.log`, and ends with `make: *** [Makefile:1685: check] Error 2`. The exit code is 0 because of `| tail`.
  - In run 1, the only one solved, the agent then runs the test script directly (`tests/jqtest`, step 65), which works.
  - The command depends on the configuration step of the file that the agent skips: the generator ran it after that `./configure`. RQ3 finds the same in jq-2598 and jq-2650, so it holds for the jq files in general ([rq3/report.md](../rq3/report.md) §4.1). It does not prevent the gain: the agent finds another way to run the tests.

## 5. Still to do

- Read the generated file and the trajectories of these issues, starting from:
  - the 6 issues that change by two runs (§3);
  - the cases of §4: `jq-2681`, the candidates for guidance, and the lost runs that stop at the step limit.
- Note when the file guides the agent to the right file ([IDEA.md](../../docs/IDEA.md) "Analysis": whether agents "open the listed files/folders"). When the agent runs a command listed in AGENTS.md that does not work is already measured (§4): only in `jq-2681`.
