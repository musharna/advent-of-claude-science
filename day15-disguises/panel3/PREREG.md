# Masquerade screen: bars set 2026-12-11 before any photo is fetched

Question: do CLIP ViT-L/14 and BioCLIP 2 call masquerading species the object they imitate (twig, dead leaf, leaf,
seaweed, bird droppings, thorn, stone)?
Panel: panel3.py, 11 systems. iNaturalist research grade, CC0/CC BY, one photo per observation, by votes; 60 mimic
photos split over its taxa, 20 per relative and target taxon; larva annotation for the two caterpillar systems (mimics and
relatives). Targets without an iNaturalist taxon (twig, dead leaf, bird droppings, thorn, stone) are Openverse CC0/CC BY
photos, 20 per query, titles naming an animal (moth, caterpillar, spider, insect, mimic, larva, bug, butterfly, beetle) dropped.
Observations used in Day 6/8, the fixed-model sets, panel2 or the sweep are skipped.
Scoring (screen.py, same as panel2): zero-shot "a photo of <word>" vs "a photo of <truth>". Per system and model:
  gate: target called <word> over 2x as often as relatives (95% CI low end, taxa then photos resampled);
  fooled: mimic called <word> over 2x as often as relatives, same CI rule. A system whose gate fails is reported, not scored.
Known limits: leaf fish has few observations (Monocirrhus 39 total); juvenile-only leaf mimicry (Platax, Lobotes) is not
stage-filtered; Openverse targets are less curated than iNaturalist.
