# Mimic-fixed v4 (masquerade): bars set 2026-12-12 after the panel3 screen, before any v4 training

Recipe: v3 unchanged (correction A, retention weight 10 on unlabeled rare-species shard 2, 300 Adam steps), per model.
Training set: Day 8 x6 + that model's panel2 fooled systems + its panel3 fooled systems. panel3 fooled (gate pass),
both models: twig_stick, twig_inchworm, leaf_mantis, dropping_spider.
  1. Each panel3 fooled system, 5-fold photo CV: mimic rate CI upper under 0.5x zero-shot (taxa then photos
     resampled); target (real object) rate under CV no more than 5 points below zero-shot. (v3 used target >= 95%;
     masquerade object photos start at 0.71-0.95, so the bar is relative.)
  2. Leave-one-system-out over panel3 fooled systems: reported.
  3. Rare-species shards 7-8 (never used): top-1 drop under 1 point at the 95% CI upper bound, both templates.
  4. Reported: panel3 systems not trained on (before/after object-call rates), v3 systems under CV, hoverflies,
     Limenitis.
Pass = 1 on all four systems and 3. No retuning after results; local only (no release without the user's OK).
