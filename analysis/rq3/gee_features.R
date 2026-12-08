# GEE on the binary outcome (passed), with the interaction between the
# condition and a feature of the issue's generated file
# Inspired by Lecture 07, slides 12-14: the GEE of gee.R (RQ1), with the
# interaction model * feature, as model * language in RQ1. One model per feature.
# In the slides GEE is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md.
# The interaction says whether the effect of the file on passed changes with the
# feature; the feature alone says whether the issues whose file has it are solved
# more often also without the file (an issue's feature is the same in both
# conditions, so it describes the issue too).
# The features come from extract_file_features.py, one value per issue:
# - words: the length of the file, standardized (per standard deviation)
# - readme_overlap: share of the file's word 4-grams in README and CONTRIBUTING,
#   standardized (per standard deviation)
# - lists_gold_file: a path listed in the file is a file of the reference patch (1/0)
# Run the script from the repo root, after the extraction:
#   python3 analysis/rq3/extract_file_features.py
#   Rscript analysis/rq3/gee_features.R

library(readr)
library(dplyr)
library(geepack)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)
files <- read_csv("analysis/rq3/file_features.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of summary.csv and adding the
# features of the issue's file:
#
# language,task_id,model,run,passed,words,readme_overlap,lists_gold_file
# Go,caddyserver__caddy-4774,agents_md,1,1,1.27,-0.13,1

# 2. Preprocessing (as in gee.R, plus the features of the file)
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

# Standardize the continuous features over the 134 files (one value per issue)
sd_words <- sd(files$words)
sd_overlap <- sd(files$readme_overlap)

files <- files %>%
  transmute(
    task_id = instance_id,
    words = (words - mean(words)) / sd_words,
    readme_overlap = (readme_overlap - mean(readme_overlap)) / sd_overlap,
    lists_gold_file
  )

df <- df %>%
  transmute(
    language,
    task_id = instance_id,
    model = condition,
    run,
    passed = resolved
  ) %>%
  left_join(files, by = "task_id") %>%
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

# 3. Fit the task-clustered logistic GEE with the interaction, one per feature
results <- list()

for (feature in c("words", "readme_overlap", "lists_gold_file")) {
  gee_fit <- geeglm(
    as.formula(paste("passed ~ model *", feature)),
    id = task_id,
    data = df,
    family = binomial(link = "logit"),
    corstr = "exchangeable",
    std.err = "san.se"
  )

  cat("\n==== ", feature, " ====\n", sep = "")
  cat("\nFull GEE output:\n")
  print(summary(gee_fit))

  # 4. Odds ratios (slide 14): the file at the mean of the feature (or without
  # a gold file), the file per unit of the feature (interaction)
  term_model <- paste0("model", comparison_model)
  term_int <- paste0(term_model, ":", feature)
  coefs <- coef(summary(gee_fit))

  results[[feature]] <- data.frame(
    feature = feature,
    OR_file = exp(coefs[term_model, "Estimate"]),
    Estimate_feature = coefs[feature, "Estimate"],
    p_feature = coefs[feature, "Pr(>|W|)"],
    Estimate_int = coefs[term_int, "Estimate"],
    Std.err_int = coefs[term_int, "Std.err"],
    p_int = coefs[term_int, "Pr(>|W|)"],
    OR_int = exp(coefs[term_int, "Estimate"])
  )

  if (feature == "lists_gold_file") {
    cat("\nOdds ratio of the file when it lists a gold file:\n")
    print(exp(coefs[term_model, "Estimate"] + coefs[term_int, "Estimate"]))
  }
}

# 5. Summary: how the effect of the file changes with each feature
cat("\n==== Interaction of ", comparison_model, " with each feature ====\n", sep = "")
cat("(words and readme_overlap per standard deviation: ",
    round(sd_words, 1), " words, ", round(sd_overlap, 4), " share of 4-grams)\n", sep = "")
print(bind_rows(results), digits = 3, row.names = FALSE)

# 6. Check (not in the slides): lists_gold_file is more frequent in C/C++ and
# Go, and in RQ1 the effect of the file changes with the language. The same
# model with the interaction model * language of RQ1 (Python as reference)
df <- df %>% mutate(language = relevel(factor(language), ref = "Python"))

gee_check <- geeglm(
  passed ~ model * lists_gold_file + model * language,
  id = task_id,
  data = df,
  family = binomial(link = "logit"),
  corstr = "exchangeable",
  std.err = "san.se"
)

cat("\n==== lists_gold_file, with model * language ====\n")
cat("\nFull GEE output:\n")
print(summary(gee_check))

# 7. Descriptive (not in the slides): pass@1 per condition, with and without a
# gold file in the file's list, overall and per language
cat("\nShare of runs solved, per condition and lists_gold_file:\n")
print(
  df %>%
    group_by(lists_gold_file, model) %>%
    summarise(issues = n_distinct(task_id), runs = n(), passed = mean(passed), .groups = "drop")
)

cat("\nThe same, per language:\n")
print(
  df %>%
    group_by(language, lists_gold_file, model) %>%
    summarise(issues = n_distinct(task_id), runs = n(), passed = mean(passed), .groups = "drop"),
  n = Inf
)
