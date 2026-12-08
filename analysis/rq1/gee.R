# GEE on the binary outcome (passed)
# Inspired by Lecture 07, slides 12-14.
# In the slides GEE is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md.
# Run the script from the repo root: Rscript analysis/rq1/gee.R

library(readr)
library(dplyr)
library(geepack)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of summary.csv:
#
# task_id,model,run,passed
# caddyserver__caddy-4774,agents_md,1,1

# 2. Preprocessing
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

df <- df %>%
  transmute(
    task_id = instance_id,
    model = condition,
    run,
    passed = resolved
  ) %>%
  mutate(
    task_id = as.factor(task_id),
    model = factor(
      model,
      levels = c(reference_model, comparison_model)
    ),
    run = as.factor(run),
    passed = as.integer(passed)
  ) %>%
  arrange(task_id, model, run)

# 3. Fit a task-clustered logistic GEE
gee_fit <- geeglm(
  passed ~ model,
  id = task_id,
  data = df,
  family = binomial(link = "logit"),
  corstr = "exchangeable",
  std.err = "san.se"
)

cat("\nFull GEE output:\n")
print(summary(gee_fit))

# 4. Convert to Odds Ratio (slide 14)
# The slide copies beta by hand from the output; here it is read from the fit.
beta <- coef(gee_fit)[[paste0("model", comparison_model)]]
odds_ratio <- exp(beta)

cat("\nOdds ratio (", comparison_model, " vs ", reference_model, "):\n", sep = "")
print(odds_ratio)
