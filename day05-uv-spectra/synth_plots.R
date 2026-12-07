# Draws synthetic reflectance plots in the supplement's style from data/synth_truth.csv.
# Output: out/spectra/synth/<id>.png (JPEG-compressed like the PDF images). Usage: Rscript synth_plots.R
t <- read.csv("data/synth_truth.csv")
cols <- c("#C51D2B", "#1608B6", "#255521", "#DAB544", "#853EB3", "#050505")
dir.create("out/spectra/synth", showWarnings = FALSE)
for (id in unique(t$synth)) {
  s <- t[t$synth == id, ]
  ks <- sort(unique(s$k))
  top <- max(s$refl + s$band) * 1.05
  f <- tempfile(fileext = ".jpg")
  jpeg(f, width = 728, height = 346, quality = 80, pointsize = 15)
  # the supplement's plot frame sits at x 41-706, y 41-294 px of 728 x 346
  par(plt = c(41 / 728, 706 / 728, 1 - 294 / 346, 1 - 41 / 346), mgp = c(1.6, 0.5, 0), tcl = -0.3)
  plot(NA, xlim = c(300, 700), ylim = c(0, top), xlab = "Wavelength (nm)", ylab = "Reflectance (%)",
       axes = FALSE)
  box(col = "gray40")
  axis(1)
  axis(2, las = 0)
  for (k in ks) {
    u <- s[s$k == k, ]
    polygon(c(u$nm, rev(u$nm)), c(pmax(u$refl - u$band, 0), rev(u$refl + u$band)),
            col = adjustcolor(cols[k + 1], 0.25), border = NA)
  }
  for (k in ks) {
    u <- s[s$k == k, ]
    lines(u$nm, u$refl, col = cols[k + 1], lwd = 1)
  }
  parts <- sapply(ks, function(k) gsub("([a-z])([A-Z])", "\\1 \\2", s$part[s$k == k][1]))
  legend("topleft", legend = parts, col = cols[ks + 1], pch = 16, bty = "n", cex = 0.9)
  dev.off()
  system(sprintf("convert %s out/spectra/synth/%s.png 2>/dev/null || cp %s out/spectra/synth/%s.jpg", f, id, f, id))
}
