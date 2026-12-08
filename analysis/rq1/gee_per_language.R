# GEE on the binary outcome (passed), fitted separately on each language
# Inspired by Lecture 07, slides 12-14: the same GEE as gee.R, run once on the
# issues of each language, to test the effect of the file within that language.
# In the slides GEE is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md.
# Run the script from the repo root: Rscript analysis/rq1/gee_per_language.R

library(readr)
library(dplyr)
library(geepack)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of summary.csv:
#
# language,task_id,model,run,passed
# Go,caddyserver__caddy-4774,agents_md,1,1

# 2. Preprocessing (as in gee.R, plus language)
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

df <- df %>%
  transmute(
    language,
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

# 3. Fit the task-clustered logistic GEE of the slide on each language
results <- list()

for (lang in c("Python", "Go", "C/C++")) {
  df_lang <- df %>% filter(language == lang)

  gee_fit <- geeglm(
    passed ~ model,
    id = task_id,
    data = df_lang,
    family = binomial(link = "logit"),
    corstr = "exchangeable",
    std.err = "san.se"
  )

  cat("\n==== ", lang, " ====\n", sep = "")
  cat("\nFull GEE output:\n")
  print(summary(gee_fit))

  # 4. Convert to Odds Ratio (slide 14)
  term <- paste0("model", comparison_model)
  coefs <- coef(summary(gee_fit))
  beta <- coefs[term, "Estimate"]
  odds_ratio <- exp(beta)

  cat("\nOdds ratio (", comparison_model, " vs ", reference_model, "):\n", sep = "")
  print(odds_ratio)

  results[[lang]] <- data.frame(
    language = lang,
    N = n_distinct(df_lang$task_id),
    Estimate = beta,
    Std.err = coefs[term, "Std.err"],
    p_value = coefs[term, "Pr(>|W|)"],
    OR = odds_ratio
  )
}

# 5. Summary: effect of the file within each language
cat("\n==== Effect of ", comparison_model, " within each language ====\n", sep = "")
print(bind_rows(results), digits = 3, row.names = FALSE)
