# When the agent reads AGENTS.md (descriptive)
# Not in Lecture 07: the step of the first read exists only in the runs with the
# file, so there is no condition to compare it with, and no test.
# The measures come from the trajectories (extract_exploration.py):
# - first_agents_md_step: the first step that only reads and names AGENTS.md,
#   counted from the first model call (empty if the agent never reads it)
# - read_before_gold: 1 if that step comes before the first command naming a
#   file of the reference patch (or no command names one), 0 otherwise
# Run the script from the repo root, after the extraction:
#   python3 analysis/rq2/extract_exploration.py
#   Rscript analysis/rq2/agents_md_reading.R

library(readr)
library(dplyr)

# 1. Read the data
df <- read_csv("analysis/rq2/exploration.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of exploration.csv:
#
# language,task_id,model,run,first_agents_md_step,read_before_gold
# Go,caddyserver__caddy-4943,agents_md,1,2,1

# 2. Preprocessing: only the runs with the file
df <- df %>%
  transmute(
    language,
    task_id = instance_id,
    model = condition,
    run,
    first_agents_md_step,
    read_before_gold
  ) %>%
  filter(model == "agents_md")

# 3. When the agent first reads AGENTS.md, overall and per language
reading_summary <- function(data) {
  data %>%
    summarise(
      runs = n(),
      read = sum(!is.na(first_agents_md_step)),
      read_share = mean(!is.na(first_agents_md_step)),
      at_step_1 = sum(first_agents_md_step == 1, na.rm = TRUE),
      by_step_3 = sum(first_agents_md_step <= 3, na.rm = TRUE),
      median_step = median(first_agents_md_step, na.rm = TRUE),
      after_step_10 = sum(first_agents_md_step > 10, na.rm = TRUE),
      before_gold = sum(read_before_gold == 1, na.rm = TRUE),
      .groups = "drop"
    )
}

cat("\nFirst read of AGENTS.md (runs with the file; counts among the runs that read it):\n")
print(df %>% reading_summary() %>% mutate(language = "All", .before = 1) %>%
        bind_rows(df %>% group_by(language) %>% reading_summary()), width = Inf)

# 4. Distribution of the step of the first read
cat("\nStep of the first read (runs that read it):\n")
print(table(cut(df$first_agents_md_step, breaks = c(0, 1, 2, 3, 5, 10, Inf),
                labels = c("1", "2", "3", "4-5", "6-10", ">10"))))
