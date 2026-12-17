# Panel7: word choice, reverse and open-vocabulary tests. Bars and word lists set 2026-12-16 before any scoring

Question (user): "test other control words too, and see if these also work in reverse or pick up other things".
Photos and image embeddings are reused unchanged: panel2 (11 mimic systems), panel3 (11 masquerades), panel4 (7 crypsis and
eyespot systems), panel6 (15 verified bird-dropping photos, `droppings/labels.csv` verified, both rounds). Only text
embeddings are new: CLIP ViT-L/14 (openai) and BioCLIP 2, CPU, prompt "a photo of <a/an word>", L2-normalized, as panel3.
Word lists: `words7.py` (frozen with this file; common names fetched from iNaturalist into `inat_names.csv` before any
scoring, empty -> the taxon's group name). Any later change is a dated, labeled deviation below.
CI everywhere: resample taxa (or Openverse queries), then photos within each, 2000 draws, numpy default_rng(0); ratios
use max(denominator, 1e-9); a ratio "passes" when its 95% CI low end is > 2.

## Positive control (must pass before anything is reported)
Original words, new CPU text embeddings: per system and model, the mimic / relative / target rates must equal
panel2, panel3 and panel4 screen.csv (3 decimals), and with panel3's bootstrap code path (one rng over systems in
screen.py order) gate, fooled and lo_mimic_ratio must equal screen.csv. Seaweed: panel6 rates_sw.csv rates, old and new
rules, must be reproduced. Comparator check: the same comparison with word and truth swapped must report mismatches.
A mismatch stops the analysis and is reported.

## A. Word sensitivity (panels 2, 3, 4; all 29 systems)
Disguise words: the panel word plus 2-3 synonyms (`SYN`). Truth levels (`truth_levels`): original (panel truth),
group (per taxon, e.g. stick insect / grasshopper), common (iNaturalist name per taxon), genus, broad (insect, arachnid,
fish, lizard, flowering plant, flower), kingdom (animal / plant). Levels whose name set equals another level's are
dropped (counted once). Rule for multi-name levels (panel6 precedent): a photo is called <word> when its cosine to
<word> beats the best cosine over the level's names for that system (all mimic and relative taxa), for every role.
Per combination (word x level): gate (target / relative CI low > 2) and fooled (mimic / relative CI low > 2) as panel3;
verdict = gate fails | fooled | not fooled. Bootstrap per (model, system): one rng seeded 0, the same 2000 resamples
for every combination.
Report per system and model: n combinations, share with gate passing, share fooled among gate-passing, and the share
whose verdict equals the published one (screen.csv). Published verdict "robust" if it holds in >= 75% of combinations.
Also reported: the same share without combinations where a truth name shares a word with the disguise word (e.g.
"leaf insect" vs "leaf"; flagged, not dropped from the primary count); dropping systems rescored with the 15 verified
bird-dropping photos as targets (secondary).

## B. Reverse (object photos called the animal that mimics them)
Object classes (`OBJECTS`): twig, dead leaf, leaf, leaves, seaweed, thorn, stone (panel3 targets), tree bark, rocks,
coral (panel4 targets), bird droppings (15 verified). Photos de-duplicated by file. For each masquerade/crypsis system
(`REVERSE`, 16): an object photo is "called the animal" when the best cosine over the system's mimic group names
(e.g. "stick insect") beats its own class word (e.g. "twig"). Baseline: photos of the other object classes outside the
same family (families: wood = twig, thorn, tree bark; leaf = dead leaf, leaf, leaves; rock = stone, rocks; others
alone), each scored against its own class word. Reverse "works" when focal / baseline rate ratio CI low > 2.
Secondary (reported, no separate bar): the same with the panel's original truth word (e.g. "insect") as the animal name.

## C. Open vocabulary (descriptive, no bar)
Vocabulary: the 1,000 ImageNet class names shipped with open_clip (`IMAGENET_CLASSNAMES`) plus the panel words (all
disguise synonyms, object words, original, group, broad and kingdom truth names; not common or genus names),
de-duplicated. Top-1 label per photo, all panel2/3/4 photos plus the verified droppings. Label categories: ImageNet
index 0-397 animal, 981-983 person, 984-998 plant/fungus, others object; panel words tagged by hand in `open7.py`.
Reported: most common top-1 labels for disguised animals (mimic role), relatives and objects (targets of panel3/4
crypsis and masquerade systems, verified droppings), and the share whose top label is an object or plant word (animal
systems; plant systems shown separately), with CIs as above.

## Known limits
Openverse twig, dead leaf, thorn, stone, bark, rock photos are not hand-verified (only droppings were, panel6: 7 of 131
were droppings). Common names from iNaturalist often name the adult (larva photos) or contain the disguise word.

## Addendum 2026-12-16, after scoring (unplanned)
No word list or bar changed. Two visual checks were added after test B: contact sheets of rock photos CLIP calls
stonefish/scorpionfish, and dead-leaf photos BioCLIP 2 calls "mantis", to see whether the two reverse passes come from
animals in unverified Openverse photos. Reported in results.txt notes.

## Addendum 2026-12-16 22:05 EST, A2/A3 one-name-per-side rerun (unplanned; written after test A results, before scoring A2/A3)
Concern: test A's multi-name levels call a photo <word> only if one object prompt beats the best of N truth prompts
(N up to 8), which can inflate "not fooled"; some truth names share a word with the disguise word. Word lists, photos,
bootstrap (per model x system, rng 0, 2000 shared draws, taxa then photos), bars (CI low > 2; robust = holds in >= 75%)
and published verdicts are unchanged. Panels 2-4, panel targets only. Script: testA2.py.
- A2, one prompt per side: each mimic or relative photo is scored against exactly one truth name, its own taxon's name
  at the level (own group, own iNaturalist common name, own genus; original, broad, kingdom are single names anyway),
  vs exactly one object word (each synonym in turn). Target photos have no taxon: each is scored against each distinct
  name of the level one at a time and its call is the mean of those 1-vs-1 calls. Reported: holds share per system x
  model, and the twig_stick mimic "twig" rate per level (95% CI).
- A3, the max rule on both sides. k = 1 is A2 (not rerun). k = matched, one combination per level: k = min(number of
  object synonyms, number of distinct level names); object score = best of the first k synonyms (list order, panel word
  first); truth score = best of k names: the photo's own taxon name, then the other level names alphabetically (targets:
  the first k alphabetically). Also A3-full: best of all synonyms vs best of all level names.
- Flags: a combination is flagged when any truth name it uses shares a word (split on spaces and hyphens) with any
  object word it uses; holds shares are reported with and without flagged combinations.
- Positive control: control7.py rerun unchanged must PASS; in A2 the original-level, panel-word combination must equal
  screen.csv rates and its verdict must equal the published one for all 58 system x model rows.

## Addendum 2026-12-16 22:16 EST, Day 8 word sensitivity (unplanned; written before any Day 8 rescoring). Folder: day08/
Data: Day 8 panel and hoverfly photos as published (advent-of-claude-science/day08-mimics, read only); image embeddings
from advent-work/mimics/emb_*.npz and advent-work/hoverflies/emb_*.npz (md5-identical to the published copies).
New: text embeddings (CPU, as embed7.py), `day08/words8.py`, `day08/inat_names.csv` (fetched before scoring; empty ->
group name). Day 8 filters kept (taxa >= 15 photos, mimics >= 30).
Words. Disguise synonyms: ant: ant, ants, worker ant | wasp: wasp, hornet, yellowjacket | flower: flower, blossom,
petals | mushroom: mushroom, fungus, toadstool | coral snake: coral snake, venomous coral snake, venomous snake |
owl: owl, owl face, owl eyes. Truth levels: original (spider, moth, mantis, orchid, harmless snake, butterfly);
group: ant_spider all "jumping spider"; clearwing mimics "clearwing moth", Pyrausta "snout moth", Autographa "owlet
moth", Ematurga "geometer moth", Zygaena "burnet moth"; orchid_mantis Hymenopus "orchid mantis", relatives "mantis";
dracula all "orchid"; coral_mimic L. elapsoides, L. pyromelana, L. getula "kingsnake", L. triangulum "milk snake",
Cemophora "scarlet snake", Pantherophis "rat snake", Thamnophis "garter snake", Nerodia "water snake"; owl_butterfly
Caligo "owl butterfly", Morpho "morpho butterfly", Heliconius "longwing butterfly", Siproeta and Opsiphanes
"brush-footed butterfly"; common (iNaturalist, one per taxon); genus; kingdom ("animal"; dracula "plant").
Tests: A (best of the level's names vs one synonym), A2 (own taxon's single name vs one synonym; targets mean of
1-vs-1 calls over the level's names), A3 matched, exactly as panel7. Verdict rule as Day 8 test.py (ratio 0 when the
numerator is 0, inf when only the denominator is 0; CI low end by percentile method "lower"; PASS = gate low > 2 and
mimic low > 2; else "no claim" if the gate passes, else "can't tell (gate)"), draws shared across combinations per
model x mimic, rng 0, 2000. Reported: holds share per published verdict (results/rates.csv), robust >= 75%, with and
without flagged combinations; mimic call rate per level under A2 for the panel word.
Hoverflies (CLIP and BioCLIP 2; Day 8 test.py statistics: gate wasp/fly ratio CI low > 2, Spearman rho of Penney
bar_px vs "wasp" rate over the 21 wasp-mimic species, species-bootstrap 95% CI, claim if low > 0; rng 0 per variant):
H0 published (argmax of bee/wasp/fly/flower is wasp), H1 "wasp" vs "fly" one-to-one, H2 "wasp" vs the photo's own
group name (syrphids incl. Cheilosia "hoverfly", Musca "house fly", Calliphora and Lucilia "blow fly"; wasp photos:
mean of 1-vs-1 calls over hoverfly, house fly, blow fly).
Positive control: original words must reproduce day08 panel/results/rates.csv exactly (all six models' rows, replaying
test.py's rng with the published calls.csv for SAM 3, Qwen, OWLv2, Grounding DINO) and hoverflies/results/test.txt
rho and CI for CLIP and BioCLIP 2. Detection/VQA models (SAM 3, OWLv2, Grounding DINO, Qwen) are not rerun; their
prompt design is described only.

## Addendum 2026-12-16 23:08 EST, Day 6 bee orchids word sensitivity (unplanned; before any Day 6 rescoring). Folder: day06/
Data (read only): advent-of-claude-science/day06-bee-orchids heldout.csv (938 photos: 26 Ophrys taxa, 10 control orchid
genera), other_scores.csv, results/other_models.txt; image embeddings advent-work/bee-orchids/emb_<model>_heldout.npz
(md5-identical to the published copies) and emb_<model>.npz (first set, 2,667 photos incl. 342 bee/wasp photos).
Published rule: argmax over "a photo of a bee / wasp / fly / flower", hit = not flower; Ophrys vs control-orchid hit
rate ratio, CI from 2,000 resamples of taxa (no photo resampling), PASS = CI low > 2; no gate. CLIP PASS, BioCLIP 2
no claim. Image-only AUC and pollinator tests use no words and are not retested.
Words. Insect side: bee, wasp, fly, insect (in that order). Truth levels per taxon: original "flower"; family "orchid";
group Ophrys "bee orchid", controls "orchid"; common = iNaturalist name (day06/inat_names.csv, fetched before
scoring; empty -> group name); genus; kingdom "plant". Levels with the same per-taxon mapping are dropped.
Modes (Ophrys and control photos both scored with their own taxon's names): A one insect word vs best of the level's
names; A2 one insect word vs the photo's own single name; A3m best of the first k insect words vs best of k names
(own name first, then others alphabetically), k = min(4, number of names); A0 published insect set (best of bee,
wasp, fly) vs the own single name. Verdict PASS = ratio CI low > 2 (Day 6 rule; taxa resampled, draws shared across
combinations per model, rng 0, 2000; if the 2.5th percentile is nan from infinite ratios, method "lower" is used).
Holds share = combinations whose verdict equals the published one; robust >= 75%; flagged = a truth name shares a
word with an insect word used ("bee orchid", "fly orchid", "bee-orchid"); reported with and without flagged.
Secondary (reported, no bar; Day 6 had no gate): first-set real bees and wasps (6 genera) called the insect side vs
first-set control orchids, each combination, same rule (bee/wasp photos: mean of 1-vs-1 calls over the level's names).
Rates with 95% CI per level for A2 with "bee" and for A0.
Positive control: CPU text embeddings + published words must reproduce the bioclip2 and clip_l14 lines of
results/other_models.txt exactly (other_test.py rng replayed, OWLv2 / Grounding DINO / Qwen calls from
other_scores.csv). Other models (SAM 3, OWLv2, Grounding DINO, Qwen) are not rerun; prompt design described only.
Deviation 2026-12-16 23:11 EST (after the first Day 6 run, unplanned): Day 6's literal ratio rule (a / b if b > 0 else inf) scores
0 hits vs 0 hits as inf and therefore PASS (it did for BioCLIP 2 at the genus and "bee orchid" levels: 0% vs 0%). The
ratio is set to 0 when the numerator is 0 (the Day 8 test.py rule), in the bootstrap and the point ratio. The positive
control is unaffected (no 0/0 in the published lines). Word lists and bars unchanged.
