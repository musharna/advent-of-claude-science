# Changes to PREREG.md (2026-12-30)

Before any pair's colors were compared:

1. 23 of the 304 "sheet" pictures turned out to be field photos of living plants filed under a specimen record. They
   were dropped. Two separate passes listed the same 23.
2. Outlining stopped at about 400 sheets, shared collector names first, because 304 already had petals in both pictures.

After the main test (158 pairs, passed):

3. A separate reader looked at all 158 pairs. 16 measured the wrong part, an overexposed photo or a second species
   (`kept` = 0 in `pairs.csv`). The video uses the other 142. Both results are in `result.txt`.
4. The groups "tan or pale yellow" (hue 60 to 115, chroma 10 to 40) and "bright yellow" (chroma 40 or more) were
   chosen after seeing the data.
5. The living colors of those two groups are counted by name. The names come from an AI reader that saw the living
   photos without labels, since the color limits in PREREG.md call some pale pink and lilac flowers white.
