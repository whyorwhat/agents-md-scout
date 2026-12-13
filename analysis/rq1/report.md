# Statistical analysis of RQ1

RQ1 ([IDEA.md](../../docs/IDEA.md)): does a generated AGENTS.md change the share of solved issues and the running cost, and is the effect different in Python and in the two other languages?

The analysis reuses the methods of Lecture 07 ([evaluation_lecture.md](../../evaluation_lecture.md)): pass@1, GEE, and logistic and linear mixed-effects models, with the small adjustments listed in §2.3. The results in §4 come from the scripts in this folder (§3); the counts in §1–2 and the parts marked *(check)* were computed once from the same data, outside the scripts.

Not covered here: RQ2 (steps, exploration, use of the file: [rq2/report.md](../rq2/report.md)), RQ3 (accuracy of the files: [rq3/report.md](../rq3/report.md)) and the qualitative analysis of the trajectories ([qualitative/report.md](../qualitative/report.md)).

## 1. Data

- Source: [data/solver_runs_cluster/summary.csv](../../data/solver_runs_cluster/summary.csv), one row per run.
- 134 issues: 50 Python (3 repositories), 42 Go (5), 42 C/C++ (6); 14 repositories in all.
- 2 conditions (`no_agents_md`, `agents_md`) × 3 runs × 134 issues = 804 runs, all final and evaluated.
- Solver: mini-swe-agent with Qwen3.6-27B, served locally by vLLM on bre.

**Outcome.** `passed` = 1 if the run's patch passes all the tests (`resolved`), 0 otherwise. Runs that ended without a patch count as 0:

| Exit status | no_agents_md | agents_md |
|---|---:|---:|
| Submitted | 287 | 280 |
| LimitsExceeded (75 steps) | 105 | 101 |
| ContextWindowExceededError | 10 | 21 |

**Cost.** The solver's model runs locally and has no price: mini-swe-agent records a cost per step and per run (`trajectory.json`), but it is 0. As in [solver/README.md](../../solver/README.md), the cost of a run is its tokens and its time: `prompt_tokens` (input, summed over the calls), `completion_tokens` (output) and `duration_s` (the agent, without the evaluation).

## 2. Methods

### 2.1 From the lecture to this study

| Lecture 07 | This study |
|---|---|
| LLM (`model`: A, B, …) | condition (`model`: `no_agents_md` as reference, `agents_md`) |
| task | issue (`task_id` = `instance_id`) |
| 10 repetitions | 3 runs |
| `benchmark` (fixed effect) | `language` (Python as reference, Go, C/C++) |
| `repository` (random effect) | `repo` |
| CodeBLEU (continuous outcome) | `prompt_tokens`, `completion_tokens`, `duration_s` |

### 2.2 Analyses

| Analysis | Slides | Question |
|---|---|---|
| pass@1, mean and SD over the 3 runs | 8–11 | How many issues does each condition solve? (descriptive) |
| Logistic GEE, clustered by issue | 12–14 | Does the file change the probability of solving an issue? |
| Logistic GEE on each language | 12–14 | Does it, within each language? |
| Logistic mixed-effects model, language and repository | 15–18 | Is the effect different in Go and C/C++ than in Python? |
| Gaussian GEE on the cost | 25–26 | Does the file change the cost of a run? |
| Gaussian GEE on the cost, on each language | 25–26 | Does it, within each language? |
| Linear mixed-effects model on the cost | 27 | Is the effect on the cost different in Go and C/C++ than in Python? |

The GEE groups the 6 runs of an issue (`id = task_id`, exchangeable correlation, robust standard errors): runs of the same issue are not independent. Without the file, 102 of the 134 issues are solved in 0 or in 3 runs out of 3 (with the file: 98), and the estimated within-issue correlation is α = 0.66. Over both conditions, 81 of the 134 issues have the same result in all 6 runs: 40 always solved, 41 never ([runs_agreement.R](runs_agreement.R)).

### 2.3 Adjustments to the lecture

1. **3 runs instead of 10.** The SD of pass@1 is computed on 3 values.
2. **Column names.** The scripts rename the columns of `summary.csv` to the lecture's (`task_id`, `model`, `run`, `passed`).
3. **pass@1 also per language**, for the second part of RQ1.
4. **Reference language.** Python is the first level of `language` (in the slides the reference is the first benchmark in alphabetical order).
5. **Interaction model.** The slides fit the additive model (`model + benchmark`), which assumes the same effect of the file in every language. To test whether the effect differs between languages, a second model uses `model * language`. The additive model is also fitted, as in the slides.
6. **Odds ratio read from the fit** (`coef(gee_fit)`) instead of copied by hand.
7. **`lmerTest`.** `lmer` alone prints no p-values for the fixed effects; `lmerTest` fits the same model and adds them (Satterthwaite's degrees of freedom).
8. **pass@k with k > 1 is not used.** pass@3 would only be "solved at least once" (84/134 without the file, 82/134 with it): one value per condition, with no SD. Its unbiased estimator for k < n is not part of the lecture, and pass@1 is the realistic setup (slide 8).

### 2.4 Design choice: the file is offered, not loaded

**What the condition is.** The condition `agents_md` does not give the agent the file in its context. It puts the file in the repository and asks the agent to read it:
- [solve_issues.py](../../solver/solve_issues.py) copies the issue's file to `/testbed/AGENTS.md`;
- it changes one line of mini-swe-agent's prompt: the first step of the recommended workflow becomes "Read /testbed/AGENTS.md, which describes this repository: how to build it and run its tests, where the code and the tests of each behavior are, and pitfalls. Then analyze the codebase…".

**Why.** mini-swe-agent, like other bash-only agents, has no mechanism of its own to load an instruction file. The design follows [IDEA.md](../../docs/IDEA.md): "The file will be placed in the repository root and mentioned in the agent's prompt". It asks two questions in order:
1. Does a bash-only agent, told that the file exists, open it?
2. If it does, does it use what it reads (RQ2)?

Giving every run the file in its context would answer neither. The prompt asks the agent to read the file first, so the share of runs that open it measures whether the agent follows that instruction. Half of them do: 200 of 402 (Python 39%, Go 46%, C/C++ 67%; [rq2/report.md](../rq2/report.md) §4.4).

**What RQ1 estimates.** RQ1 estimates the effect of offering the file in this way (an intention-to-treat estimate), prompt line included: what happens when a repository has an AGENTS.md and the prompt points to it. [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) answers another question. There, Claude Code, Codex and Qwen Code get the file through their own mechanism: "the context file is fed into their context, either by writing it to AGENTS.md for Codex and Qwen Code, or to CLAUDE.md for Claude Code". Every run has it in context. The two studies complement each other. This study changes both the language and the way the file reaches the agent, so the comparison with that study (§5) is about the direction of the effect, not its size.

**A complementary condition.** Putting the file's text in the agent's first message would give every run the file in context, as in that study. It takes a few lines in `solve_issues.py`: a block in `instance_template`, filled with the file through `agent.run(task, agents_md=...)`. Pasting the text into the template itself would not work, because 13 files contain `{{` or `{%`, which the template engine would read as its own syntax. The condition would add the file's 380–658 words to every model call and would need 402 more runs, as many as one condition. Its difference from `agents_md` would separate the effect of the file's content from the effect of offering it.

**What the dilution implies.**
- **Dilution shrinks an effect but does not cancel it.** Suppose the file acts only on the runs that read it. Then its effect on those runs is about the effect of offering it divided by the share that reads it (0.50). On all the issues, pass@1 changes by −1.2 points (0.500 → 0.488). The 95% CI of the GEE's OR, exp(−0.050 ± 1.96 × 0.083) = [0.81, 1.12], is about −5.3 to +2.8 points at a base rate of 0.5, so about −11 to +6 points on the runs that read the file. A gain of 10 points or more on those runs is unlikely; a moderate effect in either direction cannot be excluded.
- **The same dilution did not hide the effects on behavior:** running the tests (OR 2.09) and the commands of the file (OR 3.39), [rq2/report.md](../rq2/report.md) §4.3 and §4.5, and +13% input tokens in Python (§4.4).

**The runs that read the file** *(check)*. The table gives the pass@1 of the runs with the file, by whether they read it, against the run without the file of the same issue and the same run number:

| | Runs that read it | Read: with the file | Read: same runs without | Not read: with the file | Not read: same runs without |
|---|---:|---:|---:|---:|---:|
| All | 200 of 402 | 0.400 | 0.415 | 0.574 | 0.584 |
| Python | 58 of 150 | 0.466 | 0.534 | 0.609 | 0.685 |
| Go | 58 of 126 | 0.276 | 0.241 | 0.426 | 0.412 |
| C/C++ | 84 of 126 | 0.440 | 0.452 | 0.738 | 0.643 |

- **The two groups cannot be compared with each other.** The runs that read the file are on harder issues (0.415 against 0.584 without the file): the agent opens the file more often when the issue is hard. Each group can only be compared with its own baseline. Even that is descriptive: within an issue, a run that reads the file may differ from one that does not.
- **There is no sign that the effect is concentrated in the runs that read the file.** The differences from the baseline are small and go both ways: −1.5 and −1.0 points overall, +3.5 and +1.4 in Go, −1.2 and +9.5 in C/C++.
- **In Python, the drop is as large in the runs that never read the file** (−7.6 points) as in those that read it (−6.8). So the Python result (§4.3) does not come from the content of the file. It may come from the prompt line, from the file being in the repository (e.g. in the output of `ls` or `grep -r`), or from chance (p = 0.071 in the GEE on Python). It does not come from the patches: none of the 402 patches with the file adds or changes AGENTS.md.

## 3. Scripts and how to run them

Run every script from the repository root, e.g. `Rscript analysis/rq1/gee.R`. R 4.6.2, packages `readr`, `dplyr`, `geepack`, `lme4`, `lmerTest`.

| Script | Analysis |
|---|---|
| [pass_at_one.R](pass_at_one.R) | pass@1 per run, mean and SD; overall and per language |
| [runs_agreement.R](runs_agreement.R) | why the GEE: issues by solved runs out of 6, and the issues with the same result in all 6 runs (§2.2) |
| [gee.R](gee.R) | logistic GEE on all the issues, with the odds ratio |
| [gee_per_language.R](gee_per_language.R) | the same GEE on each language |
| [mixed_effects.R](mixed_effects.R) | logistic mixed-effects models (`glmer`): additive and interaction |
| [gee_cost.R](gee_cost.R) | gaussian GEE on tokens in, tokens out and duration |
| [gee_cost_per_language.R](gee_cost_per_language.R) | the same GEE on each language |
| [mixed_effects_cost.R](mixed_effects_cost.R) | linear mixed-effects models (`lmer`) with the interaction, on each cost variable |

Each script reads `summary.csv` and repeats the reading and preprocessing steps (as the slides do), so each one runs alone.

## 4. Results

### 4.1 Share of solved issues: pass@1

pass@1, mean ± SD over the 3 runs:

| | N | no_agents_md | agents_md |
|---|---:|---:|---:|
| All | 134 | 0.500 ± 0.020 | 0.488 ± 0.009 |
| Python | 50 | 0.627 ± 0.050 | 0.553 ± 0.031 |
| Go | 42 | 0.333 ± 0.024 | 0.357 ± 0.024 |
| C/C++ | 42 | 0.516 ± 0.099 | 0.540 ± 0.027 |

Overall the two conditions are almost equal; by language, the file goes with fewer solved issues in Python and slightly more in Go and C/C++. The SD of C/C++ without the file comes from its second run (0.405, against 0.548 and 0.595).

### 4.2 Share of solved issues: GEE

| | Estimate | Std. err. | p | OR |
|---|---:|---:|---:|---:|
| All issues | −0.050 | 0.083 | 0.547 | 0.95 |
| Python | −0.304 | 0.168 | 0.071 | 0.74 |
| Go | 0.105 | 0.103 | 0.308 | 1.11 |
| C/C++ | 0.096 | 0.145 | 0.510 | 1.10 |

On all the issues, the odds of solving an issue with the file are 0.95 times those without it, and the difference is not significant. Within each language, no effect is significant at 0.05. The intercepts reproduce pass@1 exactly (e.g. logit⁻¹(0) = 0.500 without the file).

### 4.3 Share of solved issues: logistic mixed-effects models

Additive model, `passed ~ model + language + (1 | repo) + (1 | task_id)`:

| | Estimate | Std. err. | p | OR |
|---|---:|---:|---:|---:|
| (Intercept) | 1.265 | 0.597 | 0.034 | 3.543 |
| agents_md | −0.140 | 0.231 | 0.544 | 0.869 |
| C/C++ | −0.931 | 0.861 | 0.280 | 0.394 |
| Go | −3.286 | 0.888 | <0.001 | 0.037 |

Interaction model, `passed ~ model * language + (1 | repo) + (1 | task_id)`:

| | Estimate | Std. err. | p | OR |
|---|---:|---:|---:|---:|
| (Intercept) | 1.620 | 0.625 | 0.010 | 5.053 |
| agents_md (effect in Python) | −0.808 | 0.381 | 0.034 | 0.446 |
| C/C++ | −1.470 | 0.914 | 0.108 | 0.230 |
| Go | −3.916 | 0.956 | <0.001 | 0.020 |
| agents_md × C/C++ | 1.040 | 0.536 | 0.052 | 2.830 |
| agents_md × Go | 1.154 | 0.621 | 0.063 | 3.172 |

- The additive model confirms the GEE: no significant overall effect of the file. Go is much harder than Python whatever the condition.
- In the interaction model the file lowers the odds of solving in Python (OR 0.45, p = 0.034). In Go and C/C++ its effect goes the other way (OR of the file exp(−0.808 + 1.154) = 1.41 in Go, exp(−0.808 + 1.040) = 1.26 in C/C++), but the difference from Python is not significant at 0.05 (p = 0.063 and 0.052).
- Random effects: the variance between issues is large (14.1 in the additive model, 14.5 in the interaction model, on the logit scale); the variance between repositories is 0 (`boundary (singular) fit`): with 14 repositories, they add no variability beyond the issues.
- The odds ratios are further from 1 than those of the GEE: the GEE estimates the average effect over the issues (marginal), the mixed model the effect for the same issue (conditional). The Python effect is significant in the mixed model (p = 0.034) but not in the GEE on Python (p = 0.071).

### 4.4 Running cost

Gaussian GEE, cost per run (the intercept is the mean without the file, the coefficient the difference with the file):

| | Variable | Without file | Difference | p | Change |
|---|---|---:|---:|---:|---:|
| All | tokens in | 1,250,526 | +31,322 | 0.286 | +2.5% |
| | tokens out | 17,281 | +920 | 0.195 | +5.3% |
| | duration (s) | 1,610 | +230 | 0.002 | +14.3% |
| Python | tokens in | 1,057,234 | +137,533 | 0.001 | +13.0% |
| | tokens out | 15,268 | +1,877 | 0.009 | +12.3% |
| | duration (s) | 1,496 | +279 | 0.016 | +18.7% |
| Go | tokens in | 1,331,621 | −24,384 | 0.632 | −1.8% |
| | tokens out | 16,080 | +584 | 0.493 | +3.6% |
| | duration (s) | 1,459 | +255 | 0.055 | +17.5% |
| C/C++ | tokens in | 1,399,540 | −39,414 | 0.478 | −2.8% |
| | tokens out | 20,877 | +116 | 0.951 | +0.6% |
| | duration (s) | 1,896 | +146 | 0.319 | +7.7% |

Linear mixed-effects model with the interaction, `cost ~ model * language + (1 | repo) + (1 | task_id)`; the effect of the file in Python and the difference of Go and C/C++ from it:

| | Tokens in | Tokens out | Duration (s) |
|---|---:|---:|---:|
| agents_md (effect in Python) | +137,533 (p = 0.003) | +1,877 (p = 0.082) | +279 (p = 0.014) |
| agents_md × Go | −161,900 (p = 0.018) | −1,293 (p = 0.418) | −24 (p = 0.887) |
| agents_md × C/C++ | −176,900 (p = 0.010) | −1,761 (p = 0.270) | −133 (p = 0.430) |

- **Tokens in.** On all the issues the file adds 2.5% (not significant). In Python it adds 13%, significant in both models; in Go and C/C++ it does not change them, and their difference from Python is significant (p = 0.018 and 0.010). This is the only significant difference between languages in the analysis.
- **Tokens out.** +12% in Python in the GEE (p = 0.009), but not significant in the mixed model (p = 0.082), and no significant difference between languages. The output tokens have a long tail (a scaled residual of 9.2), which makes the p-values of `lmer` less reliable.
- **Duration.** It grows in every language and the interactions are 0: see §6 before using it.
- Variance between repositories: 0 for tokens out and duration (`boundary (singular) fit`), not for tokens in.

### 4.5 Cost of generating the files *(check)*

The generator (mini-swe-agent with `openai/gpt-6-luna`) has a price, recorded in `info.model_stats.instance_cost` of each `trajectory.json` in `data/generated_agents_md_cluster/`: $2.36 for the 134 files, $0.018 per file on average, $0.051 at most. It is paid once per issue, not per run, and has no condition to compare with, so it is only reported. Reruns of the generator are not in that folder; [generator/summarize_runs.py](../../generator/summarize_runs.py) counts them too.

## 5. Summary of RQ1

1. **Share of solved issues.** On all 134 issues the generated AGENTS.md does not change the probability of solving an issue (GEE: OR 0.95, p = 0.547).
2. **By language.** The effect goes in opposite directions: lower in Python, slightly higher in Go and C/C++. Only the Python effect in the mixed model reaches significance (p = 0.034; p = 0.071 in the GEE on Python), and the difference between languages does not (p = 0.052 and 0.063).
3. **Cost.** On all the issues the file does not significantly change the tokens (+2.5% in, +5.3% out). In Python it adds 13% of input tokens (p = 0.001), in Go and C/C++ it does not, and this difference between languages is significant.
4. **Together.** In Python the file costs more tokens and goes with fewer solved issues, in the same direction as the [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) study on Python; in Go and C/C++ it costs the same and goes with slightly more solved issues, without enough evidence to confirm it.
5. **By design, what is measured is the effect of offering the file** (§2.4): it is in the repository and the prompt asks to read it, and half of the runs never do. That study gives every run the file in context: the two agree in direction and answer different questions. In Python the drop is as large in the runs that never read the file as in those that read it.
6. Generating a file costs about 2 cents.

## 6. Caveats

- **Diluted effects** (§2.4). By design the file is offered, not loaded, and half of the runs never read it. So the effects of offering it are smaller than its effects on the runs that read it. Only their direction can be compared with [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988), whose agents load the file into their context.
- **3 runs.** The SDs of pass@1 rest on 3 values each.
- **Small samples.** 42–50 issues per language, and only 3 Python repositories: a difference between languages may also be a difference between those repositories. The variance between issues is much larger than the effect of the file, so with 134 issues the experiment can detect only large effects.
- **Many tests.** 3 cost variables × 3 languages, plus the interactions. The Python input-token result (p = 0.001) stays significant even against 0.05 / 9 ≈ 0.0056; results between 0.01 and 0.05 should be read with more caution.
- **GEE and mixed models.** They estimate different effects (average over the issues vs for the same issue) and can disagree near 0.05, as on Python (p = 0.071 vs 0.034).
- **Duration is not a clean measure of cost** *(check)*. The conditions ran in different jobs; runs 2 and 3 of both conditions ran on node17, run 1 without the file mostly on node18 (same GPU model). The time per token differs by run, not only by condition:

  | Run | Seconds per 1k input tokens, no_agents_md | agents_md | Mean duration (s), no_agents_md | agents_md |
  |---|---:|---:|---:|---:|
  | 1 | 1.31 | 1.34 | 1,677 | 1,668 |
  | 2 | 1.25 | 1.45 | 1,529 | 1,875 |
  | 3 | 1.30 | 1.51 | 1,623 | 1,976 |

  In run 1 the durations are equal; the whole difference comes from runs 2 and 3, where the agent with the file took about 16% more time per input token, while its input tokens grew by only about 5%. The load of the node cannot be separated from the effect of the file, so the tokens are the measure of cost to rely on.
- **Context window.** With the file, twice as many runs end with `ContextWindowExceededError` (21 vs 10): reading the file takes context, which may explain part of the extra tokens and time. To look at in RQ2.
