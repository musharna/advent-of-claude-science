# Per species: share of judged forms named right (balanced accuracy), image model vs colors alone (leaf greens and dark
# pixels removed), with chance (1/k).
# Input: species.csv. Output: fig_species.png (1080 x 1920).
# Usage, from fig/: Rscript fig_species.R <path to theme_lobelia.R>
source(commandArgs(TRUE)[1])
d <- read.csv("species.csv")
# registered genus abbreviations
GA <- c(Cattleya = "C.", Phalaenopsis = "Phal.", Paphiopedilum = "Paph.", Phragmipedium = "Phrag.", Laelia = "L.",
        Lycaste = "Lyc.", Encyclia = "E.", Epidendrum = "Epi.", Dendrobium = "Den.", Vanda = "V.", Masdevallia = "Masd.",
        Bifrenaria = "Bif.", Guarianthe = "Gur.", Rhynchostylis = "Rhy.", Stanhopea = "Stan.")
ab <- function(s) paste(GA[sub(" .*", "", s)], sub("^\\S+ ", "", s))
d$k <- lengths(strsplit(d$classes, "/"))
forms <- sub("suave", "suavis", gsub("/", ", ", gsub("/typical|typical/", "", d$classes)))
# plotmath label: species in italic, form names and plant count in roman
d$lab <- sprintf('italic("%s")~~"%s  (%d)"', ab(d$species), forms, d$plants)
d$panel <- factor(ifelse(d$round == 1, "Which named form? 9 species", "Named form or typical? 30 species"),
                  levels = c("Which named form? 9 species", "Named form or typical? 30 species"))
d <- d[order(d$clip - d$flower), ]
d$lab <- factor(d$lab, levels = d$lab)
long <- rbind(data.frame(lab = d$lab, panel = d$panel, v = d$clip, m = "image model"),
              data.frame(lab = d$lab, panel = d$panel, v = d$flower, m = "colors alone"))
long$m <- factor(long$m, levels = c("image model", "colors alone"))
g <- ggplot(d) +
  geom_point(aes(1 / k, lab, shape = "chance (1 / number of forms)"), color = lobelia_cols[["muted"]], size = 3.6) +
  geom_segment(aes(x = flower, xend = clip, y = lab, yend = lab), color = lobelia_cols[["muted"]], linewidth = 0.7) +
  geom_point(data = long, aes(v, lab, color = m), size = 3, alpha = 0.8) +
  ggforce::facet_col(vars(panel), scales = "free_y", space = "free", strip.position = "top") +
  scale_y_discrete(labels = function(x) parse(text = x)) +
  scale_shape_manual(values = c("chance (1 / number of forms)" = "|")) +
  scale_color_manual(values = c("image model" = lobelia_cols[["accent"]], "colors alone" = lobelia_cols[["warm"]])) +
  scale_x_continuous(limits = c(0.2, 1), breaks = seq(0.25, 1, 0.25), labels = c(".25", ".5", ".75", "1"),
                     expand = expansion(mult = c(0.01, 0.03))) +
  guides(color = guide_legend(order = 1, override.aes = list(alpha = 1)), shape = guide_legend(order = 2)) +
  labs(x = "Judged forms named right (balanced accuracy)", y = NULL,
       title = "Image model beat colors alone\nin 32 of 39 orchid species",
       subtitle = "By 10 points or more in 21. Trained on Flickr posts, scored\non AOS-judged plants (number of judged plants in parentheses)") +
  theme_lobelia(base_size = 14) +
  theme(axis.text.y = element_text(size = 12), panel.grid.major.y = element_blank(),
        strip.text = element_text(size = 14, face = "bold", hjust = 1, color = lobelia_cols[["ink"]]),
        strip.clip = "off",
        legend.location = "plot", panel.spacing.y = unit(16, "pt"),
        plot.title = element_text(face = "bold", size = 21), plot.subtitle = element_text(size = 14),
        plot.title.position = "plot", axis.title.x = element_text(hjust = 1, size = 13),
        legend.text = element_text(size = 13))
ggsave("fig_species.png", g, width = 1080 / 150, height = 1920 / 150, dpi = 150)
