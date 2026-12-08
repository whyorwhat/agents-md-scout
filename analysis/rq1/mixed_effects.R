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

# Python is the reference language: RQ1 compares Python with the other two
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

# 3. Fit the logistic mixed-effects models
# Additive model, as in the slide: the effect of the file is the same in every
# language.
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

# Interaction model (adjustment to the slide): model * language adds the terms
# model:language, which test whether the effect of the file in Go and in C/C++
# differs from its effect in Python.
fit_interaction <- glmer(
  passed ~
    model * language +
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
or_table <- function(fit) {
  round(cbind(coef(summary(fit)), OR = exp(fixef(fit))), 3)
}

cat("\n==== Additive model ====\n")
print(summary(fit_additive))
cat("\nFixed effects with odds ratios (additive model):\n")
print(or_table(fit_additive))

cat("\n==== Interaction model ====\n")
print(summary(fit_interaction))
cat("\nFixed effects with odds ratios (interaction model):\n")
print(or_table(fit_interaction))
