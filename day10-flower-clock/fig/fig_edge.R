# Linnaeus's 1751 opening hour vs when a species' photos start (10th percentile of photo time against nearby
# flowers), relative to a typical flower. Input: fig/species_c.csv. Output: fig/edge_scatter.png (1080 x 1350).
# Usage, from flower-clock/: Rscript fig/fig_edge.R <path to theme_lobelia.R>
source(commandArgs(TRUE)[1])
d <- read.csv("fig/species_c.csv")
# spread species that share an hour so their bars do not overlap
d$x <- d$open + ave(d$open, d$open, FUN = function(v) (seq_along(v) - (length(v) + 1) / 2) * 0.15)
# labels placed by hand in empty space: label x, y and justification
L <- merge(data.frame(
  common = c("goat's-beard", "chicory", "dandelion", "rain daisy", "lettuce", "scarlet pimpernel", "red sand-spurry"),
  lx = c(2.65, 4.36, 5.3, 6.88, 7.45, 8.45, 9.5),
  ly = c(-3.1, -1.06, 0.8, 1.65, -2.3, 1.9, 2.45),
  hj = c(0, 1, 0, 1, 0.5, 0.5, 0.5),
  vj = c(1, 0.5, 0.5, 0.5, 1, 0, 0)
), d[, c("common", "x", "rel")])
# Theil-Sen line: median of pairwise slopes, robust like the rank test
ij <- combn(nrow(d), 2)
ok <- d$open[ij[1, ]] != d$open[ij[2, ]]
b <- median((d$rel[ij[2, ok]] - d$rel[ij[1, ok]]) / (d$open[ij[2, ok]] - d$open[ij[1, ok]]))
a <- median(d$rel - b * d$open)
xr <- range(d$open)
hr <- function(h) paste(h, "am")
yl <- function(y) ifelse(y == 0, "typical", ifelse(y < 0, paste(-y, "h earlier"), paste(y, "h later")))
pt <- lobelia_cols[["accent"]]
g <- ggplot(d, aes(x, rel)) +
  annotate("text", x = 10.9, y = -3.6, label = "photos start earlier ↓", hjust = 1, size = 4.8,
           color = pt, fontface = "italic") +
  annotate("text", x = 2.6, y = 2.8, label = "photos start later ↑", hjust = 0, size = 4.8,
           color = lobelia_cols[["warm"]], fontface = "italic") +
  geom_hline(yintercept = 0, color = lobelia_cols[["muted"]], linetype = "22") +
  annotate("segment", x = xr[1], xend = xr[2], y = a + b * xr[1], yend = a + b * xr[2],
           color = lobelia_cols[["ink"]], linewidth = 1.1) +
  geom_linerange(aes(ymin = lo, ymax = hi), color = pt, linewidth = 0.8, alpha = 0.6) +
  geom_point(color = pt, size = 4) +
  geom_segment(data = L, aes(x = x, y = rel, xend = lx, yend = ly), color = lobelia_cols[["muted"]],
               linewidth = 0.4) +
  geom_text(data = L, aes(lx, ly, label = common, hjust = hj, vjust = vj), size = 5,
            color = lobelia_cols[["ink"]]) +
  scale_x_continuous(breaks = seq(3, 11, 2), labels = hr, limits = c(2.6, 11)) +
  scale_y_continuous(breaks = seq(-3, 2, 1), labels = yl, limits = c(-3.9, 2.95)) +
  labs(
    title = "The earlier Linnaeus listed a flower opening,\nthe earlier its photos start",
    subtitle = paste0(
      "26 species, 4,717 new iNaturalist photos tagged as flowering. Rank\n",
      "correlation 0.68 (95% CI 0.33 to 0.85). Pre-registered; of two earlier\n",
      "tests, one was inconclusive and one passed narrowly."
    ),
    x = "Hour Linnaeus listed it opening (Uppsala, 1751)",
    y = "When photos start, vs a typical flower",
    caption = paste0(
      "Photos start = 10th percentile of photo time vs other flowering\n",
      "plants within 25 km, same month. Ties spread slightly. Bars: 95%\n",
      "CI, not counting uncertainty in 'typical'. Line: Theil–Sen.\n",
      "Linnaeus, Philosophia Botanica (1751). Data: iNaturalist.\n",
      "Analysis: Claude (Opus 5.5) for Jaret Arnold."
    )
  ) +
  theme_lobelia(base_size = 16) +
  theme(
    plot.title = element_text(face = "bold", size = 19, lineheight = 1.05),
    plot.subtitle = element_text(color = "#444444", size = 14.5, margin = margin(t = 4, b = 12)),
    plot.caption = element_text(color = "#6f6f6f", size = 13, hjust = 0, lineheight = 1.1),
    plot.title.position = "plot", plot.caption.position = "plot"
  )
ggsave("fig/edge_scatter.png", g, width = 7.2, height = 9, dpi = 150, device = ragg::agg_png)
