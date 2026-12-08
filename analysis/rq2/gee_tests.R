# GEE on running the repository's tests (binary and continuous outcomes)
# Inspired by Lecture 07: the logistic GEE of slides 12-14 for the binary
# measure, the gaussian GEE of slides 25-26 for the continuous one.
# In the slides GEE is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md.
# The measures come from the trajectories (extract_tests.py):
# - ran_tests: the agent ran the repository's tests at least once (1/0)
# - test_steps: the steps that run the repository's tests
# Run the script from the repo root, after the extraction:
#   python3 analysis/rq2/extract_tests.py
#   Rscript analysis/rq2/gee_tests.R

library(readr)
library(dplyr)
library(geepack)

# 1. Read the data
df <- read_csv("analysis/rq2/tests.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of tests.csv:
#
# language,repo,task_id,model,run,ran_tests,test_steps
# Go,caddyserver/caddy,caddyserver__caddy-4774,agents_md,1,1,5

# 2. Preprocessing
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

df <- df %>%
  transmute(
    language,
    repo,
    task_id = instance_id,
    model = condition,
    run,
    ran_tests,
    test_steps
  ) %>%
  mutate(
    task_id = as.factor(task_id),
    model = factor(
      model,
      levels = c(reference_model, comparison_model)
    ),
    run = as.factor(run),
    ran_tests = as.integer(ran_tests)
  ) %>%
  arrange(task_id, model, run)

# 3. Fit a task-clustered logistic GEE on ran_tests (slide 13)
gee_ran <- geeglm(
  ran_tests ~ model,
  id = task_id,
  data = df,
  family = binomial(link = "logit"),
  corstr = "exchangeable",
  std.err = "san.se"
)

cat("\n==== ran_tests ====\n")
cat("\nFull GEE output:\n")
print(summary(gee_ran))

# Convert to Odds Ratio (slide 14)
beta <- coef(gee_ran)[[paste0("model", comparison_model)]]
odds_ratio <- exp(beta)

cat("\nOdds ratio (", comparison_model, " vs ", reference_model, "):\n", sep = "")
print(odds_ratio)

# 4. Fit a task-clustered gaussian GEE on test_steps (slide 25)
gee_steps <- geeglm(
  test_steps ~ model,
  id = task_id,
  data = df,
  family = gaussian(link = "identity"),
  corstr = "exchangeable",
  std.err = "san.se"
)

cat("\n==== test_steps ====\n")
cat("\nFull GEE output:\n")
print(summary(gee_steps))

# 5. Descriptive (not in the slides): the two measures, overall, per language
# and per repository
tests_summary <- function(data) {
  data %>%
    summarise(
      runs = n(),
      ran_tests = mean(ran_tests),
      test_steps = mean(test_steps),
      .groups = "drop"
    )
}

cat("\nRunning the tests, per run:\n")
print(df %>% group_by(model) %>% tests_summary())

cat("\nThe same, per language:\n")
print(df %>% group_by(language, model) %>% tests_summary(), n = Inf)

cat("\nThe same, per repository:\n")
print(df %>% group_by(language, repo, model) %>% tests_summary(), n = Inf)
