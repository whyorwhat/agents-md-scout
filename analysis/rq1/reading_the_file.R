# pass@1 of the runs with the file, by whether the agent reads it (descriptive)
# The condition agents_md offers the file; about half of its runs never read it.
# For the runs with the file, split into those that read AGENTS.md and those
# that do not, this compares their pass@1 with the run without the file of the
# same issue and the same run number (its baseline). If the effect of the file
# came from its content, it would show only in the runs that read it.
# The two groups cannot be compared with each other: the agent reads the file
# more often on hard issues, so each group is compared with its own baseline.
# Run the RQ2 extraction first (analysis/rq2/extract_exploration.py), which
# writes exploration.csv with the first step that reads AGENTS.md.
# It also prints the table of the Python runs in the report.
# Run the script from the repo root: Rscript analysis/rq1/reading_the_file.R

library(readr)
library(dplyr)

# 1. Read the data: the result of each run, and whether it read AGENTS.md
runs <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)
exploration <- read_csv("analysis/rq2/exploration.csv", show_col_types = FALSE)

with_file <- runs %>%
  filter(condition == "agents_md") %>%
  inner_join(
    exploration %>%
      filter(condition == "agents_md") %>%
      transmute(instance_id, run, read_file = !is.na(first_agents_md_step)),
    by = c("instance_id", "run")
  ) %>%
  select(language, instance_id, run, read_file, solved_with = resolved)

# 2. The baseline: the run without the file of the same issue and run number
paired <- with_file %>%
  inner_join(
    runs %>%
      filter(condition == "no_agents_md") %>%
      select(instance_id, run, solved_without = resolved),
    by = c("instance_id", "run")
  )
stopifnot(nrow(paired) == 402)

# 3. pass@1 of each group, with the file and in its baseline
compare <- function(data) {
  data %>%
    summarise(
      runs = n(),
      with_file = mean(solved_with),
      without_file = mean(solved_without),
      change_points = 100 * (with_file - without_file),
      .groups = "drop"
    )
}

options(width = 200)
cat("\nRuns with the file that read AGENTS.md, and their pass@1 against the same runs without the file:\n")
print(bind_rows(paired, paired %>% mutate(language = "All")) %>%
  group_by(language, read_file) %>%
  compare(), n = Inf, width = Inf)

# 4. The table of the report: the Python runs with the file, by whether they
# read it. The difference is in percentage points of pass@1.
python <- paired %>%
  filter(language == "Python") %>%
  group_by(read_file) %>%
  compare() %>%
  arrange(desc(read_file)) %>%
  mutate(group = ifelse(read_file, "Read file", "Never read file"))

cat("\nTable of the report (Python):\n")
print(as.data.frame(python %>% transmute(
  group,
  runs,
  solved_with_file = sprintf("%.1f%%", 100 * with_file),
  solved_without_file = sprintf("%.1f%%", 100 * without_file),
  difference_points = sprintf("%+.1f", change_points)
)), row.names = FALSE)
