# How well the model's UV guess matches the real UV pattern in each held-out flower, against the
# simplest rule (UV = how bright that spot looks to us). Points below the line: the simple rule
# did better.
# Input: out/scores.csv. Output: out/model_vs_brightness.png. Usage: Rscript results_fig.R
source("../theme_lobelia.R")
s <- read.csv("out/scores.csv")
s <- s[s$run == "A" | grepl("^B[0-9]$", s$run), ]
lv <- c(
  "13 photos by another photographer",
  "45 flowers, each scored by a model\ntrained without its genus"
)
s$test <- factor(ifelse(s$run == "A", lv[1], lv[2]), levels = lv)
s <- s[order(s$test, decreasing = TRUE), ] # the 13 drawn on top
g <- ggplot(s, aes(brightness, unet, color = test, size = test)) +
  geom_abline(slope = 1, intercept = 0, color = lobelia_cols[["muted"]], linewidth = 0.8) +
  geom_point(alpha = 0.9) +
  scale_color_manual(values = c(lobelia_cols[["warm"]], "#C9C9C4")) +
  scale_size_manual(values = c(4, 2.4)) +
  guides(color = guide_legend(ncol = 1)) +
  coord_equal(xlim = c(-0.6, 0.9), ylim = c(-0.6, 0.9)) +
  labs(
    title = "One dot per flower. Below the line, brightness won.",
    x = "how well brightness alone matches the real UV\n(correlation r, 1 = perfect)",
    y = "how well the model matches the real UV (r)"
  ) +
  theme_lobelia() +
  theme(
    plot.title = element_text(size = 15, color = lobelia_cols[["ink"]]),
    plot.title.position = "plot",
    legend.location = "plot"
  )
ggsave("out/model_vs_brightness.png", g, width = 6.4, height = 7.2, dpi = 200)
