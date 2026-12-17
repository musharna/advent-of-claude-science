# Render results.txt from control.txt, A_summary.csv, B_reverse.csv, C_shares.csv, C_labels.csv (numbers not typed by hand).
import pandas as pd

A = pd.read_csv("A_summary.csv")
B = pd.read_csv("B_reverse.csv")
C = pd.read_csv("C_shares.csv")
L = pd.read_csv("C_labels.csv")
o = [
    "Panel7: word choice, reverse, open vocabulary (PREREG.md). CLIP ViT-L/14 and BioCLIP 2, zero-shot.",
    "",
]
o += [
    "Positive control: "
    + open("control.txt").read().strip().splitlines()[-1].split("POSITIVE CONTROL ")[1]
    + " (original words reproduce panel2/3/4 screen.csv rates, gate, fooled and CI low ends exactly, and panel6 seaweed rates; control.txt)",
    "",
]
o.append(
    "A. Word sensitivity: share of combinations (disguise synonym x truth level) whose verdict equals the published one; robust = >= 75%."
)
P = A[A.design == "panel"]
for tag, g in P.groupby("model", sort=False):
    o.append(
        f"  {tag}: robust {g.robust.sum()} of {len(g)} system verdicts; published 'fooled' robust {g[g.published == 'fooled'].robust.sum()} of {(g.published == 'fooled').sum()}"
    )
o.append(
    "  Published 'fooled' verdicts (system: share holding, n combinations, verdict counts):"
)
for r in P[P.published == "fooled"].itertuples():
    o.append(
        f"    {r.model:8s} {r.system:18s} {r.holds_share:.2f} of {r.n}  ({r.verdict_counts})"
    )
o.append("  Other verdicts that are NOT robust:")
for r in P[(P.published != "fooled") & ~P.robust].itertuples():
    o.append(
        f"    {r.model:8s} {r.system:18s} published {r.published}: {r.holds_share:.2f} of {r.n}  ({r.verdict_counts})"
    )
V = A[A.design == "verified targets"]
o.append(
    "  Dropping systems with the 15 verified dropping photos as targets: "
    + "; ".join(f"{r.model} {r.system} {r.holds_share:.2f}" for r in V.itertuples())
)
o.append("")
o.append(
    "B. Reverse: object photos called the mimicking animal (vs own object word), focal vs other-family objects; works = ratio CI low > 2."
)
for kind, g in B.groupby("kind", sort=False):
    w = g[g.works]
    o.append(
        f"  {kind} names: works in {len(w)} of {len(g)} (system x model): "
        + "; ".join(
            f"{r.model} {r.system} ({r.object} called '{r.animal_names}' {r.focal_rate:.0%} [{r.focal_lo:.0%}, {r.focal_hi:.0%}] vs {r.base_rate:.0%}, ratio {r.ratio:.1f}, CI low {r.lo_ratio:.2f})"
            for r in w.itertuples()
        )
    )
o.append("")
o.append(
    "C. Open vocabulary (1,000 ImageNet names + panel words), share of top-1 labels that are object/plant words [95% CI]:"
)
for tag in ("clip_l14", "bioclip2"):
    g = C[
        (C.model == tag)
        & C.measure.isin(["non-animal (object or plant)", "own disguise word"])
    ]
    for r in g[g.group.str.contains("panel3/4|objects")].itertuples():
        o.append(
            f"  {tag:8s} {r.group[:28]:28s} {r.measure:28s} {r.share:.1%} [{r.lo:.1%}, {r.hi:.1%}] n={r.n}"
        )
o.append("  Most common top-1 labels, disguised animals (panel3/4 animal systems):")
for tag in ("clip_l14", "bioclip2"):
    g = L[(L.model == tag) & L.group.str.startswith("disguised, masquerade")].head(8)
    o.append(f"    {tag}: " + "; ".join(f"{r.label} {r.n}" for r in g.itertuples()))
    g = L[
        (L.model == tag)
        & L.group.str.startswith("disguised, masquerade")
        & (L.category != "animal")
    ]
    o.append(
        f"    {tag} non-animal labels among top 15: "
        + ("; ".join(f"{r.label} {r.n}" for r in g.itertuples()) or "none")
    )
T1 = pd.read_csv("C_top1.csv"); PL = {"stone_plant", "nettle_mimic", "bee_orchid"}
m = (T1.role == "mimic") & T1.panel.isin(["panel3", "panel4"]) & ~T1.system.isin(PL)
for tag in ("clip_l14", "bioclip2"):
    na = T1[m & T1[f"cat_{tag}"].isin(["object", "plant"])][f"top_{tag}"].value_counts().head(10)
    o.append(f"    {tag} most common object/plant labels on disguised animals: " + "; ".join(f"{k} {n}" for k, n in na.items()))
o += ["", "Notes (unplanned, after scoring):",
      "  - Visual check, 16 of the 27 'underwater rocks' photos CLIP calls stonefish/scorpionfish: at least 3 show real fish (angelfish, whale shark,",
      "    pufferfish) and others a lobster, a crab or shells. The rock_fish reverse pass is target contamination (Openverse photos unverified), not reverse mimicry.",
      "  - Visual check, 20 of the 42 dead-leaf photos BioCLIP 2 calls 'mantis': 1 is a dead-leaf mantis, 1 a butterfly, 2 unrelated objects; most are single",
      "    hanging or curled dead leaves. The leaf_mantis reverse pass looks mostly real.",
      "  - Test C tags coral words (coral, sea fan, gorgonian, soft coral) as animal, so pygmy seahorses labeled 'soft coral' or 'sea fan' are not in the",
      "    object/plant share; the 'own disguise word' share counts them."]
open("results.txt", "w").write("\n".join(o) + "\n")
print("\n".join(o))
