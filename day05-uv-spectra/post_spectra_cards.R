# Social cards for the spectra post, in the series' dark card style (Lato on #101215).
# Inputs: out/post_spectra/{mosaic,gain,rainbow}.csv, out/band/scores.csv.
# Outputs: out/post_spectra/card1_pairs.png, card2_filter.png (1080 x 1350). Run: Rscript post_spectra_cards.R
suppressMessages({library(ggplot2); library(dplyr); library(readr)})
BG <- "#101215"; INK <- "#F2EFE9"; MUTED <- "#9AA0A8"; F <- "Lato"
card <- function() theme_void(base_family = F) +
  theme(plot.background = element_rect(fill = BG, color = NA), plot.margin = margin(0, 0, 0, 0))
save <- function(p, f) ggsave(f, p, width = 5.4, height = 6.75, dpi = 200, device = ragg::agg_png, bg = BG)
source("flowers.R")  # shade(), flower() by genus

# ---- card 1: pairs ----
m <- read_csv("out/post_spectra/hexagon.csv", show_col_types = FALSE) |> mutate(bee = bee_model)
bd <- m |> distinct(pair, hex_dist) |> arrange(-hex_dist)
pick <- head(bd$pair, 4)
rows <- m |> filter(pair %in% pick) |> mutate(r = match(pair, pick), y = 85 - (r - 1) * 19.8,
                                              dx = ifelse(side == "left", 0, 16))
fl <- bind_rows(lapply(seq_len(nrow(rows)), function(i) with(rows[i, ], bind_rows(
  flower(14 + dx, y, 6.6, human, paste(pair, side, "h"), sub(" .*", "", name)),
  flower(62 + dx, y, 6.6, bee, paste(pair, side, "b"), sub(" .*", "", name))))))
lab <- rows |> mutate(g = sub(" .*", "", name))
uvtag <- rows |> group_by(pair) |> slice_max(uv, n = 1) |> ungroup()
p1 <- ggplot() +
  annotate("text", x = 6, y = 116.5, label = "These flowers match, to us.", hjust = 0, family = F,
           fontface = "bold", size = 9.2, color = INK) +
  annotate("text", x = 6, y = 108.5, label = "A bee sees two colors.", hjust = 0, family = F,
           fontface = "bold", size = 9.2, color = "#B79CFF") +
  annotate("text", x = c(22, 70), y = 100, label = c("you see", "a bee sees"), family = F, size = 5.6,
           color = INK) +
  annotate("text", x = 70, y = 95.6, label = "more UV looks bluer", family = F, size = 3.6, color = "#B79CFF") +
  geom_polygon(data = fl, aes(x, y, group = g, fill = fill), color = NA) +
  scale_fill_identity() +
  geom_text(data = lab, aes(ifelse(side == "left", 14, 30), y - 8.6, label = g), family = F,
            fontface = "italic", size = 3.3, color = MUTED) +
  annotate("text", x = 46, y = 85 - (0:3) * 19.8, label = "→", size = 9, color = "#5A606A", family = F) +
  geom_label(data = uvtag, aes(62 + dx + 7.6, y + 7, label = "UV"), family = F, fontface = "bold",
             size = 3.6, fill = "#B79CFF", color = BG, label.size = 0, label.padding = unit(0.15, "lines")) +
  annotate("text", x = 6, y = 3.5, hjust = 0, vjust = 0, family = F, size = 2.85, color = "#7C828B",
           lineheight = 1.15, label = paste(
             "Colors from one measured petal area per flower (FReD). Bee view: honeybee color-vision model,",
             "UV/blue/green receptors shown as blue/green/red. Pairs: the 4 the bee model separates most, of 12",
             "near-identical human color matches whose UV differs by 15+ points. UV tag: more UV reflected.", sep = "\n")) +
  coord_equal(xlim = c(0, 100), ylim = c(0, 125), expand = FALSE) + card()
save(p1, "out/post_spectra/card1_pairs.png")

# ---- card 2: the filter ----
g <- read_csv("out/post_spectra/gain.csv", show_col_types = FALSE) |> group_by(nm) |> summarise(gain = mean(gain))
fine <- data.frame(nm = 420:700) |> mutate(gain = approx(g$nm, g$gain, nm)$y)
rb <- read_csv("out/post_spectra/rainbow.csv", show_col_types = FALSE)
fine <- fine |> left_join(rb, by = "nm")
fine$col[is.na(fine$col)] <- rb$col[rb$nm == 420]
fine$col <- sapply(fine$col, function(h) { m <- 0.88 * col2rgb(h)[, 1] + 0.12 * col2rgb(BG)[, 1]; rgb(m[1], m[2], m[3], maxColorValue = 255) })
gap <- median(read_csv("out/band/scores.csv", show_col_types = FALSE)$gap_closed)
X <- function(nm) 8 + (nm - 420) / 280 * 84     # map nm to card x
Y <- function(v) 16 + v / 0.18 * 36              # map gain to card y
p2 <- ggplot() +
  annotate("text", x = 6, y = 116.5, label = "One extra color filter", hjust = 0, family = F,
           fontface = "bold", size = 9.2, color = INK) +
  annotate("text", x = 6, y = 108.5, label = "closes half the UV gap.", hjust = 0, family = F,
           fontface = "bold", size = 9.2, color = "#7DB3FF") +
  annotate("text", x = 6, y = 87, label = sprintf("%d%%", round(gap * 100)), hjust = 0, family = F,
           fontface = "bold", size = 36, color = INK) +
  annotate("text", x = 6, y = 73, hjust = 0, vjust = 1, family = F, size = 4.4, color = INK, lineheight = 1.15,
           label = "of the gap in predicting UV between a\n(simulated) camera and a visible-light\nspectrometer, on flowers never trained on") +
  geom_rect(data = fine, aes(xmin = X(nm - 0.8), xmax = X(nm + 0.8), ymin = Y(0), ymax = Y(pmax(gain, 0)), fill = col)) +
  scale_fill_identity() +
  geom_line(data = fine, aes(X(nm), Y(pmax(gain, 0))), color = INK, linewidth = 0.7) +
  annotate("segment", x = X(420), xend = X(700), y = Y(0), yend = Y(0), color = "#3A3F47", linewidth = 0.5) +
  annotate("segment", x = X(485), xend = X(485), y = Y(0) - 1.2, yend = Y(0.2) + 2, color = INK, linewidth = 0.4, linetype = "22") +
  annotate("text", x = X(485) + 1.2, y = Y(0.2) + 2.6, hjust = 0, label = "filter picked in 3 of 4 tests (480\u2013490 nm)", family = F, size = 3.4, color = INK) +
  annotate("text", x = X(c(420, 500, 542)), y = Y(c(0.166, 0.135, 0.118)) + 3.2, hjust = c(0, 0, 0.5),
           label = c("violet edge", "blue", "green"), family = F, fontface = "bold", size = 4.1,
           color = c("#B79CFF", "#7DB3FF", "#7FD67F")) +
  annotate("text", x = X(c(450, 500, 550, 600, 650, 700)), y = Y(0) - 3, label = c(450, 500, 550, 600, 650, "700 nm"),
           family = F, size = 3.3, color = MUTED) +
  annotate("text", x = X(560), y = Y(0.09) + 2, hjust = 0, family = F, size = 3.4, color = MUTED, lineheight = 1.1,
           label = "UV clues gained by a filter\nat each color (average of\n4 flower datasets, ~3,000 spectra)") +
  annotate("text", x = 6, y = 3.5, hjust = 0, vjust = 0, family = F, size = 2.85, color = "#7C828B", lineheight = 1.15,
           label = paste("Data: FReD, Ishii 2025, Dorin 2024, Shrestha 2022, Tunes 2021. Each dataset scored without",
                         "training on it. Median of 4; range 46–71%. A second filter added little.", sep = "\n")) +
  coord_equal(xlim = c(0, 100), ylim = c(0, 125), expand = FALSE) + card()
save(p2, "out/post_spectra/card2_filter.png")
