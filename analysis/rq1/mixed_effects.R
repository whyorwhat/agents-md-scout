# Logistic mixed-effects models on the binary outcome (passed)
# Inspired by Lecture 07, slides 15-18.
# In the slides the models compare LLMs across benchmarks and repositories; here,
# we compare the 2 conditions, no_agents_md (reference) vs agents_md, across
# languages (in place of the benchmarks) and repositories.
# Run the script from the repo root: Rscript analysis/rq1/mixed_effects.R

library(readr)
library(dplyr)
library(lme4)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of summary.csv:
#
# language,repo,task_id,model,run,passed
# Go,caddyserver/caddy,caddyserver__caddy-4774,agents_md,1,1

# 2. Preprocessing (as in gee.R, plus language and repo)
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

# Python is the reference language: the effects of Go and C/C++ are read against it
reference_language <- "Python"

df <- df %>%
  transmute(
    language,
    repo,
    task_id = instance_id,
    model = condition,
    run,
    passed = resolved
  ) %>%
  mutate(
    language = relevel(as.factor(language), ref = reference_language),
    repo = as.factor(repo),
    task_id = as.factor(task_id),
    model = factor(
      model,
      levels = c(reference_model, comparison_model)
    ),
    run = as.factor(run),
    passed = as.integer(passed)
  ) %>%
  arrange(task_id, model, run)

# 3. Fit the logistic mixed-effects model
# Additive model, as in the slide (model + benchmark, with the language in place
# of the benchmark)
fit_additive <- glmer(
  passed ~
    model +
    language +
    (1 | repo) +
    (1 | task_id),
  data = df,
  family = binomial(link = "logit"),
  control = glmerControl(
    optimizer = "bobyqa",
    optCtrl = list(maxfun = 200000)
  )
)

# 4. Output and table with the odds ratios (slides 17-18)
print(summary(fit_additive))
cat("\nFixed effects with odds ratios:\n")
print(round(cbind(coef(summary(fit_additive)), OR = exp(fixef(fit_additive))), 3))
