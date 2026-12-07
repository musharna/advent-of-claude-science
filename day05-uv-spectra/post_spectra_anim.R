# Animated versions of the two spectra cards (same data and layout as post_spectra_cards.R).
# Inputs: out/post_spectra/{hexagon,gain,rainbow}.csv, out/band/scores.csv.
# Outputs: out/post_spectra/anim/{a1,a2}/frame_%04d.png (1080 x 1350, 30 fps); ffmpeg adds the fades.
# Run: Rscript post_spectra_anim.R [a1|a2|both] [first_frame last_frame]
suppressMessages({library(ggplot2); library(dplyr); library(readr)})
BG <- "#101215"; INK <- "#F2EFE9"; MUTED <- "#9AA0A8"; F <- "Lato"; FPS <- 30; SEC <- 8
card <- function() theme_void(base_family = F) +
  theme(plot.background = element_rect(fill = BG, color = NA), plot.margin = margin(0, 0, 0, 0))
save <- function(p, f) ggsave(f, p, width = 5.4, height = 6.75, dpi = 200, device = ragg::agg_png, bg = BG)
cl <- function(x) pmin(pmax(x, 0), 1)
ease <- function(x) 1 - (1 - cl(x))^3
pop <- function(x) { x <- cl(x); 1 + 2.70158 * (x - 1)^3 + 1.70158 * (x - 1)^2 }  # ease-out-back
seg <- function(t, a, b) cl((t - a) / (b - a))
source("flowers.R")  # shade(), flower() by genus
mix <- function(a, b, u) rgb(colorRamp(c(a, b), space = "Lab")(u), maxColorValue = 255)

# ---- animation 1: you see -> a bee sees ----
m <- read_csv("out/post_spectra/hexagon.csv", show_col_types = FALSE)
pick <- head((m |> distinct(pair, hex_dist) |> arrange(-hex_dist))$pair, 4)
rows <- m |> filter(pair %in% pick) |> mutate(r = match(pair, pick), y = 85 - (r - 1) * 19.8,
                                              dx = ifelse(side == "left", 0, 16), gen = sub(" .*", "", name))
uvtag <- rows |> group_by(pair) |> slice_max(uv, n = 1) |> ungroup()
frame1 <- function(t) {
  fl <- bind_rows(lapply(seq_len(nrow(rows)), function(i) with(rows[i, ], {
    th <- 0.2 + 0.12 * (r - 1) + 0.08 * (side == "right")       # human flower pops in
    tb <- 1.4 + 0.3 * (r - 1) + 0.08 * (side == "right")        # bee flower pops in, in its bee color
    bind_rows(flower(14 + dx, y, 6.6 * pop(seg(t, th, th + 0.5)), human, paste(pair, side, "h"), gen),
              flower(62 + dx, y, 6.6 * pop(seg(t, tb, tb + 0.45)), bee_model, paste(pair, side, "b"), gen))
  })))
  lab_a <- ease(seg(t, 0.4 + 0.12 * (rows$r - 1), 0.8 + 0.12 * (rows$r - 1)))
  arr_a <- ease(seg(t, 1.2 + 0.3 * (0:3), 1.5 + 0.3 * (0:3)))
  tag_s <- pop(seg(t, 1.9 + 0.3 * (uvtag$r - 1), 2.2 + 0.3 * (uvtag$r - 1)))
  p <- ggplot() +
    annotate("text", x = 6, y = 116.5, label = "These flowers match, to us.", hjust = 0, family = F,
             fontface = "bold", size = 9.2, color = INK, alpha = ease(seg(t, 0, 0.5))) +
    annotate("text", x = 6, y = 108.5, label = "A bee sees two colors.", hjust = 0, family = F,
             fontface = "bold", size = 9.2, color = "#B79CFF", alpha = ease(seg(t, 0.8, 1.2))) +
    annotate("text", x = 22, y = 100, label = "you see", family = F, size = 5.6, color = INK,
             alpha = ease(seg(t, 0, 0.4))) +
    annotate("text", x = 70, y = 100, label = "a bee sees", family = F, size = 5.6, color = INK,
             alpha = ease(seg(t, 1.0, 1.4))) +
    annotate("text", x = 70, y = 95.6, label = "more UV looks bluer", family = F, size = 3.6,
             color = "#B79CFF", alpha = ease(seg(t, 1.9, 2.3))) +
    annotate("text", x = ifelse(rows$side == "left", 14, 30), y = rows$y - 8.6, label = rows$gen,
             family = F, fontface = "italic", size = 3.3, color = MUTED, alpha = lab_a) +
    annotate("text", x = 46, y = 85 - (0:3) * 19.8, label = "→", size = 9, color = "#5A606A",
             family = F, alpha = arr_a) +
    annotate("text", x = 6, y = 3.5, hjust = 0, vjust = 0, family = F, size = 2.85, color = "#7C828B",
             lineheight = 1.15, label = paste(
               "Colors from one measured petal area per flower (FReD). Bee view: honeybee color-vision model,",
               "UV/blue/green receptors shown as blue/green/red. Pairs: the 4 the bee model separates most, of 12",
               "near-identical human color matches whose UV differs by 15+ points. UV tag: more UV reflected.", sep = "\n"))
  if (nrow(fl)) p <- p + geom_polygon(data = fl, aes(x, y, group = g, fill = fill), color = NA)
  for (i in which(tag_s > 0.05)) with(uvtag[i, ], {
    p <<- p + annotate("label", x = 62 + dx + 7.6, y = y + 7, label = "UV", family = F, fontface = "bold",
                       size = 3.6 * tag_s[i], fill = "#B79CFF", color = BG,
                       label.size = 0, label.padding = unit(0.15, "lines"))
  })
  p + scale_fill_identity() + coord_equal(xlim = c(0, 100), ylim = c(0, 125), expand = FALSE) + card()
}

# ---- animation 2: a filter sweeps the spectrum ----
g <- read_csv("out/post_spectra/gain.csv", show_col_types = FALSE) |> group_by(nm) |> summarise(gain = mean(gain))
rb <- read_csv("out/post_spectra/rainbow.csv", show_col_types = FALSE)
fine <- data.frame(nm = 420:700) |> mutate(gain = pmax(approx(g$nm, g$gain, nm)$y, 0)) |> left_join(rb, by = "nm")
fine$col[is.na(fine$col)] <- rb$col[rb$nm == 420]
fine$col <- sapply(fine$col, function(h) mix(BG, h, 0.88))
gap <- median(read_csv("out/band/scores.csv", show_col_types = FALSE)$gap_closed)
X <- function(nm) 8 + (nm - 420) / 280 * 84
Y <- function(v) 16 + v / 0.18 * 36
frame2 <- function(t) {
  sw <- 420 + 280 * (1 - (1 - seg(t, 0.5, 2.9))^1.6)          # filter position, nm
  shown <- fine |> filter(nm <= sw)
  n_a <- ease(seg(t, 3.2, 4.2))                                 # 55% counts up once the filter is placed
  peak_a <- if (t < 0.5) rep(0, 3) else ease((sw - c(420, 485, 542)) / 20)
  p <- ggplot() +
    annotate("text", x = 6, y = 116.5, label = "One extra color filter", hjust = 0, family = F,
             fontface = "bold", size = 9.2, color = INK, alpha = ease(seg(t, 0, 0.5))) +
    annotate("text", x = 6, y = 108.5, label = "closes half the UV gap.", hjust = 0, family = F,
             fontface = "bold", size = 9.2, color = "#7DB3FF", alpha = ease(seg(t, 0.4, 0.8))) +
    annotate("text", x = 6, y = 87, label = sprintf("%d%%", round(gap * 100 * n_a)), hjust = 0, family = F,
             fontface = "bold", size = 36, color = INK, alpha = ease(seg(t, 3.2, 3.35))) +
    annotate("text", x = 6, y = 73, hjust = 0, vjust = 1, family = F, size = 4.4, color = INK, lineheight = 1.15,
             alpha = ease(seg(t, 3.6, 4.0)),
             label = "of the gap in predicting UV between a\n(simulated) camera and a visible-light\nspectrometer, on flowers never trained on") +
    annotate("segment", x = X(420), xend = X(700), y = Y(0), yend = Y(0), color = "#3A3F47", linewidth = 0.5) +
    annotate("text", x = X(c(450, 500, 550, 600, 650, 700)), y = Y(0) - 3, label = c(450, 500, 550, 600, 650, "700 nm"),
             family = F, size = 3.3, color = MUTED, alpha = ease(seg(t, 0.2, 0.7))) +
    annotate("text", x = X(560), y = Y(0.09) + 2, hjust = 0, family = F, size = 3.4, color = MUTED, lineheight = 1.1,
             alpha = ease(seg(t, 0.3, 0.8)),
             label = "UV clues gained by a filter\nat each color (average of\n4 flower datasets, ~3,000 spectra)") +
    annotate("text", x = X(c(420, 500, 542)), y = Y(c(0.166, 0.135, 0.118)) + 3.2, hjust = c(0, 0, 0.5),
             label = c("violet edge", "blue", "green"), family = F, fontface = "bold", size = 4.1,
             color = c("#B79CFF", "#7DB3FF", "#7FD67F"), alpha = peak_a) +
    annotate("text", x = 6, y = 3.5, hjust = 0, vjust = 0, family = F, size = 2.85, color = "#7C828B", lineheight = 1.15,
             label = paste("Data: FReD, Ishii 2025, Dorin 2024, Shrestha 2022, Tunes 2021. Each dataset scored without",
                                       "training on it. Median of 4; range 46–71%. A second filter added little.", sep = "\n"))
  if (nrow(shown) > 1) p <- p +
    geom_rect(data = shown, aes(xmin = X(nm - 0.8), xmax = X(nm + 0.8), ymin = Y(0), ymax = Y(gain), fill = col)) +
    geom_line(data = shown, aes(X(nm), Y(gain)), color = INK, linewidth = 0.7)
  if (t >= 0.5 && t < 3.3) {                                   # the moving filter
    c0 <- fine$col[fine$nm == round(sw)]
    p <- p + annotate("rect", xmin = X(sw - 5), xmax = X(sw + 5), ymin = Y(0), ymax = Y(0.2) + 2,
                      fill = c0, alpha = 0.28 * (1 - seg(t, 2.9, 3.3))) +
      annotate("point", x = X(sw), y = Y(fine$gain[fine$nm == round(sw)]), color = INK, size = 2.6)
  }
  la <- ease(seg(t, 2.9, 3.3))
  p + annotate("segment", x = X(485), xend = X(485), y = Y(0) - 1.2, yend = Y(0.2) + 2, color = INK,
               linewidth = 0.4, linetype = "22", alpha = la) +
    annotate("text", x = X(485) + 1.2, y = Y(0.2) + 2.6, hjust = 0, label = "filter picked in 3 of 4 tests (480–490 nm)",
             family = F, size = 3.4, color = INK, alpha = la) +
    scale_fill_identity() + coord_equal(xlim = c(0, 100), ylim = c(0, 125), expand = FALSE) + card()
}

args <- commandArgs(TRUE)
which_a <- if (length(args)) args[1] else "both"
fr <- if (length(args) >= 3) as.integer(args[2]):as.integer(args[3]) else 0:(FPS * SEC - 1)
for (a in intersect(c("a1", "a2"), if (which_a == "both") c("a1", "a2") else which_a)) {
  dir.create(file.path("out/post_spectra/anim", a), showWarnings = FALSE)
  fun <- if (a == "a1") frame1 else frame2
  res <- parallel::mclapply(fr, function(i)
    save(fun(i / FPS), sprintf("out/post_spectra/anim/%s/frame_%04d.png", a, i)), mc.cores = 6)
  bad <- which(vapply(res, inherits, TRUE, "try-error"))
  if (length(bad)) stop(a, " frames failed: ", paste(fr[bad], collapse = " "), "\n", res[[bad[1]]])
}
