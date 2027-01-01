# Round 2, per form name: share of judged photos named right by each species' own model and by one shared model
# trained only on the other species, and how many other species taught it that name. Inputs: round-2 preds_real.csv
# and manifest_r2.csv. Output: fig_shared.png (1080 x 1350), shared_by_name.csv.
# Usage, from fig/: Rscript fig_shared.R <theme_lobelia.R> <round2/results/preds_real.csv> <round2/data/manifest_r2.csv>
a <- commandArgs(TRUE)
source(a[1])
p <- read.csv(a[2])
p <- p[!is.na(p$loso) & p$loso != "", ]
m <- read.csv(a[3])
# a species trains a name when it has >= 30 photos from >= 8 photographers (score_r2.py)
k <- aggregate(owner ~ species + label, m, function(o) length(o) >= 30 && length(unique(o)) >= 8)
k <- k[k$owner, c("species", "label")]
# for each tested species, the other species that trained this name; the same for every species of a name here
others <- function(x) min(sapply(unique(x$species), function(sp) sum(k$label == x$recorded[1] & k$species != sp)))
d <- do.call(rbind, lapply(split(p, p$recorded), function(x) data.frame(
  name = x$recorded[1], n = nrow(x), taught = others(x),
  own = mean(x$clip == x$recorded), shared = mean(x$loso == x$recorded))))
d$lab <- sprintf("%s · taught by %d", d$name, d$taught)
d <- d[order(d$shared, d$taught), ]
d$lab <- factor(d$lab, levels = d$lab)
write.csv(d[, c("name", "n", "taught", "own", "shared")], "shared_by_name.csv", row.names = FALSE)
long <- rbind(data.frame(lab = d$lab, v = d$own, m = "its own species' model"),
              data.frame(lab = d$lab, v = d$shared, m = "a model trained on the other species"))
long$m <- factor(long$m, levels = unique(long$m))
g <- ggplot(d) +
  geom_segment(aes(x = shared, xend = own, y = lab, yend = lab), color = lobelia_cols[["muted"]], linewidth = 0.8) +
  geom_point(data = long, aes(v, lab, color = m), size = 4) +
  scale_color_manual(values = setNames(c(lobelia_cols[["accent"]], "#2e8b57"), levels(long$m))) +
  scale_x_continuous(limits = c(0, 1), breaks = seq(0, 1, 0.25), labels = c("0", ".25", ".5", ".75", "1"),
                     expand = expansion(mult = c(0.01, 0.03))) +
  coord_cartesian(clip = "off") +
  guides(color = guide_legend(nrow = 2)) +
  labs(x = "Judged photos named right", y = NULL,
       title = "Trained on other species, a shared\nmodel named alba, semialba and yellow",
       subtitle = "44 species, 30 tested, each left out of training in\nturn; \"taught by\" = how many others had the name") +
  theme_lobelia(base_size = 15) +
  theme(axis.text.y = element_text(size = 14), panel.grid.major.y = element_blank(),
        plot.title = element_text(face = "bold", size = 21), plot.subtitle = element_text(size = 15),
        plot.title.position = "plot", axis.title.x = element_text(hjust = 1, size = 14),
        legend.text = element_text(size = 14), legend.location = "plot")
ggsave("fig_shared.png", g, width = 1080 / 150, height = 1350 / 150, dpi = 150)
