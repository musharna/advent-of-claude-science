# Verified data for the round-2 pipeline variants (ring, zoom, portrait sort). y measured from the top.
source("post_kit/scripts/mock2d_common.R")
pj <- fromJSON("post_kit/pipeline_data/pipeline.json", simplifyVector = TRUE)
V <- pj$SRR24677793; Cn <- pj$SRR40065722; cv <- V$summary$CymMV; cc <- Cn$summary$CalMMV
stopifnot(V$total == 2e6, cv$call, !cc$call, round(cv$rpm) == 697722, round(cc$rpm) == 12115, round(100 * V$share, 1) == 69.8,
          min(V$depth) >= 1, length(V$depth) == 6216, max(V$depth) == 37054, length(Cn$depth) == 9237,
          all(which(Cn$depth > 0) == 1:80), cv$reads == 1395445)
ex <- V$examples[10, ]; rd <- strsplit(ex$seq, "")[[1]]; rf <- strsplit(ex$refseq, "")[[1]]
mm <- which(rd != rf); stopifnot(ex$pos == 2508, length(mm) == 2, length(rd) == 150, !any(rd == "N"))
stopifnot(V$summary$CalMMV$reads == 326, round(V$summary$CalMMV$breadth, 5) == 0.00804, !V$summary$CalMMV$call)
stopifnot(!any(sapply(Cn$summary, `[[`, "call")), Cn$summary$CalMMV$reads == 24230)
me <- van[van$run == "SRR24677793", ]; stopifnot(me$line == "AC85", me$tissue == "skin", me$month == 8)
u <- read.delim("post_kit/pipeline_data/units_2000.tsv", na.strings = character(0))
stopifnot(nrow(u) == 2000, sum(u$virus == "CymMV") == 1411, sum(u$virus == "") == 588, sum(u$virus == "CalMMV") == 1)
pile <- read.delim("post_kit/pipeline_data/pile_window.tsv"); stopifnot(nrow(pile) == 2000, all(pile$pos < 2883), all(pile$pos + pile$alen > 2283))
st <- aggregate(virus_share ~ bioproject, d, max); st <- st[order(-st$virus_share), ]
stopifnot(nrow(st) == 118, which(st$bioproject == "PRJNA974693") == 2, sum(st$virus_share > .5) == 5)
cvs <- function(w, h, bg) ggplot() + coord_fixed(xlim = c(0, w), ylim = c(0, h), expand = FALSE) + theme_void() +
  theme(plot.background = element_rect(fill = bg, color = NA), plot.margin = margin(0, 0, 0, 0))
save_wh <- function(p, f, w, h) { ragg::agg_png(f, width = w, height = h, res = 100); print(p); invisible(dev.off()); cat("wrote", f, "\n") }
# greedy row packing of reads (sorted by start) so overlapping reads stack
pack <- function(pos, len, gap = 3) { o <- order(pos); ends <- numeric(0); row <- integer(length(pos))
  for (i in o) { r <- which(ends < pos[i] - gap)[1]; if (is.na(r)) { ends <- c(ends, 0); r <- length(ends) }; ends[r] <- pos[i] + len[i]; row[i] <- r }; row }
bez <- function(p0, p1, p2, p3, n = 80) { t <- seq(0, 1, length.out = n); m <- outer((1 - t)^3, p0) + outer(3 * (1 - t)^2 * t, p1) + outer(3 * (1 - t) * t^2, p2) + outer(t^3, p3); list(x = m[, 1], y = m[, 2]) }
