# Render results8.txt from control.txt, A8_summary.csv, A8_rates_by_level.csv, hover8.csv.
import pandas as pd
S = pd.read_csv("A8_summary.csv"); L = pd.read_csv("A8_rates_by_level.csv"); H = pd.read_csv("hover8.csv")
o = ["Day 8 word sensitivity (panel7 PREREG addendum 2026-12-16 22:16). CLIP ViT-L/14, BioCLIP 2.",
     "Positive control: " + open("control.txt").read().strip().splitlines()[-1].split("POSITIVE CONTROL ")[1]
     + " (rates.csv 36 of 36 rows, all models, and hoverfly rho/CI/species rates reproduced exactly; control.txt)", "",
     "Holds share per published verdict, A / A2 (one name per side) / A3 matched; robust >= 0.75; (unflagged in brackets):"]
for r in S.itertuples():
    o.append(f"  {r.model:8s} {r.system:14s} {r.published:9s} A {r.A_holds:.2f} ({r.A_holds_unflagged:.2f}) n {r.A_n} | A2 {r.A2_holds:.2f} ({r.A2_holds_unflagged:.2f}) n {r.A2_n} | A3m {r.A3m_holds:.2f} ({r.A3m_holds_unflagged:.2f}) n {r.A3m_n}")
for tag in ("clip_l14", "bioclip2"):
    s = S[(S.model == tag) & (S.published == "PASS")]
    o.append(f"  {tag}: published PASS robust A {s.A_robust.sum()}/{len(s)}, A2 {s.A2_robust.sum()}/{len(s)}, A3m {s.A3m_robust.sum()}/{len(s)}")
o += ["", "Mimic photos called the imitated thing, A2 (own name vs panel word), by level [95% CI] vs relatives:"]
for r in L.itertuples():
    o.append(f"  {r.model:8s} {r.system:14s} {r.level:8s} {r.mimic:.0%} [{r.mimic_lo:.0%}, {r.mimic_hi:.0%}] vs {r.relative:.0%}  {r.verdict}{'  (flagged)' if r.flagged else ''}")
o += ["", "Hoverflies, Spearman rho of Penney wasp likeness vs 'wasp' rate, 21 wasp-mimic species [95% CI]:"]
for r in H.itertuples():
    o.append(f"  {r.model:8s} {r.variant:42s} rho {r.rho:+.2f} [{r.lo:+.2f}, {r.hi:+.2f}], mimics called wasp {r.mimic_rate:.0%}, gate low {r.gate_lo:.1f}  {r.verdict}")
o += ["  (H0 here uses a fresh rng per variant; the published CI [+0.21, +0.89] used one rng across models and is reproduced in control.txt.)", "",
      "Detection/VQA models (not rerun): SAM 3, OWLv2 and Grounding DINO get only the imitated thing's name (\"ant\", \"a wasp\") and Qwen2.5-VL",
      "\"Is there a <thing> in this photo? Answer yes or no.\" No alternative name is offered, so there is no truth word to be vague; the",
      "relative-vs-target gate plays that role. Their verdicts do not have the two-word problem, but they measure 'detector fires', not",
      "'prefers the object over the animal'."]
open("results8.txt", "w").write("\n".join(o) + "\n"); print("\n".join(o))
