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
#   (the 4-gram precision of BLEU, slide 20); readme_overlap_other: the same
#   with the guides of the other repositories of the same language (chance level)
# - guide_words, brevity_penalty: the length of README and CONTRIBUTING and the
#   brevity penalty BLEU would apply to the file (slide 20), not used
# - commands_in_guides: share of the listed commands in README and CONTRIBUTING
# - lists_gold_file: a listed path is a file of the reference patch (1/0)
# Run the script from the repo root, after the extraction:
#   python3 analysis/rq3/extract_file_features.py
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
      readme_overlap_other = mean(readme_overlap_other),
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

# Why only the 4-gram precision of BLEU: the guides are much longer than the
# files, so the brevity penalty of slide 20 would measure their length
cat("\nWords of README and CONTRIBUTING:\n")
print(summary(df$guide_words))
cat("\nBrevity penalty BLEU would apply to the file:\n")
print(summary(df$brevity_penalty))
