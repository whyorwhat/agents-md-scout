# Linear mixed-effects models on the running cost (continuous outcomes)
# Inspired by Lecture 07, slide 27: the interaction model of mixed_effects.R,
# with a linear mixed-effects model (lmer) in place of the logistic one (glmer).
# In the slides the models compare LLMs across benchmarks and repositories; here,
# we compare the 2 conditions, no_agents_md (reference) vs agents_md, across
# languages (in place of the benchmarks) and repositories.
# The solver's model runs locally (vLLM on bre), so a run has no price: its cost
# is its tokens (input and output) and its time (solver/README.md).
# Run the script from the repo root: Rscript analysis/rq1/mixed_effects_cost.R

library(readr)
library(dplyr)
library(lme4)
# lmerTest (adjustment to the slides): the same lmer, with the p-values of the
# fixed effects in the summary, which lme4 alone does not print
library(lmerTest)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of summary.csv:
#
# language,repo,task_id,model,run,prompt_tokens,completion_tokens,duration_s
# Go,caddyserver/caddy,caddyserver__caddy-4774,agents_md,1,1268743,16976,1139.7

# 2. Preprocessing (as in mixed_effects.R, with the cost variables in place of
# passed)
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

# Python is the reference language: RQ1 compares Python with the other two
reference_language <- "Python"

df <- df %>%
  transmute(
    language,
    repo,
    task_id = instance_id,
    model = condition,
    run,
    prompt_tokens,
    completion_tokens,
    duration_s
  ) %>%
  mutate(
    language = relevel(as.factor(language), ref = reference_language),
    repo = as.factor(repo),
    task_id = as.factor(task_id),
    model = factor(
      model,
      levels = c(reference_model, comparison_model)
    ),
    run = as.factor(run)
  ) %>%
  arrange(task_id, model, run)

# 3. Fit the interaction model on each cost variable: model * language adds the
# terms model:language, which test whether the effect of the file on the cost in
# Go and in C/C++ differs from its effect in Python.
for (variable in c("prompt_tokens", "completion_tokens", "duration_s")) {
  df_cost <- df %>% mutate(cost = .data[[variable]])

  # The title before the fit, so the messages of the fit fall under it
  cat("\n==== ", variable, " ====\n", sep = "")

  fit_interaction <- lmer(
    cost ~
      model * language +
      (1 | repo) +
      (1 | task_id),
    data = df_cost
  )

  # 4. Output (slide 27: read as the GEE, slide 26): the coefficients are in
  # the unit of the variable (tokens or seconds)
  print(summary(fit_interaction))
}
