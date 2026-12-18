# Append A2/A3 counts (PREREG addendum 2026-12-16 22:05) to results.txt, rendered from A2_summary.csv, A2_stick.csv, A_summary.csv.
import pandas as pd
S = pd.read_csv("A2_summary.csv"); A = pd.read_csv("A_summary.csv"); A = A[A.design == "panel"]; st = pd.read_csv("A2_stick.csv")
o = ["", "A2/A3 rerun (unplanned, PREREG addendum 2026-12-16 22:05): one truth name per photo (A2); max over k on both sides (A3m k matched, A3f all).",
     "  A2 positive control: original level + panel word reproduces screen.csv rates in 58 of 58 rows and verdicts in 57 (clip_l14 seaweed_fish: gate CI low 2.06 under these draws, below 2 in screen.csv)."]
for tag in ("clip_l14", "bioclip2"):
    a, s = A[A.model == tag], S[S.model == tag]; f = s.published == "fooled"; fa = a.published == "fooled"
    line = f"  {tag}: published 'fooled' robust: A {a[fa].robust.sum()}/{fa.sum()}"
    for m in ("A2", "A3m", "A3f"):
        line += f", {m} {s[f][m + '_robust'].sum()}/{f.sum()} (unflagged {(s[f][m + '_holds_unflagged'] >= 0.75).sum()})"
    o.append(line + f"; all verdicts robust under A2 {s.A2_robust.sum()}/{len(s)}")
o.append("  Per published 'fooled' verdict, holds share A / A2 / A3m / A3f:")
for r in S[S.published == "fooled"].itertuples():
    h = A[(A.model == r.model) & (A.system == r.system)].holds_share.iloc[0]
    o.append(f"    {r.model:8s} {r.system:18s} {h:.2f} / {r.A2_holds:.2f} (n {r.A2_n}) / {r.A3m_holds:.2f} (n {r.A3m_n}) / {r.A3f_holds:.2f} (n {r.A3f_n})")
o.append("  Stick insects called 'twig', one name per side (A2), by truth level [95% CI] vs relatives:")
for r in st.itertuples():
    o.append(f"    {r.model:8s} {r.level:8s} {r.mimic:.0%} [{r.mimic_lo:.0%}, {r.mimic_hi:.0%}] vs relatives {r.relative:.0%}: {r.verdict}")
open("results.txt", "a").write("\n".join(o) + "\n"); print("\n".join(o))
