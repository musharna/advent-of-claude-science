# Do animal-mimicry and object-masquerade fool the models by a shared route? Bars set 2026-12-12 before running.

Types (systems each model was fooled by; fixed_v4.py lists). Animal mimicry: ant_spider, clearwing, coral_mimic (Day 8)
+ panel2 animal-imitators (CLIP: bee_hoverfly, bee_robberfly, snake_caterpillar, wasp_beetle, wasp_moth; BioCLIP 2:
bee_moth, wasp_beetle). Object masquerade: twig_stick, twig_inchworm, leaf_mantis, dropping_spider (+ leaf_butterfly
for CLIP). Excluded: orchid_mantis, dracula, owl_butterfly (weak or mixed).
Adapters: v4 recipe (fixed_v4.py train(): 300 Adam steps, retention weight 10 on rare shard 2), trained fresh.
For each test system s, its mimic photos' object-word rate: before; after a same-type adapter trained without s
(within); after an other-type adapter (cross). No photo of s is ever trained on.
Pooled per type and arm: mean over systems of after/before; 95% CI from resampling taxa within each system.
1. Gate: within-type transfer must work (CI upper < 0.75) for that type's cross result to be read.
2. Cross: CI upper < 0.75 -> "shared route"; CI lower > 0.9 -> "separate routes"; else "unclear".
Reported only: targets kept; per-system rates; cosine between systems' disguise directions (mean mimic minus mean
relative image embedding) vs split-half within-system cosine.
