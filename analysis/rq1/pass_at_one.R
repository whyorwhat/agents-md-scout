# pass@1
# Inspired by Lecture 07, slides 8-11 and 13.
# In the slides pass@k is applied to compare models; here, we compare the
# 2 conditions: no_agents_md (reference) vs agents_md.
# Run the script from the repo root: Rscript analysis/rq1/pass_at_one.R

library(readr)
library(dplyr)

# 1. Read the data
df <- read_csv("data/solver_runs_cluster/summary.csv", show_col_types = FALSE)

# Expected format (slide 13), after renaming the columns of summary.csv:
#
# task_id,model,run,passed
# caddyserver__caddy-4774,agents_md,1,1

# 2. Preprocessing
reference_model  <- "no_agents_md"
comparison_model <- "agents_md"

df <- df %>%
  transmute(
    language,
    task_id = instance_id,
    model = condition,
    run,
    passed = resolved
  ) %>%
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

# Every model has every task in every run, so N is the same in each pass@1
stopifnot(all(count(df, model, run)$n == n_distinct(df$task_id)))

# 3. pass@1 for model m in repetition r (slide 11):
#    pass@1_{m,r} = 1/N * sum_i P_imr
pass1_runs <- df %>%
  group_by(model, run) %>%
  summarise(pass1 = mean(passed), .groups = "drop")

cat("\npass@1 per repetition:\n")
print(pass1_runs)

# 4. Mean pass@1 and SD across the repetitions (slide 11)
pass1 <- pass1_runs %>%
  group_by(model) %>%
  summarise(mean_pass1 = mean(pass1), sd_pass1 = sd(pass1), runs = n())

cat("\npass@1, mean and SD across the repetitions:\n")
print(pass1)

# 5. The same, per language (RQ1: is the effect different across languages?)
pass1_runs_lang <- df %>%
  group_by(language, model, run) %>%
  summarise(N = n(), pass1 = mean(passed), .groups = "drop")

cat("\npass@1 per repetition, per language:\n")
print(pass1_runs_lang, n = Inf)

pass1_lang <- pass1_runs_lang %>%
  group_by(language, model) %>%
  summarise(N = first(N), mean_pass1 = mean(pass1), sd_pass1 = sd(pass1),
            runs = n(), .groups = "drop")

cat("\npass@1 per language, mean and SD across the repetitions:\n")
print(pass1_lang, n = Inf)
