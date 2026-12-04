# House style for the R figures in this repository.
library(ggplot2)

lobelia_cols <- c(ink = "#1b1b1b", muted = "#8a8a8a", accent = "#3f6fb5", warm = "#c9662b", grid = "#e6e3dc")

theme_lobelia <- function(base_size = 15) {
  theme_minimal(base_size = base_size) +
    theme(
      plot.background = element_rect(fill = "#fbfaf7", color = NA),
      panel.grid.minor = element_blank(),
      panel.grid.major = element_line(color = lobelia_cols[["grid"]], linewidth = 0.4),
      axis.title = element_text(color = lobelia_cols[["ink"]]),
      axis.text = element_text(color = "#444444"),
      legend.position = "top",
      legend.title = element_blank(),
      legend.justification = "left",
      plot.margin = margin(14, 18, 12, 14)
    )
}
