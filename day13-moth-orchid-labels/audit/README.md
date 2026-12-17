# Day 13 fairness audit: moth orchid labels (2026-12-16)

**Claims as posted**
- C1: 16 of 355 callable *Phalaenopsis* samples (4.5%, Wilson 95% CI 2.8-7.2%) have a mother line their label doesn't name, so labels "mostly" agree.
- C2: 13 "*aphrodite*" samples (PRJNA1185114, PRJNA1140195) carry *P. pulcherrima* chloroplasts.
- C3: 3 "*equestris*" seed samples (PRJNA288388) carry *aphrodite*-group chloroplasts.

**Alternatives considered**
- C1: samples are clustered by project, so a per-sample Wilson CI is too narrow; one big project pads the denominator; 287/355 labels are Class A, where aphrodite/amabilis/sanderiana swaps can't be seen, so "mostly match" is partly built in; NO_CLOSE_REF removes samples whose lineage is missing from the panel (undercount).
- C2: low-plastid RNA libraries where index hopping or contamination swamps the sample's own *aphrodite* plastid; a lineage missing from the panel that sits nearest *pulcherrima* (the deliciosa "mixture" of 0.17-0.36); thresholds tuned on WGS, applied to 150-430-site RNA samples; 13 libraries from one submitter (Ningxia Univ.), not 13 plants.
- C3: mapping to the *aphrodite* reference biases reads toward Class A; contamination; a sample swap or cross with a Class A seed parent.

**Tests** (scripts and output: `day13-moth-orchid-labels/`; CPU, heavy-run 4G)
- Positive control: recomputed all 549 calls from the working counts with the repo's `call.py`. 0 differ, and 16/355 with Wilson 0.028-0.072 is exact.
- Clustering: bootstrap over BioProjects gives 95% 0.0-17.7% (over submitting centers: 0.0-21.2%). PRJNA1320963 (Yale RAD-seq, all Class A labels, 0 mismatches) is 173 of the 355. Without it the rate is 16/182 = 8.8% (5.5-13.8%). Per project: 3/42 = 7.1%.
- Hidden *aphrodite* plastid in C2: share of Class A alleles at *pulcherrima* vs Class A sites is 0.05-0.19 in the 13 calls. Genuine *pulcherrima* samples give 0.03 (WGS) and 0.08-0.27 (low-depth RNA, PRJNA1255783), so there is no excess.
- Missing lineage in C2: the *deliciosa*-allele share in the calls (0.17-0.36) matches the same genuine *pulcherrima* RNA samples (0.14-0.44). It is a low-depth RNA background, not an in-between lineage.
- C3: *equestris*-allele share is 0.005-0.007 over 358-439 sites, so these samples are pure Class A. The same project's 8 floral samples match *equestris* with a 0.002-0.064 Class A share, so reference bias cannot produce this.

**Verdicts**
- C1 WEAKENED: 16/355 is exact, but the CI ignores clustering (cluster CI 0-18%). Half the denominator is one Class A RAD-seq project, so the rate is 7-9% by project or without it. "Mostly match" is partly by construction, because 287/355 labels sit in a class where the commonest swap (amabilis/aphrodite) is invisible. Settling that needs nuclear markers that split Class A.
- C2 HOLDS: the chloroplast is not *aphrodite*, and the residual reads look like those of genuine *pulcherrima* RNA samples. Caveat: 13 libraries from one lab, likely 1-2 plants.
- C3 HOLDS: pure Class A, and not explained by mapping bias. Why it happened (a cross with a Class A seed parent vs a sample swap) is UNTESTED, and the repo already says so.
