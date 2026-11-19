# Idea
## Project Type
- Controlled empirical experiment
- Agent development

## Motivation
Instruction files (AGENTS.md, CLAUDE.MD) are increasingly used to provide coding agents
with repository-specific guidance. [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) found that, on Python, these files do
not generally improve task success, while they increase execution costs by over 20%. However,
agents perform best on Python: on Multi-SWE-bench, the share of solved issues drops sharply
for other languages. In these languages, guidance about how to build, test, and navigate a
project may be more useful. Developers would benefit from knowing whether a cheap agent
can write files automatically and when they help.

## Research Gap
[Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) compares runs without instruction files with LLM-generated and developer-generated files, but focuses on Python, and its generated files come from each
agent’s own initialization command. [Probe-and-Refine Tuning](https://arxiv.org/abs/2606.20512) improves repository guidance
through iterative prompting, also only on Python. [Agent READMEs](https://arxiv.org/abs/2511.12884) characterizes instruction
files at scale without measuring their effect on task resolution Real instruction files also mix
facts about the repo with instructions for agent-specific tools, which a bash-only agent cannot
use.
**Gap**: no study measures the effect of instruction files outside Python, on languages where
agents struggle, or tests files limited to verified content that a bash-only agent can use
(commands the generator ran, paths that exists).

## Goal
Determine whether instruction files written by a cheap bash-only agent help coding agents to
solve issues, and whether the effect differs between Python and two languages where agents
struggle.
- RQ1: Does a generated AGENTS.md change the share of solved issues and the running
cost, and is the effect different in Python and in the two other languages?
- RQ2: How does the file change the way the agent works (number of steps, exploration
of the repo, running tests, and use the commands and paths listed in the file)?
- RQ3: How accurate are the generated files (working commands, existing paths,
repetition of the README), and which file features are linked to solving issues?

## Methodology
- **Benchmarks**. Multi-SWE-bench for all three languages: Python (its SWE-bench
Verified tasks) and the two languages with the lowest solved rates on its leaderboard.
We select around 50 issues per languages (150 total), spread across repositories and with the
same mix of benchmark’s difficulty. "Around 50" is a size that keeps the experiment small enough
to run: every issue is run 3 times in 2 conditions, so 150 issues already mean about 900 agent
runs. The exact numbers and the reasons for them are in [REPO_SELECTION.md](../selection/REPO_SELECTION.md). 
TO BE DEFINED: A small trial of 10 issues per language, run 3 times without an instruction file, checks that the agent has room to improve: a language is kept only if its no-file solved rate (solved runs out of 30) is between 20% and 80%. Below 20% the agent almost never solves anything, above 80% it almost always does, so in both cases an instruction file could not show an effect and the language is replaced by another one.
- **Generator**. Build an agent with mini-swe-agent (bash only) and a cheap LLM (GPT-6 Luna) 
that explores the repo at the starting version of each issue and writes an
AGENTS.md. Our instructions will ask it (1) to describe the project structure, build and
test commands, and coding conventions, (2) to include only commands it has run
successfully and paths that exist, (3) to avoid useless information about the repo or
instructions not supported by bash-only agents (avoid instructions dedicated to tool-
based agents). The generator will not see the issue, its tests, or the fix. We will refine the
instructions on 5 repos outside the evaluation set and keep them fixed during the
experiment on all repos
- **Coding agent**. mini-swe-agent (bash only) with a cheap model (QWEN 3.6 27B). For each issue,
the starting code version, task prompt, and limits on steps and spending will be the
same in both conditions. The file will be placed in the repository root and mentioned in
the agent’s prompt
- **Conditions**. (a) No instruction file, (b) the generated AGENTS.md. Each issue will be run
3 times per condition to consider non-determinism.
- **Metrics**. (a) Task results: percentage of issues solved, number of agent steps, tokens,
running cost, and whether the agent ran tests. (b) Instruction files: whether listed
commands work in the task environment, whether listed files and folders exist, how
much information repeats the README/configuration files, and the file length. (c)
Clarity and completeness: an LLM will score the files with a fixed criteria, that we will
score to measure the agreement with the LLM (Cohen’s kappa?).
- **Analysis**. Agent activity: check the run logs to see whether agents use the listed
commands, open the listed files/folders, and where they spend their steps.
NEW, still to be defined: Look at the differences between the solver without AGENTS.md and with AGENTS.md. The result of a patch can be 0 (not solved) or 1 (solved). We want to compare the two results for the same issue and inspect, using an LLM-as-judge, the quality of the AGENTS.md that allowed to transform a 0 (solver with no file) to a 1 (solver with file). See [the schema drawn by the professor](schema-of-analysis.HEIC).
Statistics: to
be defined.

## Schedule of the activities
What do you expect to be done by:
- **Midway reporting {19 November 2026}**: Languages and issues selected, setup for
running and checking tasks, small trial, generator instruction defined, AGENTS.md files
generated for all issues, runs without a file on all issues.
- **Final deadline {16 December 2026}**: runs with the generated file on all issues,
instruction-file checks and sample checks of LLM scores, analysis on RQ1-RQ3 and final
report.