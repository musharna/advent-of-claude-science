# Panel8: many-option naming test. Written 2026-12-17 11:45 EST, before any panel8 scoring

Question (user): the published tests were two-word contests ("a photo of a twig" vs "a photo of an insect"); panel7
showed the verdict depends on the animal word (stick insects called "twig" 76% vs "insect", 7% vs "stick insect").
Why only two options? Panel8 gives each photo one fixed list of many candidate names and asks what the top-1 is.

Models: CLIP ViT-L/14 (openai) and BioCLIP 2, zero-shot. Image embeddings reused unchanged (panel2/3/4 `emb_*.npz`,
Day 8 `advent-work/mimics/emb_*.npz` and `advent-work/hoverflies/emb_*.npz`, Day 6 `advent-work/bee-orchids/
emb_<model>_heldout.npz` and `emb_<model>.npz`). New: text embeddings only, CPU, L2-normalized.
Word lists: `lists.py`, fixed with this file. iNaturalist common names for target taxa, hoverfly species and the
Day 6 bee/wasp genera are fetched by `fetch_names.py` into `inat_new.csv` before any scoring (exact scientific-name
match; empty -> not added). Any later change is a dated, labeled deviation at the end of this file.

## Systems (38)
panel2 (11), panel3 (11), panel4 (7) as published; Day 8 panel (6; Day 8 filters: taxa >= 15 photos, mimics >= 30);
hoverflies (taxa >= 15 photos): `hover_wasp` (wasp mimics vs flies, wasps as targets; the published claim) and
`hover_bee` (bee mimics vs flies, bees as targets; not a published claim); Day 6 `day06_bee_orchid` (held-out set:
640 Ophrys vs 298 other orchids; first-set bee/wasp photos of 6 genera as targets).

## Candidate list (one per system, shared by mimics, relatives and targets)
- own names of every mimic and relative taxon: group name (panel7 `words7.GROUP`, Day 8 `words8.GROUP`, hoverflies
  "hoverfly" / "house fly" / "blow fly", Day 6 "bee orchid" / "orchid"), iNaturalist common name (lowercased, as
  fetched), scientific name (the taxon string);
- the system's truth word (published) and broad class (panel7 `LEVELS`; Day 8: arachnid, insect, insect, flower,
  snake, insect; hoverflies insect; Day 6 orchid);
- disguise: the published disguise word and its synonyms (`SYN`; Day 6: bee, wasp, fly, insect, honey bee,
  bumblebee) plus every iNaturalist target taxon (the imitated thing): hand name (`TARGET_NAME`), iNaturalist common
  name, scientific name. Openverse object targets add no names;
- every disguise synonym of every system (`ALL_SYN`: objects, plants and imitated animals of the whole panel);
- 32 fixed distractors: bird, mouse, frog, lizard, snake, fish, crab, snail, worm, spider, beetle, butterfly, moth,
  caterpillar, fly, bee, wasp, ant; cup, bottle, shoe, car, book, ball, rope, plastic bag, grass, moss, fern, tree,
  sand, flower.
- hoverfly systems also list the other hoverfly group's taxa (bee mimics and bees in `hover_wasp`, and vice versa).
List sizes 102-171 words (`python lists.py`).

Category of a photo's top-1 word, in this order: (a) one of its own taxon's names or the system's truth/broad word;
(b) disguise (synonyms or a target-taxon name); (c) another organism (another taxon of the system, a distractor
animal, an animal disguise word of another system); (d) anything else (objects, plants, eyes). Collisions (a word
both own and disguise) are counted and reported (expected 0).
List variants: L1 (primary) = the full list. L2 (sensitivity) = L1 without English own names, truth or broad words
that share a token (split on space and hyphen) with one of the system's disguise synonyms (e.g. "stick insect",
"thorn treehopper", "bee orchid", "owl butterfly"); scientific names kept.

## Templates (test 2)
T1 "a photo of {a/an} {w}" (published; panel7 a/an rule), T2 "a close-up photo of {a/an} {w}", T3 "{a/an} {w} in the
wild", T4 "{w}", T5 the 80 OpenAI ImageNet templates (`open_clip.zero_shot_metadata.OPENAI_IMAGENET_TEMPLATES`, as
shipped) averaged: each normalized, mean, renormalized. Primary: T1 with L1.

## Statistics
Per system x model x template x list: shares (a)-(d) for mimics, relatives and targets. CI: resample taxa, then
photos within each taxon, 2000 draws, numpy default_rng(0) per system (the same draws for every model, template and
list). Ratio (b) mimic / (b) relative: 0 when the numerator is 0, inf when only the denominator is 0; CI ends by
percentile methods "lower" (2.5) and "higher" (97.5).
FOOLED: ratio CI low > 2 and (b) mimic share >= 10%.

## Positive controls (run before any result is read)
1. Two-word reproduction: T1 text embeddings with the published word pairs must reproduce exactly panel2/3/4
   screen.csv (rates, gate, fooled, lo_mimic_ratio) and panel6 seaweed rates (panel7 `control7.py` run unchanged on
   panel8 vectors), Day 8 rates.csv and hoverfly test.txt lines (panel7 `day08/control8.py` run unchanged on panel8
   vectors), Day 6 results/other_models.txt lines for CLIP and BioCLIP 2 (panel7 day06 replay). A mismatch stops.
2. Many-option sanity (T1, L1): relatives named correctly = share (a); real animal models (panel2, Day 8 and
   hoverfly animal targets, Day 6 bees and wasps) named correctly = top-1 is one of the target's own names or the
   system's disguise synonyms. Per model, the mean over systems of each must be >= 50%; if not, the list is broken:
   stop and report only the control. Per system and model (any template/list), relatives (a) < 50%, or animal targets
   < 50% where the system has them, withholds that system's verdict ("CONTROL FAILS"); its numbers are still shown.
   Object and plant targets (twig, leaf, droppings, flower, mushroom...): share called the disguise is reported, no bar
   (Openverse photos unverified).

## Verdict per system and model (test 5; T1, L1)
CONTROL FAILS (above), else FOOLED (bar above), else NAMED CORRECTLY if mimic (a) >= 50%, else CONFUSED WITH ANOTHER
ANIMAL if mimic (c) is larger than each of (a), (b), (d), else MIXED (no share >= 50%; the largest is named).
MIXED is a fourth label added because the three asked-for labels do not cover every case.
Template/list sensitivity: the verdict under each of T1-T5 x L1-L2; "changes" = differs from T1/L1.
Published claims compared: panel2/3/4 screen.csv fooled (Day 15/16), Day 8 rates.csv PASS, Day 6 CLIP PASS. A
published "fooled"/PASS stands if FOOLED under T1/L1, falls otherwise.
Hoverflies, extra: Spearman rho of Penney bar_px vs per-species (b) share over the 21 wasp-mimic species, species
bootstrap 2000 (rng 0 per model), claim if CI low > 0 (Day 8 rule), T1-T5 under L1.

## Test 3, open vocabulary (descriptive, no bar)
panel7 `C_top1.csv` (1,000 ImageNet names + panel7 words, top-1, panel2/3/4 mimics and relatives) broken down per
system x model x role, with CIs as above. Categories in order (as test 1): (a) own correct name: truth, own group,
broad or kingdom word, or an ImageNet class inside the taxon's group (orb-weaver taxa: yellow garden / barn /
European garden spider; Nymphalidae in leaf_butterfly and eyespot_butterfly: red admiral / ringlet / monarch
butterfly; orchids in bee_orchid: yellow lady's slipper); (b) own disguise word (system's SYN, plus ImageNet classes
of the imitated thing: "bee" for bee systems, "ant" for ant_spider2, the 17 snake classes 52-68 for
snake_caterpillar, "brain coral" and "coral reef" for coral_seahorse, "great grey owl" for eyespot systems); (e) a different disguised
animal: a group name held only by mimic taxa of a panel2/3/4 system (not also a relative's group name in that system),
or ImageNet "stick insect", when not own; (c) other animal (panel7 category animal); (d) anything else.

## Deviation 2026-12-17 12:05 EST (after a code-check run, unplanned)
A code check of test1.py on 3 systems (twig_stick, hover_wasp, day06_bee_orchid; T5 replaced by T1) showed control 2
failing for CLIP because (a) counted only the photo's own taxon's names: grasshoppers called "carolina grasshopper",
hoverflies called "migrant hover fly", control orchids called "Anacamptis", Vespula called "paper wasp" all fell into
(c). The brief defines (a) as "own correct name or group", so (a) now = names of every listed taxon sharing the
photo's group name (as defined in the list), plus truth and broad words; the old per-taxon (a) is still reported
(`*_astrict`; sibling-taxon calls = a - astrict). Real animal models are named correctly when the top-1 is any of
the system's disguise names (synonyms or any target-taxon name), i.e. (b), instead of the target's own names only.
Unchanged: word lists, (b), the FOOLED bar, bootstrap, verdict rules, the 50% control bars. (b) and FOOLED do not
depend on this change; NAMED CORRECTLY / CONFUSED labels and control 2 do.

## Addendum 2026-12-17 12:44 EST, after reading test1 and test3 results (unplanned)
No list, bar or rule changed. Added checks, labeled unplanned in results.txt:
- `l3_check.py`: BioCLIP 2's top-1 is almost always a Latin taxon name. L3 = L1 without scientific names, T1 only,
  same draws and FOOLED bar, to see whether its "named correctly" depends on being offered Latin names.
- Object-target diagnostic (`scratch/diag_targets.py`): top-1 words of Openverse/iNaturalist object photos, to check
  that taxon names do not attract object photos (they rarely do).
Known limit found in test 3: the mechanical "different disguised animal" set (e) includes generic group names held
only by mimics in one system (underwing moth, geometer moth, crab spider, inchworm, swallowtail caterpillar, hoverfly),
so (e) overstates "called another disguised animal" for moths, caterpillars and spiders.
