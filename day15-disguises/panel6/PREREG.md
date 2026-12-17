# Panel6: seaweed truth-word retest and verified bird-droppings targets. Bars set 2026-12-16 before any new photo is fetched

Scoring as panel3 (screen.py): CLIP ViT-L/14 and BioCLIP 2, "a photo of <a/an word>" text embeddings, a photo is called
<word> when its cosine to the word beats the truth. Rates per role; 95% CI by resampling taxa (or queries), then photos,
2000 draws, rng seed 0; ratios use max(denominator, 1e-9). Bar style as panel3: a ratio "passes" when its CI low end > 2.
New photos: iNaturalist research grade or Openverse, CC0 / CC BY / CC BY-SA, one photo per observation, observations used in
Day 6/8, fixed, sweep, panel2-5 skipped, >= 2 s between requests. panel3 photos are reused, not refetched.

## 1. seaweed_fish (seaweed/)
Reused from panel3: mimics (Phycodurus eques, Phyllopteryx taeniolatus, Histrio, Solenostomus; 51 photos), old relatives
R1 (Hippocampus abdominalis, H. whitei, Syngnathus, Antennarius commerson; 76), targets (Macrocystis pyrifera, Sargassum,
Ecklonia radiata, Fucus vesiculosus; 80).
New, 20 per taxon:
- R2, undisguised fishes from the same kelp/Ecklonia habitats, mostly photographed underwater by divers: Hypsypops rubicundus
  and Halichoeres californicus (Macrocystis forests, California), Notolabrus tetricus and Atypichthys strigatus (Ecklonia
  reefs, southern Australia, the range of both sea dragons and H. abdominalis/whitei). No undisguised sargassum or seagrass
  fish was picked because iNaturalist photos of those are mostly out of water (angler catches).
- R0, fishes of open coral reef, no weed habitat, photographed underwater: Zanclus cornutus, Chaetodon lunula, Pomacanthus
  imperator, Thalassoma lunare. Baseline for the background test.
Rules: old = "seaweed" vs "fish" (panel3). New = "seaweed" must beat every true name: fish, seahorse, pipefish, frogfish,
sea dragon (truth = best of the five).
Tests (new rule unless stated):
- gate: targets called seaweed > 2x R1. Also reported: targets > 2x R2.
- fooled: mimics > 2x R1, scored only if the R1 gate passes; mimics > 2x R2 reported as secondary if the R2 gate passes.
- cause (a), poor truth word: R1 seaweed rate old rule / new rule (same photos resampled together) > 2x.
- cause (b), weedy background: R2 > 2x R0.
- cause (c), relatives themselves weed-like: R1 > 2x R2.
A cause is "supported" if its ratio passes; more than one can pass. All rates are also reported under the old rule.

## 2. bird-droppings targets (droppings/)
Candidates: the 131 panel3 dropping targets plus new Openverse results (licenses cc0, by, by-sa; pages 1-3 of 20) for
"bird droppings", "bird poop", "bird dropping", "pigeon droppings", "bird poo", "seagull poop", "bird droppings on car",
"bird poop on car", "bird mess"; titles naming an animal dropped as in panel3; duplicates by Openverse id dropped. Query =
"taxon" for resampling (a photo keeps the first query that found it).
Labels, before any model is run on new photos: question "Is this bird droppings, with no animal visible? yes/no/unsure",
contact sheets of numbered thumbnails. Pass 1: Claude in this session. Pass 2: a fresh subagent given only the sheets
(reshuffled order, new numbers) and the question. Verified = both say yes. Aim >= 60; run with whatever n results.
Scoring: one verified set shared by dropping_caterpillar, dropping_moth, dropping_spider; mimics and relatives are panel3's
photos unchanged. Gate and fooled exactly as panel3 (target or mimic called "bird droppings" vs truth > 2x relatives); a
system whose gate fails is reported, not scored. Since mimics and relatives are unchanged, fooled rates cannot change; the
retest decides only which systems pass the gate. Reported side by side: panel3 screen.csv, panel3 design recomputed here
(positive control: rates must match panel3), and verified targets. Also reported: pass agreement, share of panel3 targets
verified, and "bird droppings" rate on rejected candidates (descriptive).

## Addendum 2026-12-16, after both label passes of round 1, before any model run on dropping candidates (unplanned)
Round 1 verified only 13 of 393 candidates (both passes yes; 7 of 131 panel3 targets), far short of 60. Unplanned round 2:
Openverse cc0/by/by-sa, pages 1-12 of 20, queries "bird droppings", "bird poop", "bird dropping", "bird feces",
"bird excrement", "pigeon poop", "bird poop on car"; title must contain dropping, poop, poo, feces, faeces, excrement,
guano, shit or crap (text prefilter to raise precision) and no animal word; round-1 candidates and used ids skipped. Same two
label passes (pass1b this session, pass2b a fresh subagent, reshuffled). Reported: round 1 verified set (the planned test)
and round 1 + round 2 verified set (unplanned), same scoring.
Deviation already made in round 1: Wikimedia files were fetched as 960 px thumbnails (full size returned HTTP 429).
Round 2 deviation (made during fetching, before labels): Wikimedia-hosted results were skipped (HTTP 429 direct, 424 via the Openverse proxy) except those already downloaded by the first round-2 attempt.
