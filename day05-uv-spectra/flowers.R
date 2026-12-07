# Flower glyphs by genus for the spectra cards: forms are stylized from each genus's floral
# morphology; colors come only from the measured petal spectrum (centers are darker shades of it).
# Use: source("flowers.R"); flower(x0, y0, size, col, id, genus) -> polygon data frame (x, y, fill, g).
suppressMessages(library(dplyr))
FORM <- c(Dentaria = "cross", Moricandia = "cross", Sinapis = "cross", Erysimum = "cross",
          Hypericum = "pinwheel", Melampyrum = "lipped", Urospermum = "ligulate", Arctotis = "daisy")
shade <- function(h, k) {  # k < 0 darker, k > 0 lighter
  m <- col2rgb(h)[, 1]; m <- if (k < 0) m * (1 + k) else m + (255 - m) * k
  rgb(m[1], m[2], m[3], maxColorValue = 255)
}
rot <- function(x, y, a) cbind(x * cos(a) - y * sin(a), x * sin(a) + y * cos(a))
chaikin <- function(p, n = 3) {
  for (k in seq_len(n)) {
    q <- p[c(2:nrow(p), 1), ]
    a <- 0.75 * p + 0.25 * q; b <- 0.25 * p + 0.75 * q
    p <- matrix(t(cbind(a, b)), ncol = 2, byrow = TRUE)
  }
  p
}
# petal outlines, base at (0, 0), pointing up, length 1
petal_obovate <- function(w = 0.42, skew = 0) {
  t <- seq(0, 1, length.out = 40); hw <- w * t^0.55 * sqrt(pmax(1 - t^6, 0))
  x <- c(-hw, rev(hw)) + skew * c(t, rev(t))^2; y <- c(t, rev(t)); cbind(x, y)
}
petal_ray <- function(w = 0.16) {
  t <- seq(0, 1, length.out = 30); hw <- w * sin(pi * t)^0.7 + 0.02
  hw[length(hw)] <- 0.02; cbind(c(-hw, rev(hw)), c(t, rev(t)))
}
petal_ligule <- function(w = 0.12) {
  t <- seq(0, 0.93, length.out = 20); hw <- w * pmin(1, t / 0.12)^0.6
  xt <- seq(-w, w, length.out = 41); yt <- 0.96 + 0.03 * abs(sin(5 * pi * (xt + w) / (2 * w)))
  cbind(c(-hw, xt, rev(hw)), c(t, yt, rev(t)))
}
# petal patch: flat measured color with a thin darker rim (no gradient, which would read as a UV pattern)
patch <- function(p, x0, y0, s, a, col, id, ...) {
  m <- colMeans(p)
  bind_rows(lapply(1:2, function(i) {
    f <- c(1, 0.9)[i]; q <- cbind(m[1] + (p[, 1] - m[1]) * f, m[2] + (p[, 2] - m[2]) * f)
    r <- rot(q[, 1] * s, q[, 2] * s, a)
    data.frame(x = x0 + r[, 1], y = y0 + r[, 2], fill = c(shade(col, -0.3), col)[i], g = paste(id, i))
  }))
}
NEUTRAL <- "#55524C"; NEUTRAL_LT <- "#CFC9BC"  # centers and stamens: not measured, same in every view
disc <- function(x0, y0, r, col, id, n = 40) {
  t <- seq(0, 2 * pi, length.out = n); data.frame(x = x0 + r * cos(t), y = y0 + r * sin(t), fill = col, g = id)
}
flower <- function(x0, y0, size, col, id, genus) {
  if (size <= 0.05) return(NULL)
  d <- flower_parts(x0, y0, size, col, id, genus)
  d$g <- sprintf("%s %04d", id, match(d$g, unique(d$g)))  # ggplot draws groups in sorted order
  d
}
flower_parts <- function(x0, y0, size, col, id, genus) {
  form <- FORM[[genus]]; s <- size
  ring <- function(p, cnt, len, a0 = 0, pre = "p", ...) bind_rows(lapply(seq_len(cnt), function(i)
    patch(p, x0, y0, len, a0 + 2 * pi * (i - 1) / cnt, col, paste(id, pre, i), ...)))
  if (form == "cross") return(bind_rows(
    ring(petal_obovate(0.5), 4, s, pi / 4),
    disc(x0, y0, 0.14 * s, NEUTRAL, paste(id, "c")),
    bind_rows(lapply(1:6, function(i) disc(x0 + 0.09 * s * cos(i * pi / 3), y0 + 0.09 * s * sin(i * pi / 3),
                                           0.03 * s, NEUTRAL_LT, paste(id, "st", i), 12)))))
  if (form == "pinwheel") {
    st <- bind_rows(lapply(1:40, function(i) {  # stamen filaments with anthers
      a <- i * 2 * pi / 40 + 0.25 * sin(i * 2.3); r <- s * (0.36 + 0.16 * ((i * 7) %% 5) / 4)
      w <- 0.012 * s; ca <- cos(a); sa <- sin(a)
      rbind(data.frame(x = x0 + c(-w * sa, w * sa, r * ca + w * sa, r * ca - w * sa),
                       y = y0 + c(w * ca, -w * ca, r * sa - w * ca, r * sa + w * ca),
                       fill = NEUTRAL, g = paste(id, "sf", i)),
            disc(x0 + r * ca, y0 + r * sa, 0.032 * s, NEUTRAL_LT, paste(id, "sa", i), 10))
    }))
    return(bind_rows(ring(petal_obovate(0.46, skew = 0.18), 5, s, 0.2),
                     disc(x0, y0, 0.16 * s, NEUTRAL, paste(id, "c")), st))
  }
  if (form == "daisy") return(bind_rows(
    ring(petal_ray(0.17), 14, s, 0, cy = 0.6),
    disc(x0, y0, 0.3 * s, NEUTRAL, paste(id, "d"))))
  if (form == "ligulate") return(bind_rows(
    ring(petal_ligule(0.1), 20, s, 0, "a"),
    ring(petal_ligule(0.1), 20, 0.7 * s, pi / 20, "b"),
    disc(x0, y0, 0.08 * s, NEUTRAL, paste(id, "c"))))
  if (form == "lipped") {  # side view: tube, hooded upper lip, 3-lobed lower lip; flowers in pairs
    o <- rbind(c(-1, 0.09), c(-0.5, 0.1), c(0, 0.15), c(0.3, 0.24), c(0.5, 0.36), c(0.68, 0.41),
               c(0.83, 0.34), c(0.88, 0.2), c(0.8, 0.08), c(0.93, 0.03), c(1, -0.06), c(0.88, -0.11),
               c(0.92, -0.18), c(0.76, -0.19), c(0.58, -0.16), c(0.3, -0.11), c(0, -0.07), c(-0.5, -0.07),
               c(-1, -0.07), c(-1.04, 0.01))
    o <- chaikin(o, 3); o[, 2] <- o[, 2] * 1.45
    one <- function(dy, a, j) patch(o, x0 - 0.05 * s, y0 + dy * s, 1.0 * s, a, col, paste(id, "l", j),
                                    cx = 0.55, cy = 0.1, k0 = -0.25, k1 = 0.15)
    return(bind_rows(one(-0.42, 0.1, 1), one(0.32, 0.2, 2)))
  }
  stop("no form for ", genus)
}
