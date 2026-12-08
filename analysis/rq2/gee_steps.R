# GEE on the number of steps (continuous outcome)
# Inspired by Lecture 07, slides 25-26: the GEE with a gaussian family, with the
# steps of a run in place of CodeBLEU.
# In the slides GEE is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md.
# A step is a model call; a run stops at 75 steps (LimitsExceeded), so the steps
# of those runs are a lower bound, not their real number.
# Run the script from the repo root: Rscript analysis/rq2/gee_steps.R

library(readr)
library(dplyr)
library(geepack)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of summary.csv:
#
# language,task_id,model,run,exit_status,steps
# Go,caddyserver__caddy-4774,agents_md,1,Submitted,62

# 2. Preprocessing
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

df <- df %>%
  transmute(
    language,
    task_id = instance_id,
    model = condition,
    run,
    exit_status,
    steps
  ) %>%
  mutate(
    task_id = as.factor(task_id),
    model = factor(
      model,
      levels = c(reference_model, comparison_model)
    ),
    run = as.factor(run)
  ) %>%
  arrange(task_id, model, run)

# 3. Fit a task-clustered gaussian GEE (slide 25)
gee_fit <- geeglm(
  steps ~ model,
  id = task_id,
  data = df,
  family = gaussian(link = "identity"),
  corstr = "exchangeable",
  std.err = "san.se"
)

# 4. Output (slide 26): the intercept is the mean number of steps of the
# reference, the coefficient of the model the difference from it, in steps
cat("\nFull GEE output:\n")
print(summary(gee_fit))

# 5. Descriptive (not in the slides): mean steps and share of runs stopped by
# the step limit, overall and per language
steps_summary <- function(data) {
  data %>%
    summarise(
      runs = n(),
      mean_steps = mean(steps),
      at_limit = mean(exit_status == "LimitsExceeded"),
      .groups = "drop"
    )
}

cat("\nSteps per run and share of runs stopped by the step limit:\n")
print(df %>% group_by(model) %>% steps_summary())

cat("\nThe same, per language:\n")
print(df %>% group_by(language, model) %>% steps_summary(), n = Inf)
