# Photo height vs airborne LiDAR height, one dot per tree, one panel per city.
# Input: results/per_tree.csv, results/sites.csv. Output: figures/photo_vs_lidar.png. Usage: Rscript fig_scatter.R
source("../theme_lobelia.R")
t <- read.csv("results/per_tree.csv")
s <- read.csv("results/sites.csv")
t <- t[t$pool == "True" | t$pool == TRUE, ]
city <- c(vt = "Blacksburg, VA", wl = "Springfield, OR", pdx = "Portland, OR", nn = "Newport News, VA")
s$lab <- sprintf("%s\n%d trees, rank correlation %.2f", city[s$site], s$pool, s$rho)
t$lab <- factor(s$lab[match(t$site, s$site)], levels = s$lab)
photo_col <- "#c9662b" # the orange used for photo heights in the clip
br <- c(1, 2, 5, 10, 20, 40)
# Deming (orthogonal) fit on logs, as in results/sites.csv, drawn over each city's LiDAR range
fit <- do.call(rbind, lapply(split(t, t$lab), function(d) {
  x <- log(d$lidar_h)
  y <- log(d$h_photo)
  b <- (var(y) - var(x) + sqrt((var(y) - var(x))^2 + 4 * cov(x, y)^2)) / (2 * cov(x, y))
  a <- mean(y) - b * mean(x)
  xx <- range(d$lidar_h)
  data.frame(lab = d$lab[1], lidar_h = xx, h_photo = exp(a + b * log(xx)))
}))
first <- levels(t$lab)[1]
lab_df <- data.frame(
  lab = factor(first, levels = levels(t$lab)),
  lidar_h = c(30, 2.6), h_photo = c(44, 1.9),
  txt = c("photo = LiDAR", "trend (black line)"),
  col = c(lobelia_cols[["muted"]], lobelia_cols[["ink"]])
)
g <- ggplot(t, aes(lidar_h, h_photo)) +
  geom_abline(slope = 1, intercept = 0, color = lobelia_cols[["muted"]], linewidth = 0.7, linetype = "22") +
  geom_point(color = photo_col, alpha = 0.5, size = 2.2) +
  geom_line(data = fit, color = lobelia_cols[["ink"]], linewidth = 1.1) +
  geom_text(data = lab_df, aes(label = txt), color = lab_df$col, size = 4.2, hjust = c(1, 0)) +
  scale_x_log10(breaks = br, limits = c(0.85, 45)) +
  scale_y_log10(breaks = br, limits = c(0.85, 45)) +
  coord_equal() +
  facet_wrap(~lab, nrow = 1) +
  labs(
    title = "Height from one photo vs airborne LiDAR, one dot per tree",
    x = "height from airborne LiDAR (m)", y = "height from one photo (m)"
  ) +
  theme_lobelia(15) +
  theme(
    plot.title = element_text(size = 16, color = lobelia_cols[["ink"]]), plot.title.position = "plot",
    strip.text = element_text(size = 13, hjust = 0, color = lobelia_cols[["ink"]]),
    panel.spacing = unit(1.4, "lines")
  )
ggsave("figures/photo_vs_lidar.png", g, width = 12, height = 5.2, dpi = 200, bg = "#fbfaf7")
