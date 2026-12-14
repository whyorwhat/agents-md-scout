# GEE on the running cost (continuous outcomes), fitted separately on each language
# Inspired by Lecture 07, slides 25-26: the gaussian GEE of gee_cost.R, run once
# on the issues of each language, to test the effect of the file on the cost
# within that language.
# In the slides GEE is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md.
# The solver's model runs locally (vLLM on bre), so a run has no price: its cost
# is its tokens (input and output) and its time (solver/README.md); the steps
# (model calls) do not depend on the machine either.
# Run the script from the repo root: Rscript analysis/rq1/gee_cost_per_language.R

library(readr)
library(dplyr)
library(geepack)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of summary.csv:
#
# language,task_id,model,run,prompt_tokens,completion_tokens,duration_s,steps
# Go,caddyserver__caddy-4774,agents_md,1,1268743,16976,1139.7,62

# 2. Preprocessing (as in gee_cost.R, plus language)
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

df <- df %>%
  transmute(
    language,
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

# 3. Fit the task-clustered gaussian GEE of the slide on each language and
# each cost variable
results <- list()

for (lang in c("Python", "Go", "C/C++")) {
  for (variable in c("prompt_tokens", "completion_tokens", "duration_s", "steps")) {
    df_cost <- df %>%
      filter(language == lang) %>%
      mutate(cost = .data[[variable]])

    gee_fit <- geeglm(
      cost ~ model,
      id = task_id,
      data = df_cost,
      family = gaussian(link = "identity"),
      corstr = "exchangeable",
      std.err = "san.se"
    )

    cat("\n==== ", lang, ", ", variable, " ====\n", sep = "")
    cat("\nFull GEE output:\n")
    print(summary(gee_fit))

    # 4. Interpretation (slide 26): the intercept is the mean cost of the
    # reference, the coefficient of the model the difference from it, in the
    # unit of the variable (tokens or seconds)
    term <- paste0("model", comparison_model)
    coefs <- coef(summary(gee_fit))

    results[[paste(lang, variable)]] <- data.frame(
      language = lang,
      variable = variable,
      N = n_distinct(df_cost$task_id),
      mean_reference = coefs["(Intercept)", "Estimate"],
      mean_with_file = coefs["(Intercept)", "Estimate"] + coefs[term, "Estimate"],
      difference = coefs[term, "Estimate"],
      Std.err = coefs[term, "Std.err"],
      p_value = coefs[term, "Pr(>|W|)"],
      change_pct = 100 * coefs[term, "Estimate"] / coefs["(Intercept)", "Estimate"]
    )
  }
}

# 5. Summary: difference in cost per run within each language
cat("\n==== Cost per run within each language, ", comparison_model, " vs ",
    reference_model, " ====\n", sep = "")
options(scipen = 100)  # plain numbers, not 1.06e+06
print(bind_rows(results), digits = 3, row.names = FALSE)
