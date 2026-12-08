# GEE on the exploration of the repository (binary and continuous outcomes)
# Inspired by Lecture 07: the logistic GEE of slides 12-14 for the binary
# measure, the gaussian GEE of slides 25-26 for the continuous ones.
# In the slides GEE is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md.
# The measures come from the trajectories (extract_exploration.py):
# - reached_gold: a command named a file changed by the reference patch (1/0)
# - first_gold_step: the step of the first such command, without the steps that
#   read AGENTS.md (only for the runs that reached one)
# - explore_share: share of the steps that only explore (read-only commands),
#   without the steps that read AGENTS.md
# Run the script from the repo root, after the extraction:
#   python3 analysis/rq2/extract_exploration.py
#   Rscript analysis/rq2/gee_exploration.R

library(readr)
library(dplyr)
library(geepack)

# 1. Read the data
df <- read_csv("analysis/rq2/exploration.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of exploration.csv:
#
# language,task_id,model,run,reached_gold,first_gold_step,explore_share,agents_md_reads
# Go,caddyserver__caddy-4774,agents_md,1,1,2,0.6066,0

# 2. Preprocessing
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

df <- df %>%
  transmute(
    language,
    task_id = instance_id,
    model = condition,
    run,
    reached_gold,
    first_gold_step,
    explore_share,
    agents_md_reads
  ) %>%
  mutate(
    task_id = as.factor(task_id),
    model = factor(
      model,
      levels = c(reference_model, comparison_model)
    ),
    run = as.factor(run),
    reached_gold = as.integer(reached_gold)
  ) %>%
  arrange(task_id, model, run)

# 3. Fit a task-clustered logistic GEE on reached_gold (slide 13)
gee_reached <- geeglm(
  reached_gold ~ model,
  id = task_id,
  data = df,
  family = binomial(link = "logit"),
  corstr = "exchangeable",
  std.err = "san.se"
)

cat("\n==== reached_gold ====\n")
cat("\nFull GEE output:\n")
print(summary(gee_reached))

# Convert to Odds Ratio (slide 14)
beta <- coef(gee_reached)[[paste0("model", comparison_model)]]
odds_ratio <- exp(beta)

cat("\nOdds ratio (", comparison_model, " vs ", reference_model, "):\n", sep = "")
print(odds_ratio)

# 4. Fit a task-clustered gaussian GEE on first_gold_step (slide 25), on the
# runs that reached a file of the reference patch
gee_first <- geeglm(
  first_gold_step ~ model,
  id = task_id,
  data = df %>% filter(reached_gold == 1),
  family = gaussian(link = "identity"),
  corstr = "exchangeable",
  std.err = "san.se"
)

cat("\n==== first_gold_step (runs that reached the reference patch) ====\n")
cat("\nFull GEE output:\n")
print(summary(gee_first))

# 5. Fit a task-clustered gaussian GEE on explore_share (slide 25)
gee_share <- geeglm(
  explore_share ~ model,
  id = task_id,
  data = df %>% filter(!is.na(explore_share)),
  family = gaussian(link = "identity"),
  corstr = "exchangeable",
  std.err = "san.se"
)

cat("\n==== explore_share ====\n")
cat("\nFull GEE output:\n")
print(summary(gee_share))

# 6. Descriptive (not in the slides): the three measures, and the share of runs
# that read AGENTS.md, overall and per language
exploration_summary <- function(data) {
  data %>%
    summarise(
      runs = n(),
      reached_gold = mean(reached_gold),
      first_gold_step = mean(first_gold_step, na.rm = TRUE),
      explore_share = mean(explore_share, na.rm = TRUE),
      read_agents_md = mean(agents_md_reads > 0),
      .groups = "drop"
    )
}

cat("\nExploration per run:\n")
print(df %>% group_by(model) %>% exploration_summary())

cat("\nThe same, per language:\n")
print(df %>% group_by(language, model) %>% exploration_summary(), n = Inf)
