# Label check for Day 21 (white vs colored flowers, public RNA-seq)

Goal: for each study on your list, decide from the PAPER or project text whether the white samples are really white, the
colored samples are really colored by anthocyanin, and the pair is fair. Expression is analyzed later by someone else.
Stay blind: do not open any expression result (pilot_results.txt, bg_results.txt, stage_results.txt, swap_results.txt,
hits/) and do not use which gene went up or down in a paper to judge a label.

For each line of your todo file (project, species) read `../dossier/<project>.txt` (project text, every sample with attributes, runs,
papers that name the accession). Then find the paper: linked papers, Europe PMC full text, WebSearch by species + "white" + title words.
Confirm by accession, or by matching sample names plus lab. Say which.

Write one row per study to `part<N>.tsv` (tab-separated, header line, no tabs or line breaks inside cells):

| column | content |
|---|---|
| project, species | as given |
| grade | OK, WEAK, UNVERIFIED or BAD (rules below) |
| paper | DOI, and how matched (accession / sample names + lab / none found) |
| white_is | exact words the source uses for the white flower's color; add pigment measurement if given |
| colored_is | exact words for the colored flower; pigment type and measurement if given |
| pigment_evidence | measured anthocyanin / color only / none |
| related | sport_or_mutant, sibling (segregating family), natural_morph, cultivars, species_differ |
| tissue | petal, sepal, bract, whole flower ... same in both? |
| stage_rule | the chosen stage by the rule below, in the source's words, and which stages existed |
| white_runs | comma-separated run accessions for the chosen stage |
| colored_runs | same |
| replicates | biological (different plants or pools) / technical / unclear, with the words that show it |
| problem | anything that would make the comparison unfair, else "none" |

Stage rule: take the last stage BEFORE the flower opens (colored bud) that has at least 2 biological samples of both colors.
If no pre-opening stage exists, take the earliest open stage. If stages are not stated, write "not stated".
Color rule: if there are several colored groups, take the one most closely related to the white one (its sport, sibling or own population);
if they are equally related, take the most strongly anthocyanin-colored one the source names. Do not pool colors.
Run accessions must come from the dossier. Check that each accession you write appears there with that label.

Grades
- OK: a paper or explicit project text confirms both colors, the colored one is anthocyanin (measured, or a red/pink/purple/blue flower in a
  family without betalains), same tissue and stage, at least 2 biological samples each.
- WEAK: colors confirmed, but the white one still has clear anthocyanin, or stage or replicate type is doubtful.
- UNVERIFIED: color rests on sample names alone.
- BAD: labels contradict the source, white is not white (fades, cream with blush at that stage), the colored pigment is not anthocyanin,
  different tissue or stage, or fewer than 2 biological samples.
