# Day-12 video: the pod's first 2,000 reads travel grid -> sorter -> piles, then the coverage check and the share. Phone-sized text.
# Usage: Rscript mock2d_v2_sort_anim.R <outdir> [pilot|last]   (frames as PNG; assemble with ffmpeg; "last" writes only the final frame)
source("post_kit/scripts/mock2d_v2_data.R")
suppressPackageStartupMessages(library(parallel))
args <- commandArgs(TRUE); outdir <- args[1]; mode <- if (length(args) > 1) args[2] else "full"; dir.create(outdir, FALSE, TRUE)
W <- 1080; H <- 1350; bg <- "#1d3a2a"; fg <- "#f3ecd9"; dim <- "#b5c3b2"; pink <- "#ff7ab8"; nom <- "#57755f"; oth <- "#ffd27a"; red <- "#ff8a6a"
cream <- "#c9c2ae"; boxf <- "#2b4a37"; disp <- "URW Gothic"; mono <- "Ubuntu Mono"; body <- "Lato"; FPS <- 30; DUR <- 30; INTRO <- 4.2
T <- function(x, y, l, size = 6, col = fg, fam = body, face = "plain", hj = 0, vj = 0.5, lh = 1.1, a = 1)
  if (a <= 0) NULL else annotate("text", x = x, y = H - y, label = l, family = fam, fontface = face, size = size, color = col, hjust = hj, vjust = vj, lineheight = lh, alpha = min(a, 1))
cl <- function(x) pmin(pmax(x, 0), 1); ease <- function(x) { x <- cl(x); x * x * (3 - 2 * x) }
ramp <- function(t, t0, d = 0.4) cl((t - t0) / d)
# geometry
s <- 9.6; x0 <- 60; ts <- s - 1.6; gtop <- 185
u$cls <- ifelse(u$virus == "CymMV", "v", ifelse(u$virus == "", "n", "o")); n <- nrow(u)
u$fin <- c(v = pink, n = nom, o = oth)[u$cls]
u$gx <- x0 + ((seq_len(n) - 1) %% 100) * s + s / 2; u$gy <- gtop + ((seq_len(n) - 1) %/% 100) * s + s / 2
b0 <- 415; b1 <- 481; bxl <- 150; bxr <- 930
pb <- 727; vx <- 60; vc <- 70; nx <- 760; nc <- 28
# schedule: grid appears row by row; 8 reads leave slowly (highlighted), then the rest leave in random order, accelerating
slow <- 8; u$appear <- 0.3 + ((seq_len(n) - 1) %/% 100) / 20 * 0.9
set.seed(11); u$dep <- NA; u$dep[1:slow] <- 1.9 + (0:(slow - 1)) * 0.4
u$dep[sample((slow + 1):n)] <- 5.3 + 4.4 * ((1:(n - slow)) / (n - slow))^0.55
# each read gets a random slot in its pile, so landings scatter instead of streaming
iv <- which(u$cls != "n"); inn <- which(u$cls == "n"); iv <- iv[sample(length(iv))]; inn <- inn[sample(length(inn))]
u$px <- NA; u$py <- NA
u$px[iv] <- vx + ((seq_along(iv) - 1) %% vc) * s + s / 2; u$py[iv] <- pb - s - ((seq_along(iv) - 1) %/% vc) * s + s / 2
u$px[inn] <- nx + ((seq_along(inn) - 1) %% nc) * s + s / 2; u$py[inn] <- pb - s - ((seq_along(inn) - 1) %/% nc) * s + s / 2
ptop <- pb - s * max(ceiling(length(iv) / vc), ceiling(length(inn) / nc))
u$xin <- pmin(pmax(u$gx, bxl + 15), bxr - 15)  # drop almost straight down into the sorter
u$xout <- ifelse(u$cls != "n", bxl + 20 + (u$px - vx) / (vc * s) * (640 - bxl - 20), 680 + (u$px - nx) / (nc * s) * (bxr - 20 - 680))
TA <- 0.55; TI <- 0.2; TB <- 0.65; u$land <- u$dep + TA + TI + TB
bz <- function(p, x0, y0, x1, y1, x2, y2, x3, y3) { q <- 1 - p; list(x = q^3 * x0 + 3 * q^2 * p * x1 + 3 * q * p^2 * x2 + p^3 * x3, y = q^3 * y0 + 3 * q^2 * p * y1 + 3 * q * p^2 * y2 + p^3 * y3) }
pos <- function(t) {
  x <- u$gx; y <- u$gy; f <- rep(cream, n); a <- cl((t - u$appear) / 0.3); z <- rep(1, n)
  A <- t >= u$dep & t < u$dep + TA; p <- ease((t - u$dep[A]) / TA)
  q <- bz(p, u$gx[A], u$gy[A], u$gx[A], u$gy[A] + 0.7 * (b0 - u$gy[A]), u$xin[A], b0 - 20, u$xin[A], b0 + 8); x[A] <- q$x; y[A] <- q$y
  I <- t >= u$dep + TA & t < u$dep + TA + TI; p <- (t - u$dep[I] - TA) / TI
  x[I] <- u$xin[I] + p * (u$xout[I] - u$xin[I]); y[I] <- b0 + 8 + p * (b1 - b0 - 16)
  B <- t >= u$dep + TA + TI & t < u$land; p <- ease((t - u$dep[B] - TA - TI) / TB)
  q <- bz(p, u$xout[B], b1 - 8, u$xout[B], b1 + 30, u$px[B], u$py[B] - 50, u$px[B], u$py[B]); x[B] <- q$x; y[B] <- q$y; f[B] <- u$fin[B]
  L <- t >= u$land; x[L] <- u$px[L]; y[L] <- u$py[L]; f[L] <- u$fin[L]
  # the first reads are highlighted: white and 2.4x while leaving the grid, colored and 2.4x as they land
  k <- seq_len(n) <= slow; fa <- k & A; fb <- k & B
  z[fa] <- 1 + 1.4 * ease((t - u$dep[fa]) / 0.2); f[fa] <- "#ffffff"
  z[fb] <- 2.4 - 1.4 * ease((t - u$dep[fb] - TA - TI - 0.35) / 0.3)
  o <- order(k)  # draw highlighted reads last
  data.frame(x, y, f, a, h = ts * z / 2)[o, ][a[o] > 0, ]
}
gy <- 817; gx <- 350; gw <- 670
rows <- list(list("Cymbidium mosaic virus", "697,722 per million · enough", 1, pink, "100% · counted", 890),
             list("Calanthe mild mosaic virus", "163 per million · enough", 0.00804, oth, "0.8% · not counted", 952),
             list("Calanthe mild mosaic virus", "12,115 per million · enough", 80 / 9237, red, "0.9% · not counted", 1048))
Tc <- 12.4; tr <- c(Tc + 1.6, Tc + 3.0, Tc + 4.9); t5 <- Tc + 6.6
yt <- u[u$cls == "o", ]
frame_main <- function(t) {
  d <- pos(t); ah0 <- ramp(t, 0, 0.4)
  p <- cvs(W, H, bg) +
    T(60, 46, "VANILLA POD SKIN · LINE AC85 · MONTH 8 · SRR24677793", 4.8, dim, mono, a = ah0) +
    T(60, 104, "Sorting 2,000 reads from a vanilla pod", 10.8, fg, disp, "bold", a = ah0) +
    annotate("rect", xmin = 744, xmax = 744 + 2 * s, ymin = H - 163 - s, ymax = H - 163 + s, fill = alpha(cream, ah0)) +
    T(744 + 2 * s + 10, 163, "= one read, 150 letters", 5.4, dim, a = ah0) +
    T(60, 163, "The pod's first 2,000 reads, as sequenced", 5.6, dim, a = ah0) +
    geom_rect(data = u, aes(xmin = gx - ts / 2, xmax = gx + ts / 2, ymin = H - gy - ts / 2, ymax = H - gy + ts / 2), fill = cream, alpha = 0.16 * ramp(t, 2, 1)) +
    geom_rect(data = d, aes(xmin = x - h, xmax = x + h, ymin = H - y - h, ymax = H - y + h, fill = f, alpha = a), color = NA) +
    scale_fill_identity() + scale_alpha_identity() +
    annotate("rect", xmin = c(vx, nx) - 5, xmax = c(vx + vc * s, nx + nc * s) + 3, ymin = H - pb - 3, ymax = H - ptop + 5, fill = NA, color = alpha(dim, 0.45 * ramp(t, 1.5, 0.6)), linewidth = 0.5, linetype = "32")
  ab <- ramp(t, 1.0, 0.5)
  if (ab > 0) p <- p + annotate("rect", xmin = bxl, xmax = bxr, ymin = H - b1, ymax = H - b0, fill = alpha(boxf, ab), color = alpha(dim, ab), linewidth = 0.6) +
    T(W / 2 - 15, 448, "Compare each read with 1,055 sequences\nof 167 orchid viruses. Match: left. No match: right.", 6.4, fg, hj = 0.5, a = ab)
  nv <- sum(u$land <= t & u$cls != "n"); nn <- sum(u$land <= t & u$cls == "n")
  if (nv > 0) p <- p + T(60, pb + 26, sprintf("%s matched a virus", fmt(nv)), 7, pink, disp, "bold")
  if (nn > 0) p <- p + T(nx, pb + 26, sprintf("%s: no match", fmt(nn)), 7, dim, disp, "bold")
  ah <- ramp(t, Tc)
  if (ah > 0) p <- p + T(60, gy, "To count, a virus needs 100+ reads per million\nand reads covering 20% of its genome:", 6.2, fg, face = "bold", a = ah) +
    annotate("segment", x = gx + 0.2 * gw, xend = gx + 0.2 * gw, y = H - 870, yend = H - 974, color = fg, linewidth = 0.5, linetype = "22", alpha = ah) +
    T(gx + 0.2 * gw + 6, 864, "20%", 5, fg, mono, a = ah)
  for (i in seq_along(rows)) { r <- rows[[i]]; t0 <- tr[i]; y <- r[[6]]
    if (i == 3 && t >= t0 - 0.6) { a3 <- ramp(t, t0 - 0.6)
      p <- p + T(60, 1006, "Same check on a control plant (Arabidopsis), its top hit:", 5.6, dim, face = "bold", a = a3) +
        annotate("segment", x = gx + 0.2 * gw, xend = gx + 0.2 * gw, y = H - 1028, yend = H - 1068, color = fg, linewidth = 0.5, linetype = "22", alpha = a3) }
    if (t < t0) next
    al <- ramp(t, t0, 0.3); g <- ease((t - t0 - 0.25) / 0.8)
    p <- p + T(60, y - 10, r[[1]], 5.6, r[[4]], face = "bold", a = al) + T(60, y + 15, r[[2]], 5.4, dim, a = al) +
      annotate("rect", xmin = gx, xmax = gx + gw, ymin = H - y - 12, ymax = H - y + 12, fill = boxf, alpha = al)
    if (g > 0) p <- p + annotate("rect", xmin = gx, xmax = gx + max(r[[3]] * gw * g, 3), ymin = H - y - 12, ymax = H - y + 12, fill = r[[4]])
    p <- p + T(gx + gw - 10, y, r[[5]], 5.6, if (i == 1) bg else fg, mono, "bold", hj = 1, a = ramp(t, t0 + 1.05, 0.25))
    if (i == 2) { ar <- ramp(t, t0, 0.3) * (1 - ramp(t, t0 + 1.9, 0.5))  # ring the yellow tile while its row is new
      if (ar > 0) p <- p + annotate("point", x = yt$px, y = H - yt$py, shape = 21, size = 9, stroke = 1.6, color = alpha(oth, ar), fill = NA) } }
  if (t > t5 + 0.05) { k <- ease((t - t5) / 1.3)
    p <- p + T(60, 1162, sprintf("%.1f%%", 69.8 * k), 28, pink, disp, "bold", vj = 0.5) +
      T(480, 1162, "of the first 2 million reads\n(of 46 million) came from\nthat one virus.\nAll 36 pod samples: 43–83%.", 6, fg, lh = 1.12, a = ramp(t, t5 + 1.0, 0.5)) }
  p + T(60, 1284, "The paper: “The unmapped reads were identified as viral RNA\ncontamination … and subsequently removed.”", 5.8, fg, face = "italic", a = ramp(t, t5 + 2.4, 0.6))
}
# opening card, then the main sequence
intro <- function(t) { out <- 1 - ramp(t, INTRO - 0.6, 0.5)
  cvs(W, H, bg) +
    T(60, 540, "A 2025 study sequenced\nvanilla pods to find the\ngenes behind vanillin.", 14, fg, disp, "bold", lh = 1.05, a = out) +
    T(60, 820, "What else was in there?", 14, pink, disp, "bold", a = ramp(t, 1.7, 0.5) * out) }
frame <- function(t) if (t < INTRO) intro(t) else frame_main(t - INTRO)
hd <- sub("^>", "", grep("^>", readLines("refs/panel/panel.fa"), value = TRUE)); stopifnot(length(hd) == 1055, length(unique(sub("\\|.*", "", hd))) == 167)
stopifnot(max(u$land) < Tc - 0.8, sum(u$cls != "n") == 1412, nrow(yt) == 1, ptop > b1 + 30)
ts_all <- switch(mode, pilot = c(2.8, 4.4), last = DUR - 1 / FPS, (seq_len(FPS * DUR) - 1) / FPS)
t0 <- Sys.time()
invisible(mclapply(seq_along(ts_all), function(k) {
  f <- file.path(outdir, switch(mode, pilot = sprintf("pilot_%05.1f.png", ts_all[k]), last = "last.png", sprintf("f%04d.png", k)))
  ragg::agg_png(f, width = W, height = H, res = 100); print(frame(ts_all[k])); invisible(dev.off()) }, mc.cores = 6))
cat(length(ts_all), "frames in", round(as.numeric(Sys.time() - t0, units = "secs")), "s ->", outdir, "\n")
