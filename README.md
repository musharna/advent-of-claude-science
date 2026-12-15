# Advent of Claude Science

One small piece of real research a day, done with Claude Code. A science version of Ado Kukic's
[Advent of Claude](https://adocomplete.com/advent-of-claude-2025).

Each day has its own folder with the code, the checks and their results, and the figures.

| Day | Question | Result |
|---|---|---|
| [1](day01-lobelia-silhouettes/) | Can code redo hand-restored silhouettes of pressed *Lobelia*, including the folded ones? | Mostly for straight plants (22 of 24); 5 of 7 bent plants once the fold angle is left free |
| [2](day02-orchid-albas/) | Does an orchid ID model trained only on species names set rare white (alba) flowers apart, and can that find them in other species? | Yes: albas confirmed by eye in 118 species across 37 genera |
| [3](day03-bee-uv/) | Can a model see a flower's ultraviolet pattern in an ordinary photo? | Not from 45 training photos: brightness alone matched the real UV better (median r 0.38 vs 0.27 on 13 photos by another photographer) |
| [4](day04-tree-height/) | How tall is a tree, from one photo? | Ranks trees well against airborne LiDAR (rank correlation 0.74 to 0.86, 478 trees, 3 cities), but small trees read tall and tall trees short; typical error 25 to 33% |
| [5](day05-uv-spectra/) | Does a flower's visible color predict how much UV it reflects, and what would a camera need to see it? | Partly: the visible spectrum beats a camera's three colors (r 0.64 vs 0.51 on 8,559 new spectra), and one extra 480 nm filter gets nearly all of that (0.63) |
| [6](day06-bee-orchids/) | Bee orchids look like insects to bees; do they to AI models? | Yes for SAM 3: an "insect" in 49% of new bee orchid photos vs 12% of other orchids (4.2 times, 95% CI 2.7 to 7.1), no real insect in 60 checked; 3 of 6 models pass the same bar |
| [7](day07-white-coats/) | Does a "white" direction in BioCLIP 2, built only from white vs normal gray squirrels, find white birds too? | Yes: a white animal outranks a normal one of its species 85 to 98% of the time in 5 species (pooled 0.905, 95% CI 0.886 to 0.923); it also ranks melanistic (black) squirrels high, so part of it means "unusual coat" |
| [8](day08-mimics/) | Do AI models fall for other mimics too? | Yes for animals that imitate animals: ant-mimic spiders, clearwing moths and coral snake mimics are called "ant", "wasp", "coral snake" in 51 to 99% of photos vs 0 to 28% of relatives (4 of 6 models; the other two call the relatives too), orchid mantis "flower" 3 of 6; *Dracula* orchids ("mushroom") and owl butterflies ("owl") hardly ever. Hoverflies people rate more wasp-like are called "wasp" more by CLIP (rank correlation 0.63, 95% CI 0.21 to 0.89) |
| [9](day09-white-names/) | BioCLIP 2 can tell an animal is white; can it still name it? | Not always: white red-tailed hawks are named right 43% of the time vs 78% of normal ones, white house sparrows 53% vs 88%. A reference built from other white photos of the same species lifts them to 61% and 67% with normal photos unchanged (81%); a general fix trained on other species costs normal photos (81% to 74%) |
| [10](day10-flower-clock/) | Does Linnaeus's 1751 flower clock still keep time in iNaturalist photos? | Loosely, on the third test: flowers he lists as opening early are photographed earlier in the day than flowers nearby (rank correlation 0.68, 95% CI 0.33 to 0.85, 26 species); the first test, on all photos, was unclear |
| [11](day11-purpurata-forms/) | Can a model learn orchid growers' form names for *Cattleya purpurata* and *C. intermedia* from Flickr photos, and do they hold on award, show and garden plants? | Yes on all four testable axes, tested once on 477 photos of award, show and garden plants: lip color 76% balanced accuracy vs 38% for plain color (8 forms), petal pattern 75% vs 60%, *C. intermedia* color 69% vs 25%, pattern 92% vs 48%; rubra and sanguinea still get swapped |
| [12](day12-vanilla-virus/) | How much of the RNA in public orchid sequencing libraries comes from viruses? | Mostly one virus where it is high: 60 of 1,496 libraries (118 studies) are over half virus reads, all mainly Cymbidium mosaic virus; 34 are vanilla pods from a vanillin study, where all 36 libraries are 43 to 83% virus and the paper calls it "viral RNA contamination" |
| [13](day13-moth-orchid-labels/) | Does a moth orchid's chloroplast DNA, inherited from its mother, agree with its species label in NCBI's public sequencing archive? | Mostly: 16 of 355 *Phalaenopsis* samples (4.5%, 95% CI 2.8 to 7.2%) have a mother line their label doesn't name, all in 3 of 42 studies; 13 "*aphrodite*" carry *P. pulcherrima* chloroplasts |
| [14](day14-dendrobium-labels/) | Part 2: does the same chloroplast check hold up on *Dendrobium* samples in NCBI's sequencing archive? | Mostly: 24 of 1,753 (1.4%, 95% CI 0.9 to 2.0%) have a mother line their label doesn't name, in 10 of 167 studies; only 2 of 926 "*officinale*" samples. 9 of the 24 are one study described as *D. officinale*, whose samples are labeled *D. nobile*; their chloroplasts read *officinale* |

Jaret Arnold. Code and analysis written by Claude (Anthropic) in Claude Code, directed and checked by
Jaret Arnold.
