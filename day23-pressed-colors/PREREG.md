# Living and pressed pairs: frozen before any pair's colors were compared (2026-12-30)

**Question.** Does a pressed flower's color tell what color it was alive, better than guessing?

**Seen beforehand.** About 18 pairs by eye (`probe-2026-12-29/pairs`), and the flower outlines of 14 of them. No colors measured.

**Data.** GBIF sheets from 2012 to 2025 in 20 plant families that link to a photo of the living plant: same species, same day, within 200 m. At most 3 pairs per species.

**Petals.** SAM 3, prompt "flower", on the living photos (up to 3) and on tiles of the sheet. Checkers who see one picture at a time, and never the pair, keep a picture only if the outline is mostly on open petals. A pair needs one kept living photo and a kept sheet.

**Color.** Inside the outline: shrink the edge, drop green pixels, split into 3 color groups, take the largest group. Living color = median over the kept living photos. No chart correction for either picture.

**Filter.** Kernel regression from pressed Lab to living Lab, settings chosen inside the training part. Every genus is predicted by a filter that never saw that genus.

**Main test.** Error = CIEDE2000 between predicted and real living color. Two guesses to beat: (A) the average living color of the training pairs, (B) the pressed color itself. PASS needs the filter's mean error to be lower than both (sign-flip test by genus, 10,000 flips, p < 0.05 for each) and at least 15% lower than the better of the two.

**Second test.** Color family (white, yellow, orange-red, pink, purple-blue) of the living flower, predicted from the pressed color on unseen genera, against always naming the most common family.

**Controls.** (1) Shuffled pairs: the same filter must do no better than guess A. (2) Two living photos of the same plant give the noise floor.

**Needs at least 80 usable pairs.** With fewer, the result is called unclear.
