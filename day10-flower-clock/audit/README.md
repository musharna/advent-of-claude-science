# Audit: day10-flower-clock (2026-12-16)

**Claims as posted**
1. C (headline): Linnaeus's opening hour ranks species' early edge E (10th pct of photo-minus-neighbors hour), Spearman .68 [.33, .85], 26 species, "clock holds".
2. B: open-window midpoint vs mean shift, .64 [.05, .90], 15 species, "holds, narrowly"; replicated on C's fresh photos, .61 [.13, .87].
3. Early (3-5 am) openers' edges come 0.9-2.6 h before nearby flowers'; the 10 am openers' come 0.8-1.1 h after.

**Alternatives considered**
- Season/latitude: summer bloomers at high latitude have earlier sunrises, so the lower tail of d stretches with no change in the flower. E is compared to one *pooled* null, not to each species' own place and month.
- Clade: the early openers are 16 Cichorieae (dandelion-type) composites, the late ones mostly other families. A two-group split could carry the rho with no hour-level order.
- Closing, not opening: composites that close by noon get no afternoon "Flowers" photos, so the whole distribution shifts early. Opening and closing times are correlated in the table.
- Circularity: *Tragopogon pratensis* is both the gating control and the 3 am point of the main test. Also, "B and C were designed after seeing earlier results".

**Tests** (scripts and JSON in `day10-flower-clock/`, CPU, heavy-run 4G)
- Positive control: rerunning `analyze_c.py` unchanged gives rho .6786 [.328, .852], an exact match. My separate reimplementation gives .675 [.334, .850].
- Season: species' median sunrise vs opening hour, rho .03; vs E, .09. A species-matched null (leave-one-out over each species' own neighbors) gives an own-null edge vs opening of −.25. E minus own-null edge vs opening: **.71 [.39, .84]**, up from .68.
- Closing: over the 16 two-time species, partial rho(open, E | close) = .60 and partial rho(close, E | open) = −.01. E − mean still tracks opening (.48). The edge follows opening, not closing.
- Clade: a composite/other indicator alone vs E gives .65, almost the full .68. Within Cichorieae (n=16): .39 [−.21, .79]. Within the rest (n=10): .44 [−.37, .89]. Permuting opening hours within clade gives a null mean of .36 and p = .007 for the observed .67. Dropping *Tragopogon* gives .65.
- B on C photos, by clade: within composites .33, within others .12 (n=8 each), against .61 pooled.
- Claim 3 against each species' own null: 3-5 am openers have 5 of 8 at −1.2 to −2.9 h (*Convolvulus* −0.7, dandelion −0.25, *Leontodon* −0.17); 10 am openers +0.9 to +1.1 h (*M. nodiflorum*, 10.5 am, +0.1).

**Verdicts**
- Claim 1: **HOLDS.** The species-matched null doesn't weaken it (.71), E follows opening rather than closing, and the within-clade order adds to the clade split (p = .007). Caveat: about half of the rho is composites vs. other families, and neither within-clade rho has a CI excluding 0 on its own.
- Claim 2: **WEAKENED.** The midpoint correlation is mostly the composite/other split (within-group .33 and .12). The posted "narrowly" is fair, but it is a two-group contrast, not an hour-level order.
- Claim 3: **HOLDS** in substance. The 10 am side reproduces against own-place nulls. On the early side it's 5 of 8, not 6, at 1.2-2.9 h.
- Untested: whether the order holds within Cichorieae at adequate power. That needs about 30+ composite species from the table or from later flower-clock lists (new iNat fetch, CPU, about 1 day at 1 request/s).
