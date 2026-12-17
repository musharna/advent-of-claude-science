# Render results6.txt from control.txt, A6_summary.csv, A6_combos.csv.
import pandas as pd
S = pd.read_csv("A6_summary.csv"); R = pd.read_csv("A6_combos.csv")
o = ["Day 6 bee orchids word sensitivity (panel7 PREREG addendum 2026-12-16 23:08, deviation 23:11). Held-out set, 640 Ophrys vs 298 other orchids.",
     "Positive control: " + open("control.txt").read().split("POSITIVE CONTROL ")[1].splitlines()[0]
     + " (published other_models.txt lines for all 5 models reproduced exactly; control.txt)", "",
     "Holds share of the published verdict (CLIP PASS, BioCLIP 2 no claim); robust >= 0.75; (unflagged):"]
for r in S.itertuples():
    o.append(f"  {r.model:8s} published {r.published:8s} A {r.A_holds:.2f} ({r.A_holds_unflagged:.2f}) n {r.A_n} | A2 {r.A2_holds:.2f} ({r.A2_holds_unflagged:.2f}) n {r.A2_n}"
             f" | A3m {r.A3m_holds:.2f} ({r.A3m_holds_unflagged:.2f}) n {r.A3m_n} | A0 published insect set {r.A0_holds:.2f} ({r.A0_holds_unflagged:.2f}) n {r.A0_n}")
o += ["", "Ophrys vs other orchids called the insect word, one name per side (A2), by truth level [95% CI]; ratio CI low:"]
for r in R[R["mode"].isin(["A2"])].itertuples():
    o.append(f"  {r.model:8s} {r.word:6s} vs {r.level:8s} {r.ophrys:6.1%} [{r.ophrys_lo:.1%}, {r.ophrys_hi:.1%}] vs {r.control:5.1%}  low {r.lo_ratio:.2f}  {r.verdict}{'  (flagged)' if r.flagged else ''}")
o += ["", "Not rerun: SAM 3 (\"insect\", \"bee\"), OWLv2 and Grounding DINO (\"an insect\") and Qwen2.5-VL (\"Is there an insect in this photo?\") get only",
      "the insect word, no alternative, so they have no truth word to vary; they measure whether a detector fires on the lip, not whether",
      "'insect' beats 'orchid'. Image-only AUC and the pollinator test use no words."]
open("results6.txt", "w").write("\n".join(o) + "\n"); print("\n".join(o[:8]))
