# Shared canvas + palette for the flat (non-3D) day-12 mockups. 1600x900 px canvas, y measured from the top.
suppressPackageStartupMessages({library(ggplot2); library(jsonlite)})
source("/home/mjarnold/advent-work/theme_lobelia.R")
pal <- c(bg = "#f7f1df", ink = "#2b2a22", muted = "#7a735f", virus = "#6d2c55", virus2 = "#c48fb0", pale = "#e2dcc4",
         green = "#5f8f3e", match = "#3f9a52", miss = "#c0392b", A = "#4e8a5b", C = "#3f6fa8", G = "#c98f22", T = "#b5473f", N = "#9a9488")
fam <- "Lato"
Y <- function(y) 900 - y  # helpers take y from the top; ggplot gets 900 - y
canvas <- function() ggplot() + coord_fixed(xlim = c(0, 1600), ylim = c(0, 900), expand = FALSE) + theme_void() +
  theme(plot.background = element_rect(fill = pal[["bg"]], color = NA), plot.margin = margin(0, 0, 0, 0))
txt <- function(x, y, l, size = 5, col = pal[["ink"]], face = "plain", hj = 0, vj = 0.5, lh = 1.0)
  annotate("text", x = x, y = Y(y), label = l, hjust = hj, vjust = vj, family = fam, size = size, color = col, fontface = face, lineheight = lh)
save_png <- function(p, f) { ragg::agg_png(f, width = 1600, height = 900, res = 100); print(p); invisible(dev.off()); cat("wrote", f, "\n") }
fmt <- function(x) format(round(x), big.mark = ",", scientific = FALSE)
d <- read.delim("results/test3_share.tsv")
stopifnot(nrow(d) == 1496, length(unique(d$bioproject)) == 118)
van <- d[d$bioproject == "PRJNA974693", ]
stopifnot(nrow(van) == 36, all(van$top_virus == "CymMV"))
van$month <- as.integer(sub(".*Month (\\d).*", "\\1", van$group))
van$line <- sub(".*cultivar=(AC\\d+).*", "\\1", van$group)
van$tissue <- ifelse(grepl("Epicarp", van$group), "skin", "interior")
rng <- sprintf("%d–%d%%", floor(100 * min(van$virus_share)), round(100 * max(van$virus_share)))
stopifnot(rng == "43–83%")
