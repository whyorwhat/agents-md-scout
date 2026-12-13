# Why GEE: the runs of the same issue are not independent.
# Inspired by Lecture 07, slides 12-14: if a task is easy, its runs are almost all
# solved; if it is hard, almost none. Here: for each issue, how many of its 6 runs
# (3 with the file, 3 without) are solved, and how many issues have the same result
# in all 6 runs.
# Run the script from the repo root: Rscript analysis/rq1/runs_agreement.R

library(readr)
library(dplyr)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

# 2. Solved runs out of 6 for each issue (3 with file + 3 without file)
per_issue <- df %>%
  group_by(instance_id) %>%
  summarise(solved_runs = sum(resolved), runs = n(), .groups = "drop")

stopifnot(all(per_issue$runs == 6))

cat("\nIssues by the number of solved runs out of 6:\n")
print(table(solved_runs = factor(per_issue$solved_runs, levels = 0:6)))

# 3. Issues with the same result in all 6 runs
always <- sum(per_issue$solved_runs == 6)
never <- sum(per_issue$solved_runs == 0)
cat(
  "\nSame result in all 6 runs: ", always + never, " of ", nrow(per_issue), " issues (",
  always, " always solved, ", never, " never solved)\n",
  sep = ""
)
