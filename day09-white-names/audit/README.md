# Day 9 (white names): adversarial fairness audit, 2026-12-16

Scripts and outputs: `day09-white-names/` (t1 label set, t2 reference, t3 adapter; `data/l48_counts.json` = iNat research-grade species counts in a contiguous-US bounding box, fetched today).

## Claims as posted
1. BioCLIP 2 names white hawks and sparrows less often than normal ones (pooled gap .124; hawk .78→.43, sparrow .88→.53); white hawks are most often called Hawaiian Hawk, sparrows Island Canary.
2. A same-species white reference gains +.085 on white photos at no cost to normals.
3. A general adapter trained on other species gains +.101 (FIXES) but costs normals (.809→.744).
4. Wrong answers on white animals do not lean toward white species on average (+3.7, CI −2.5 to 10.0).

## Alternatives considered
- Label set: the 1,431 "US" labels include Hawaii-only and feral cage birds (Hawaiian Hawk 0 contiguous-US records, Laysan Finch 0, Salmon-crested Cockatoo 2). 16 of 26 white-hawk errors go to labels with ≤3 contiguous-US records, and 11 of 21 white-sparrow errors to Island Canary, Zebra Finch or Laysan Finch (72, 153, 0 records), so a regional list (what a user in Ohio would use) might erase the gap and supply the fixes.
- Species-level scoring too strict: near misses (congeners) may be the whole gap -> score at genus level.
- Photo source (text-flagged "albino" observations): already controlled by the study's look-normal photos from the same source (.86, .96).
- Reference fix: cost set has only normal photos; a white reference could pull white animals of other species. Also tested only on the photo source R is built from.
- Adapter: gain could be a learned "common-species prior" that suppresses rare labels, not seeing past the coat. 4 of 5 white species fall in one fold, so for those four the "general" fix learned white from hawks only.
- Claim 4: an UNCLEAR CI (upper 10 = the LEANS WHITE bar) reported as a null.

## Tests (positive controls first, all reproduced exactly)
- Controls: D gap .124 and all per-species rates; Q gain .0846, normals .8088→.8113; I per-species white after (hawk .72, crow .83, sparrow .56, squirrel .86, robin .98 -> +.101).
- T1, label set restricted to species with ≥10 contiguous-US records (1,269 labels): gap .104 [.042, .167]; ≥200 records (976): .091 [.031, .153]; genus level, full set: .111 [.058, .164]. Hawk white .43→.52, still 29 points below normal; errors become Snowy Owl 6, Gray Hawk 4, Ferruginous 2, White-tailed Hawk 2.
- T2, reference: white deer/raccoon/chipmunk (320 photos) pulled to a reference: 0; naturally white species' normals unchanged. On a new source (Day 7 project whites of the 5 species, n 1,148): +.042 (hawk .42→.57). Over the ≥10 label set: .714→.781 (+.067), normals .812→.814.
- T3, adapter retrained (folds 0 and 4, which hold all 5 white species): over the ≥10 label set, white gain +.075 (hawk +.20, crow +.20, robin +.07, sparrow −.02, squirrel −.06) vs +.101 on the full set; normals in those folds .852→.777. Not bootstrapped; point estimate is below the .10 FIXES bar.

## Verdicts
1. HOLDS: the gap survives a regional label set (.09-.10, CI > 0) and genus scoring (.11). The "Hawaiian Hawk / Island Canary" detail is a label-set artifact; the regional-list errors are still pale look-alikes.
2. HOLDS: no cost even on white animals of other species; gain is smaller on a new photo source (+.042) and over a regional list (+.067), consistent with the posted "just under the bar".
3. WEAKENED: "FIXES" (+.101) rests on labels a regional list removes; gain drops to +.075 (below the bar) and comes from 2 of 5 species, with the same normal-photo cost.
4. WEAKENED: wording. The plan's verdict was UNCLEAR, not NO LEAN; the CI reaches the LEANS WHITE bar and the tail test leans white (+17 [7, 27]). Should read "unclear on average".
