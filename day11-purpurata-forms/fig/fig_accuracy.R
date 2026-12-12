# Balanced accuracy (95% CI) of each feature set on each axis: Flickr cross-validation vs held-out judged photos.
# Input: fig/accuracy.csv. Output: fig/accuracy.png (1600 x 1100).
# Usage, from day11-purpurata-forms/: Rscript fig/fig_accuracy.R <path to theme_lobelia.R>
source(commandArgs(TRUE)[1])
d <- read.csv("fig/accuracy.csv")
d$feature <- factor(d$feature, levels = rev(c("OrchidCLIP", "BioCLIP 2", "3x3 grid histogram", "color histogram")))
d$axis <- factor(d$axis, levels = unique(d$axis))
d$test <- factor(d$test, levels = c("Flickr, cross-validated", "judged plants, held out"))
ch <- unique(d[, c("axis", "chance")])
pd <- position_dodge(width = 0.6)
g <- ggplot(d, aes(ba, feature, color = test, shape = test)) +
  geom_vline(data = ch, aes(xintercept = chance), color = lobelia_cols[["muted"]], linetype = "22") +
  geom_errorbar(aes(xmin = lo, xmax = hi), width = 0, linewidth = 0.8, position = pd, orientation = "y") +
  geom_point(size = 3.2, position = pd, fill = "#fbfaf7", stroke = 1.2) +
  facet_wrap(~axis, ncol = 2) +
  scale_color_manual(values = c(lobelia_cols[["muted"]], lobelia_cols[["accent"]])) +
  scale_shape_manual(values = c(21, 16)) +
  scale_x_continuous(limits = c(0, 1), labels = function(x) paste0(100 * x, "%")) +
  labs(x = "balanced accuracy (average hit rate per form); dashed: guessing", y = NULL) +
  theme_lobelia(17) +
  theme(strip.text = element_text(face = "bold.italic", hjust = 0, size = 16), panel.spacing = unit(1.4, "lines"))
ggsave("fig/accuracy.png", g, width = 1600, height = 1100, units = "px", dpi = 130)
