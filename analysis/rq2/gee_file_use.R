# GEE on the use of the commands and paths listed in AGENTS.md (binary and
# continuous outcomes)
# Inspired by Lecture 07: the logistic GEE of slides 12-14 for the binary
# measure, the gaussian GEE of slides 25-26 for the continuous one.
# In the slides GEE is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md. In both, the measures use
# the same issue's file: without the file they count the listed commands and
# paths the agent uses anyway (the baseline).
# The measures come from the trajectories (extract_file_use.py):
# - ran_listed_command: the agent ran at least one command listed in the file,
#   whole (1/0)
# - path_share: share of the paths listed in the file that the agent names
# Run the script from the repo root, after the extraction:
#   python3 analysis/rq2/extract_file_use.py
#   Rscript analysis/rq2/gee_file_use.R

library(readr)
library(dplyr)
library(geepack)

# 1. Read the data
df <- read_csv("analysis/rq2/file_use.csv", show_col_types = FALSE)

# Expected format, after renaming the columns of file_use.csv:
#
# language,repo,task_id,model,run,ran_listed_command,used_commands,listed_commands,path_share
# Go,caddyserver/caddy,caddyserver__caddy-4774,agents_md,1,1,2,7,0.25

# 2. Preprocessing
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

df <- df %>%
  transmute(
    language,
    repo,
    task_id = instance_id,
    model = condition,
    run,
    ran_listed_command,
    used_commands,
    listed_commands,
    path_share
  ) %>%
  mutate(
    task_id = as.factor(task_id),
    model = factor(
      model,
      levels = c(reference_model, comparison_model)
    ),
    run = as.factor(run),
    ran_listed_command = as.integer(ran_listed_command)
  ) %>%
  arrange(task_id, model, run)

# 3. Fit a task-clustered logistic GEE on ran_listed_command (slide 13)
gee_commands <- geeglm(
  ran_listed_command ~ model,
  id = task_id,
  data = df,
  family = binomial(link = "logit"),
  corstr = "exchangeable",
  std.err = "san.se"
)

cat("\n==== ran_listed_command ====\n")
cat("\nFull GEE output:\n")
print(summary(gee_commands))

# Convert to Odds Ratio (slide 14)
beta <- coef(gee_commands)[[paste0("model", comparison_model)]]
odds_ratio <- exp(beta)

cat("\nOdds ratio (", comparison_model, " vs ", reference_model, "):\n", sep = "")
print(odds_ratio)

# 4. Fit a task-clustered gaussian GEE on path_share (slide 25)
gee_paths <- geeglm(
  path_share ~ model,
  id = task_id,
  data = df,
  family = gaussian(link = "identity"),
  corstr = "exchangeable",
  std.err = "san.se"
)

cat("\n==== path_share ====\n")
cat("\nFull GEE output:\n")
print(summary(gee_paths))

# 5. Descriptive (not in the slides): the measures, with the share of the
# listed commands that the agent ran, overall, per language and per repository
file_use_summary <- function(data) {
  data %>%
    summarise(
      runs = n(),
      ran_listed_command = mean(ran_listed_command),
      command_share = mean(used_commands / listed_commands),
      path_share = mean(path_share),
      .groups = "drop"
    )
}

cat("\nUse of the file's commands and paths, per run:\n")
print(df %>% group_by(model) %>% file_use_summary())

cat("\nThe same, per language:\n")
print(df %>% group_by(language, model) %>% file_use_summary(), n = Inf)

cat("\nThe same, per repository:\n")
print(df %>% group_by(language, repo, model) %>% file_use_summary(), n = Inf)
