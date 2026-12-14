# GEE on the running cost (continuous outcomes)
# Inspired by Lecture 07, slides 25-26: the GEE of gee.R with a gaussian family.
# In the slides GEE is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md.
# The solver's model runs locally (vLLM on bre), so a run has no price: its cost
# is its tokens (input and output) and its time (solver/README.md); the steps
# (model calls) do not depend on the machine either.
# Run the script from the repo root: Rscript analysis/rq1/gee_cost.R

library(readr)
library(dplyr)
library(geepack)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of summary.csv:
#
# task_id,model,run,prompt_tokens,completion_tokens,duration_s,steps
# caddyserver__caddy-4774,agents_md,1,1268743,16976,1139.7,62

# 2. Preprocessing (as in gee.R, with the cost variables in place of passed)
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

df <- df %>%
  transmute(
    task_id = instance_id,
    model = condition,
    run,
    prompt_tokens,
    completion_tokens,
    duration_s,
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

# 3. Fit a task-clustered gaussian GEE on each cost variable (slide 25)
results <- list()

for (variable in c("prompt_tokens", "completion_tokens", "duration_s", "steps")) {
  df_cost <- df %>% mutate(cost = .data[[variable]])

  gee_fit <- geeglm(
    cost ~ model,
    id = task_id,
    data = df_cost,
    family = gaussian(link = "identity"),
    corstr = "exchangeable",
    std.err = "san.se"
  )

  cat("\n==== ", variable, " ====\n", sep = "")
  cat("\nFull GEE output:\n")
  print(summary(gee_fit))

  # 4. Interpretation (slide 26): the intercept is the mean cost of the
  # reference, the coefficient of the model the difference from it, in the
  # unit of the variable (tokens or seconds)
  term <- paste0("model", comparison_model)
  coefs <- coef(summary(gee_fit))

  results[[variable]] <- data.frame(
    variable = variable,
    mean_reference = coefs["(Intercept)", "Estimate"],
    mean_with_file = coefs["(Intercept)", "Estimate"] + coefs[term, "Estimate"],
    difference = coefs[term, "Estimate"],
    Std.err = coefs[term, "Std.err"],
    p_value = coefs[term, "Pr(>|W|)"],
    change_pct = 100 * coefs[term, "Estimate"] / coefs["(Intercept)", "Estimate"]
  )
}

# 5. Summary: difference in cost per run, agents_md vs no_agents_md
cat("\n==== Cost per run, ", comparison_model, " vs ", reference_model, " ====\n", sep = "")
options(scipen = 100)  # plain numbers, not 1.06e+06
print(bind_rows(results), digits = 3, row.names = FALSE)
