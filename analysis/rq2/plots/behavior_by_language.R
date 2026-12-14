# Figure of RQ2: how the solver works with and without the file, per language
# Three shares of runs, for each condition and language (descriptive):
# - ran the tests: the agent ran the repository's tests at least once (tests.csv)
# - ran a command of the file: the agent ran at least one command listed in the
#   issue's file (file_use.csv); the runs without the file use the same issue's
#   file as a baseline
# - read AGENTS.md: the agent read the file at least once (exploration.csv); it
#   exists only with the file
# Run the extraction scripts of RQ2 first: extract_tests.py, extract_file_use.py
# and extract_exploration.py.
# Writes report/figures/rq2_behavior.pdf.
# Run the script from the repo root: Rscript analysis/rq2/plots/behavior_by_language.R

library(readr)
library(dplyr)
library(tidyr)
library(ggplot2)

# 1. Read the data: one row per run in each file
tests <- read_csv("analysis/rq2/tests.csv", show_col_types = FALSE)
file_use <- read_csv("analysis/rq2/file_use.csv", show_col_types = FALSE)
exploration <- read_csv("analysis/rq2/exploration.csv", show_col_types = FALSE)

runs <- tests %>%
  select(condition, run, language, instance_id, ran_tests) %>%
  inner_join(
    file_use %>% select(condition, run, instance_id, ran_listed_command),
    by = c("condition", "run", "instance_id")
  ) %>%
  inner_join(
    exploration %>%
      mutate(read_agents_md = as.integer(!is.na(first_agents_md_step))) %>%
      select(condition, run, instance_id, read_agents_md),
    by = c("condition", "run", "instance_id")
  )
stopifnot(nrow(runs) == 804)

# 2. The shares, on all the issues and per language
measures <- c(
  ran_tests = "Ran the tests",
  ran_listed_command = "Ran a command of the file",
  read_agents_md = "Read AGENTS.md"
)

shares <- bind_rows(runs, runs %>% mutate(language = "All")) %>%
  pivot_longer(names(measures), names_to = "measure", values_to = "value") %>%
  group_by(measure, language, condition) %>%
  summarise(share = mean(value), .groups = "drop") %>%
  # Without the file there is no AGENTS.md to read
  filter(!(measure == "read_agents_md" & condition == "no_agents_md")) %>%
  mutate(
    measure = factor(measures[measure], levels = measures),
    language = factor(language, levels = c("All", "Python", "Go", "C/C++")),
    condition = factor(
      condition,
      levels = c("no_agents_md", "agents_md"),
      labels = c("Without the file", "With the file")
    )
  )

print(shares %>% arrange(measure, language, condition), n = Inf)

# 3. Plot: one panel per measure, the two conditions side by side
plot <- ggplot(shares, aes(x = language, y = share, fill = condition)) +
  geom_col(position = position_dodge2(preserve = "single", padding = 0.1), width = 0.8) +
  geom_text(
    aes(label = round(100 * share)),
    position = position_dodge2(preserve = "single", width = 0.8, padding = 0.1),
    vjust = -0.4, size = 2.4
  ) +
  facet_wrap(~measure, nrow = 1) +
  scale_y_continuous(labels = scales::percent, limits = c(0, 1.08), breaks = seq(0, 1, 0.25)) +
  scale_fill_manual(values = c("Without the file" = "grey65", "With the file" = "#2b6cb0")) +
  labs(x = NULL, y = "Share of runs", fill = NULL) +
  theme_bw(base_size = 9) +
  theme(legend.position = "bottom", panel.grid.major.x = element_blank())

ggsave("report/figures/rq2_behavior.pdf", plot, width = 6.2, height = 2.6)
cat("\nWrote report/figures/rq2_behavior.pdf\n")
