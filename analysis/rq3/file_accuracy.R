# Accuracy of the generated files (descriptive, not in the slides)
# One generated file per issue, given to the agent only in the condition
# agents_md: there is no condition to compare with, so the measures are only
# described, overall, per language and per repository.
# The measures come from the files and the repositories (extract_file_features.py):
# - words: the length of the file
# - listed_commands, listed_paths: the commands and paths listed in the file
# - path_exists_share: share of the listed paths that exist at the base commit
# - existing_symbols / listed_symbols: symbols named after a path that are in it
# - readme_overlap: share of the file's word 4-grams in README and CONTRIBUTING
#   (the 4-gram precision of BLEU, slide 20); shared_4grams: their number
# - guide_words, brevity_penalty: the length of README and CONTRIBUTING and the
#   brevity penalty BLEU would apply to the file (slide 20), not used
# - commands_in_guides: share of the listed commands in README and CONTRIBUTING
# - lists_gold_file: a listed path is a file of the reference patch (1/0)
# It also describes the listed paths that do not exist (missing_paths.csv),
# sorted into kinds by rules, and the listed commands that the solver runs,
# by their status (command_outcomes.csv, from extract_command_outcomes.py).
# Run the script from the repo root, after the extraction:
#   python3 analysis/rq3/extract_file_features.py
#   python3 analysis/rq3/extract_command_outcomes.py
#   Rscript analysis/rq3/file_accuracy.R

library(readr)
library(dplyr)

# 1. Read the data (one row per issue)
df <- read_csv("analysis/rq3/file_features.csv", show_col_types = FALSE)

# 2. Describe the files
accuracy_summary <- function(data) {
  data %>%
    summarise(
      files = n(),
      words = mean(words),
      commands = mean(listed_commands),
      paths = mean(listed_paths),
      paths_exist = sum(existing_paths) / sum(listed_paths),
      all_paths_exist = mean(existing_paths == listed_paths),
      symbols_exist = sum(existing_symbols) / sum(listed_symbols),
      readme_overlap = mean(readme_overlap),
      commands_in_guides = mean(commands_in_guides),
      lists_gold_file = mean(lists_gold_file),
      .groups = "drop"
    )
}

options(width = 200)

cat("\nThe generated files:\n")
print(df %>% accuracy_summary(), width = Inf)

cat("\nThe same, per language:\n")
print(df %>% group_by(language) %>% accuracy_summary(), width = Inf)

cat("\nThe same, per repository:\n")
print(df %>% group_by(language, repo) %>% accuracy_summary(), n = Inf, width = Inf)

cat("\nLength of the files (words):\n")
print(summary(df$words))

cat("\nReadme overlap (share of 4-grams):\n")
print(summary(df$readme_overlap))
cat("Files with no 4-gram in the guides:", sum(df$readme_overlap == 0), "\n")
cat("\nNumber of the file's 4-grams that are in the guides:\n")
print(summary(df$shared_4grams))
cat("Files with the most:", df$instance_id[df$shared_4grams == max(df$shared_4grams)], "\n")

# Why only the 4-gram precision of BLEU: the guides are much longer than the
# files, so the brevity penalty of slide 20 would measure their length
cat("\nWords of README and CONTRIBUTING:\n")
print(summary(df$guide_words))
cat("\nBrevity penalty BLEU would apply to the file:\n")
print(summary(df$brevity_penalty))

# 3. The listed paths that do not exist, sorted into kinds by rules on the path
missing <- read_csv("analysis/rq3/missing_paths.csv", show_col_types = FALSE)

missing <- missing %>%
  mutate(kind = case_when(
    startsWith(path, "/work/") ~ "the generator's working folder (wrong)",
    grepl("^(github\\.com|golang\\.org)/", path) ~ "Go module path (not a path of the repository)",
    grepl("Test[A-Z]", path) ~ "name of a Go test (not a path)",
    startsWith(path, "unit/") ~ "name of a Redis test unit (not a path)",
    grepl("^src/(redis|valkey)-", path) ~ "program built by the build",
    TRUE ~ "other"
  ))

cat("\nListed paths that do not exist, by kind:\n")
print(missing %>% count(kind, sort = TRUE), width = Inf)

# 4. The listed commands, by whether the solver runs them and their status
outcomes <- read_csv("analysis/rq3/command_outcomes.csv", show_col_types = FALSE)

command_summary <- function(data) {
  data %>%
    summarise(
      listed = n(),
      run_by_solver = sum(status != "not used"),
      works = sum(status == "works"),
      broken = sum(status == "broken"),
      timeout = sum(status == "timeout"),
      unclear = sum(status == "unclear"),
      .groups = "drop"
    )
}

cat("\nListed commands and their status, among those the solver runs:\n")
print(outcomes %>% command_summary(), width = Inf)
print(outcomes %>% group_by(language) %>% command_summary(), width = Inf)
