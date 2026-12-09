# PREREG P: when BioCLIP 2 misnames a white animal, does it name a white species? (written 2026-12-09, before scoring)

Question: are BioCLIP 2's wrong zero-shot answers on white animals whiter species than its wrong answers on
normal photos of the same species?

## Data (as PREREG D, already embedded)
- White: off-project Y photos (`albino-pilot/data/labels_b.json`) of squirrel, robin, hawk, sparrow, crow (231).
- Normal: the pilot's random research-grade photos of the same 5 species (`manifest.json` label 0).
- Answers: zero-shot top-1 over the 1,431-species label set (`text_d.npy`), as PREREG D. No adapter.

## Whiteness of a species
score(s) = w · t_s, with w = Day 7's white direction (`albino-pilot/data/w.npy`) and t_s the species' text
embedding; reported as a percentile among the 1,431 species (100 = whitest).

## Controls (run first; failing any = no verdict)
1. Score validity: 20 species white as adults, listed now — Bubo scandiacus, Ardea alba, Egretta thula, Cygnus olor,
   C. buccinator, C. columbianus, Anser caerulescens, A. rossii, Eudocimus albus, Plectrophenax nivalis, Pelecanus
   erythrorhynchos, Ursus maritimus, Oreamnos americanus, Vulpes lagopus, Grus americana, Mycteria americana,
   Pagophila eburnea, Elanus leucurus, Phaethon lepturus, P. rubricauda — must outscore the other species, AUC ≥ 0.80.
2. Planted: replacing a random half of the normal photos' wrong answers with random control-list species must give
   difference ≥ 10 percentile points, CI lower bound > 0.
3. Null: normal photos' wrong answers split at random into two halves must give a CI that includes 0.

## Main test
Difference = mean percentile of wrong answers on white photos − on normal photos, pooled over the 5 species;
95% CI by bootstrap over photos within species and group (2,000 draws, seed 20261209).
- LEANS WHITE: difference ≥ 10 points and CI lower bound > 0.
- NO LEAN: CI upper bound < 5.
- Otherwise UNCLEAR.
Secondary: share of wrong answers in the whitest 10% of species, white vs normal photos; per-species lists of the
most common wrong answers.

If control 1 fails, the text score is not a whiteness measure; no verdict, and an image-based score needs its own plan.
