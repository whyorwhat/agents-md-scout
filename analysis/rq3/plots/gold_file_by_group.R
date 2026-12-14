# Figure of RQ3: files whose code map lists a file to change, by group of issues
# For the issues helped (solved in more runs with the file than without it),
# unchanged and hurt (solved in fewer), the share whose file lists a file of the
# reference patch (lists_gold_file), on all the issues and per language
# (descriptive).
# Run analysis/rq3/wilcoxon_features.R first: it writes issue_groups.csv.
# Writes report/figures/rq3_gold_file.pdf.
# Run the script from the repo root: Rscript analysis/rq3/plots/gold_file_by_group.R

library(readr)
library(dplyr)
library(ggplot2)

# 1. Read the data: one row per issue, with its group and lists_gold_file
issues <- read_csv("analysis/rq3/issue_groups.csv", show_col_types = FALSE)
stopifnot(nrow(issues) == 134)

# 2. The share per group, on all the issues and per language
shares <- bind_rows(issues, issues %>% mutate(language = "All")) %>%
  group_by(language, group) %>%
  summarise(
    with_gold = sum(lists_gold_file),
    issues = n(),
    share = with_gold / issues,
    .groups = "drop"
  ) %>%
  mutate(
    language = factor(language, levels = c("All", "Python", "Go", "C/C++")),
    group = factor(
      group,
      levels = c("helped", "unchanged", "hurt"),
      labels = c("Helped", "Unchanged", "Hurt")
    )
  )

print(shares %>% arrange(language, group), n = Inf)

# 3. Plot: the three groups side by side, labeled with the counts
plot <- ggplot(shares, aes(x = language, y = share, fill = group)) +
  geom_col(position = position_dodge(width = 0.85), width = 0.8) +
  geom_text(
    aes(label = paste0(with_gold, "/", issues)),
    position = position_dodge(width = 0.85),
    vjust = -0.4, size = 2.4
  ) +
  scale_y_continuous(labels = scales::percent, limits = c(0, 1.08), breaks = seq(0, 1, 0.25)) +
  scale_fill_manual(values = c("Helped" = "#2b6cb0", "Unchanged" = "grey65", "Hurt" = "#c05621")) +
  labs(x = NULL, y = "Files listing a file to change", fill = NULL) +
  theme_bw(base_size = 9) +
  theme(legend.position = "right", panel.grid.major.x = element_blank())

ggsave("report/figures/rq3_gold_file.pdf", plot, width = 5, height = 2.3)
cat("\nWrote report/figures/rq3_gold_file.pdf\n")
