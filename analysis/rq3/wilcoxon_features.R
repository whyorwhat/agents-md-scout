# Wilcoxon test and Cliff's delta on the features of the generated files:
# files of the issues the file helped vs files of the issues it hurt
# Inspired by Lecture 07, slides 31-34: there, the Likert scores of two LLMs'
# summaries; here, a feature of the generated files of two groups of issues.
# Per issue, the solved runs out of 3 with the file and without it:
# - helped: more solved runs with the file than without it
# - hurt: fewer solved runs with the file than without it
# - unchanged: the same number (described, not tested)
# It also counts by how many runs the helped and hurt issues change.
# The two groups are different issues, with no natural pairing (slide 32), so
# the test is unpaired. x is the helped group, so a positive delta means
# larger values in the files of the helped issues.
# The features come from extract_file_features.py, one value per issue:
# - words: the length of the file
# - readme_overlap: share of the file's word 4-grams in README and CONTRIBUTING
# - lists_gold_file: a path listed in the file is a file of the reference
#   patch (1/0), binary: only described (a table), not tested here
# It also writes analysis/rq3/issue_groups.csv, the issues with their group.
# Run the script from the repo root, after the extraction:
#   python3 analysis/rq3/extract_file_features.py
#   Rscript analysis/rq3/wilcoxon_features.R

library(readr)
library(dplyr)
library(effectsize)

# 1. Read the data
runs <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)
files <- read_csv("analysis/rq3/file_features.csv", show_col_types = FALSE)

# 2. Preprocessing: one row per issue, with its group and its file's features
#
# task_id,language,solved_without,solved_with,group,words,readme_overlap,lists_gold_file
# caddyserver__caddy-4774,Go,1,2,helped,582,0.0057,1
issues <- runs %>%
  group_by(task_id = instance_id) %>%
  summarise(
    solved_without = sum(resolved[condition == "no_agents_md"]),
    solved_with = sum(resolved[condition == "agents_md"]),
    .groups = "drop"
  ) %>%
  mutate(group = case_when(
    solved_with > solved_without ~ "helped",
    solved_with < solved_without ~ "hurt",
    TRUE ~ "unchanged"
  )) %>%
  left_join(
    files %>% transmute(task_id = instance_id, language, words, readme_overlap, lists_gold_file),
    by = "task_id"
  )

cat("\nIssues per group:\n")
print(table(issues$group))

# Most helped and hurt issues change by one run only, so the groups are noisy
cat("\nHelped and hurt issues by how many of the 3 runs change:\n")
print(issues %>%
  filter(group != "unchanged") %>%
  count(group, runs_changed = abs(solved_with - solved_without)))

# The groups, to find the issues to look at more closely (flipped_issues.R)
write_csv(issues %>% arrange(group, language, task_id), "analysis/rq3/issue_groups.csv")

# 3. Wilcoxon test (significance) and Cliff's delta (magnitude), slide 33
for (feature in c("words", "readme_overlap")) {
  scores_helped <- issues[[feature]][issues$group == "helped"]
  scores_hurt <- issues[[feature]][issues$group == "hurt"]

  # Wilcoxon test - significance
  wilcoxon_result <- wilcox.test(
    x = scores_helped,
    y = scores_hurt,
    paired = FALSE,
    alternative = "two.sided",
    exact = FALSE,
    conf.int = TRUE
  )

  # Cliff's delta - magnitude
  # helped is supplied first, so a positive value favors helped.
  cliff_result <- cliffs_delta(
    x = scores_helped,
    y = scores_hurt,
    ci = 0.95
  )

  cat("\n==== ", feature, " ====\n", sep = "")
  print(wilcoxon_result)
  print(cliff_result)
}

# 4. Descriptive (not in the slides): the features per group, overall and per
# language; lists_gold_file as a count
features_summary <- function(data) {
  data %>%
    summarise(
      issues = n(),
      words = median(words),
      readme_overlap = median(readme_overlap),
      lists_gold_file = sum(lists_gold_file),
      .groups = "drop"
    )
}

cat("\nThe features per group (medians; lists_gold_file: number of issues):\n")
print(issues %>% group_by(group) %>% features_summary())

cat("\nThe same, per language:\n")
print(issues %>% group_by(language, group) %>% features_summary(), n = Inf)
