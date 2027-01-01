# Day 21: what is different inside a white flower?

Two late steps in making anthocyanin, the red-to-blue flower pigment, are run by the genes DFR and ANS. In published
RNA comparisons of white and colored flowers of the same species, how often does the white flower have much less RNA
for one of them? Video: [video/day21.mp4](video/day21.mp4)

## Data

- 24 species whose color labels could be confirmed: 138 public RNA runs from the European Nucleotide Archive, one
  study per species, 2 or 3 samples per color. 19 species had enough reads to score; 5 did not.
- 17 more species with weaker labels (99 runs) are scored apart in `result_all.txt`.
- Photos are openly licensed; credits in `photos/credits.tsv`. Some show another plant of the species, not the study's.

## Files

| Path | What it is |
|---|---|
| `species.tsv` | One row per species: study, label grade, relatedness of the pair, runs, flower stage |
| `main/runs.tsv`, `extra/runs.tsv`, `extra/deep/runs.tsv` | Runs and download links |
| `counts.tsv.gz` | Reads per gene per run; `scripts/pack_counts.py unpack` turns it back into the scorer's input |
| `bait_ids.txt.gz` | IDs of the 16,594 proteins the reads were searched against, gene class first |
| `PREREG.md`, `FREEZE*.sha256`, `DEVIATIONS.md` | Rules, set after a pilot and its audit had covered 5 of the 19 studies; their hashes; changes |
| `scripts/11_count.py`, `score.py`, `20_analyze.py` | Count reads, score one species, make the result tables |
| `result_main.txt/.json`, `result_all.txt/.json` | Results: log2 white/colored, colored reads, call, controls |
| `labels/` | Check of every study's color labels |
| `audit/` | Outside check: each study's own paper, a second read file, other cut-offs |

## Methods

First 1,000,000 reads per run (4,000,000 for one species in `extra`), searched with DIAMOND 2.1.9 blastx
(best hit, e-value 1e-5) against UniProt enzymes, [KIPEs](https://github.com/bpucker/KIPEs) 3.5 flavonoid
proteins and reviewed *Arabidopsis* proteins. DFR and ANS reads count at 65% identity or more. "Lower in white": at
least 4 times less RNA, every white sample below every colored one, at least 10 reads in the colored flower.

## Results

| Group | Species |
|---|---|
| 9: at least 4 times less in white | chrysanthemum, sainfoin, hoary vervain (both genes); waxlip orchid, flowering tobacco, radish (DFR); Chinese violet cress, balloon flower, potato (ANS) |
| 7: neither gene even 2 times lower | cotton, iris, macadamia, flowering plum, two rhododendrons, rugosa rose |
| 3 unclear: 3 to 4.3 times less, but missing the rule | lotus, dogwood, skullcap |

About 1 species would reach the first group by general differences between the two plants alone. The reverse (4 times
less in the colored flower) never happens. The studies' own papers agree for 12 species, disagree for 2 (flowering
plum, *Rhododendron dauricum*) and do not report it for 4. For skullcap the paper measures the same drop, about 3 times,
and calls it lower (`audit/AUDIT.md` counts it as a third disagreement).

## Known issues

- All 5 scored studies seen before the rules were set came out lower in white; of the 14 new ones, 4 did (29%). Two of
  the 14, radish (lower) and skullcap (unclear), are species already seen in another study.
- The rules gave 9 lower and 10 not. Splitting the 10 into 7 and 3 came after the results (`DEVIATIONS.md`).
- Less RNA is not proof of the cause: published causes include a regulator (potato) and a transporter (cotton).
- The 19 are published comparisons, not a sample of nature. Only 5 were sampled before the flower opened, and a drop
  can have passed by then.
- Balloon flower rests on 2 buds per color and is not seen in the same study's open petals.
- Lotus: other genes' reads are mixed into ANS. Its own ANS gene is about 9 times lower in white.
- For *R. dauricum* only the abstract of the disagreeing paper was read (10.1016/j.plaphy.2024.108438).

## Run

```
python3 scripts/pack_counts.py unpack        # writes about 1.7 GB
python3 -I scripts/20_analyze.py main        # prints result_main.txt, about 1 minute
```

## License

Code: MIT (repository license). `video/day21.mp4`: CC BY-SA 4.0, since 8 of its photos are CC BY-SA. Each photo in
`photos/`: its own license, in `photos/credits.tsv`.
