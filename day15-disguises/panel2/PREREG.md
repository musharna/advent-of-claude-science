# Wider mimic screen + fixed BioCLIP 2 v3: bars set 2026-12-09 before any photo is fetched

Screen (panel2.py, 11 systems; iNaturalist research grade, CC0/CC BY, one photo per observation, by votes; 60 mimic
photos split over its taxa, 20 per relative and target taxon; Day 6/8 observations excluded). Models CLIP ViT-L/14,
BioCLIP 2; zero-shot "a photo of <word>" vs "a photo of <truth>", as Day 8. Per system and model:
  gate: target called <word> over 2x as often as relatives (95% CI low end, taxa then photos resampled);
  fooled: mimic called <word> over 2x as often as relatives, same CI rule.
v3 fix: Day 8 v2 recipe (correction A + retention weight 10 on unlabeled rare-species shard 2), trained on the six
Day 8 systems plus every new system where BioCLIP 2 is fooled.
  1. Each new fooled system, 5-fold photo CV: mimic rate CI upper under 0.5x zero-shot, target kept >= 95%.
  2. Leave-one-system-out over new fooled systems: reported (does the fix carry to a held-out mimic?).
  3. Rare-species shards 5-6 (never used): top-1 drop under 1 point at the 95% CI upper bound, both templates.
  4. Hoverflies and Limenitis: reported.

Addendum 2026-12-09, after the screen, before any v3 training: BioCLIP 2 is fooled by bee_moth and wasp_beetle;
CLIP by bee_hoverfly, bee_robberfly, leaf_butterfly, snake_caterpillar, wasp_beetle and wasp_moth. A CLIP fix is
added with the same recipe and bars 1-4 (retention on CLIP embeddings of rare-species shard 2). Both models train on
all six Day 8 systems plus their own fooled new systems.
