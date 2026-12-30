# Deviations from PREREG.md
1. 2026-12-22, before any scoring: Aquilegia coerulea turned out to have 40-nt reads (200 to 800 hits per million reads), the reason Parrya was
   left out. It is reported as "cannot tell" and not recounted at 4M reads. The label check did not look at read length.
2. 2026-12-22, before any count was looked at: the Nicotiana alata colored group is now red, not purple. The study's paper (10.3390/genes12121976,
   found by the photo search) shows "purple" is a pale pink in its Figure 1, and the rule takes the strongest anthocyanin color. No pigment was
   measured. The audit had pooled both colors and found DFR lower in white. New hashes in FREEZE2.sha256.
3. 2026-12-22, at scoring: the poinsettia control could not be read at the locked stage (S2 bracts, 2 DFR reads), so it neither passed nor failed there.
   At the later stage used in the pilot (S3) it gave the known answer, "neither". Glossodia (DFR) and potato (ANS) passed.
4. Three samples (SRR13065861, SRR13966061, SRR21886115) were downloaded in resumed pieces because the archive kept cutting them off; the first
   1,000,000 reads were confirmed complete and in order.
5. 2026-12-23, after the result and its audit: for the post, the 10 "neither" species are described by size. In 7 both genes are under 2x lower
   in white; 3 are called unclear because one gene is 2x to 5x lower but misses the rule: lotus (ANS 3.95x), dogwood (ANS 4.3x, one red sample
   overlaps), skullcap (DFR 3.2x). No species was moved between "lower" and "neither". Known doubts: with a stricter identity floor (75% or more)
   lotus ANS passes the rule; Platycodon's ANS call rests on 2 buds per color and is not seen in the same study's open petals. Swapping the two
   would leave the counts at 9, 7 and 3.
