# Issues whose result changes with the file, for a closer look at their runs (RQ3, §4.3 of rq3/report.md)
# An issue counts as solved in a condition if at least one of its 3 runs is
# solved. Two sets:
# - gained: never solved without the file, solved at least once with it
# - lost:   solved at least once without the file, never with it
# For each issue: the solved runs out of 3 in each condition, and which runs
# (to know which trajectories to open).
# Writes analysis/rq3/flipped_issues.csv.
# Run the script from the repo root: Rscript analysis/rq3/flipped_issues.R

library(readr)
library(dplyr)

runs <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

issues <- runs %>%
  group_by(language, repo, task_id = instance_id) %>%
  summarise(
    solved_without = sum(resolved[condition == "no_agents_md"]),
    solved_with = sum(resolved[condition == "agents_md"]),
    runs_solved_without = paste(sort(run[condition == "no_agents_md" & resolved == 1]), collapse = ","),
    runs_solved_with = paste(sort(run[condition == "agents_md" & resolved == 1]), collapse = ","),
    .groups = "drop"
  )

flipped <- issues %>%
  mutate(set = case_when(
    solved_without == 0 & solved_with > 0 ~ "gained",
    solved_without > 0 & solved_with == 0 ~ "lost"
  )) %>%
  filter(!is.na(set)) %>%
  arrange(set, language, repo, task_id)

cat("\nGained: never solved without the file, solved at least once with it\n")
print(flipped %>% filter(set == "gained") %>% select(-set), n = Inf, width = Inf)

cat("\nLost: solved at least once without the file, never with it\n")
print(flipped %>% filter(set == "lost") %>% select(-set), n = Inf, width = Inf)

cat("\nIssues per set and language:\n")
print(table(flipped$set, flipped$language))

write_csv(flipped, "analysis/rq3/flipped_issues.csv")
