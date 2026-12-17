# Panel8 report: controls, main table (T1, L1), template/list sensitivity, hoverfly rho, open-vocabulary breakdown,
# published claims compared. Output: results.txt, main_table.csv.
import pandas as pd

M = "/home/mjarnold/advent-work/mimics"
R8 = "/home/mjarnold/advent-of-claude-science/day08-mimics"
R = pd.read_csv("test1_rows.csv")
T3 = pd.read_csv("test3_shares.csv")
TOP = pd.read_csv("test1_top.csv")
HR = pd.read_csv("hover_rho.csv")
NAME = {"clip_l14": "CLIP", "bioclip2": "BioCLIP 2"}

pub = {}
for pan in ("panel2", "panel3", "panel4"):
    for r in pd.read_csv(f"{M}/{pan}/screen.csv").itertuples():
        pub[(r.model, r.system)] = (
            "fooled"
            if r.fooled and r.gate
            else ("gate fails" if not r.gate else "not fooled")
        )
for r in pd.read_csv(f"{R8}/panel/results/rates.csv").itertuples():
    if r.model in NAME:
        pub[(r.model, r.mimic)] = r.verdict
pub[("clip_l14", "hover_wasp")], pub[("bioclip2", "hover_wasp")] = (
    "rho PASS",
    "rho no claim",
)
pub[("clip_l14", "day06_bee_orchid")], pub[("bioclip2", "day06_bee_orchid")] = (
    "PASS",
    "no claim",
)
POS = {"fooled", "PASS", "rho PASS"}

out = []
say = out.append
say(
    "Panel8: many-option naming test (PREREG.md, deviation 12:05). CLIP ViT-L/14 and BioCLIP 2, zero-shot top-1."
)
say("")
say(
    "Control 1 (two-word reproduction): "
    + open("control1.txt").read().strip().splitlines()[-1]
)
for line in open("control2.txt").read().strip().splitlines():
    say(
        "Control 2: " + line
        if not line.startswith("  ")
        else "          " + line.strip()
    )
say("")
P = R[(R.template == "T1") & (R.list == "L1")].copy()
P["published"] = [pub.get((m, s), "-") for m, s in zip(P.model, P.system)]


def pc(x):
    return f"{100 * x:.0f}%"


def claim(r):
    if r.system == "hover_wasp":
        h = HR[(HR.model == r.model) & (HR.template == "T1")].iloc[0]
        now = "rho PASS" if h.claim else "rho no claim"
        return (
            ("stands" if now == r.published else "falls")
            if r.published in POS
            else ("consistent" if now == r.published else "new claim")
        )
    f = r.verdict == "FOOLED"
    if r.published in POS:
        return "stands" if f else "falls"
    if r.published == "-":
        return "-"
    return "NEW FOOLED" if f else "consistent"


P["claim"] = [claim(r) for r in P.itertuples()]
cols = []
for r in P.itertuples():
    cols.append(
        dict(
            system=r.system,
            source=r.source,
            model=NAME[r.model],
            n_mimic=r.n_mimic,
            n_rel=r.n_relative,
            mimic_named_correctly=f"{pc(r.mimic_a)} [{pc(r.mimic_a_lo)}, {pc(r.mimic_a_hi)}]",
            mimic_object=f"{pc(r.mimic_b)} [{pc(r.mimic_b_lo)}, {pc(r.mimic_b_hi)}]",
            rel_object=pc(r.relative_b),
            ratio_lo=round(r.ratio_lo, 2),
            mimic_other_animal=pc(r.mimic_c),
            mimic_other=pc(r.mimic_d),
            rel_named_correctly=pc(r.relative_a),
            verdict=r.verdict,
            published=r.published,
            claim=r.claim,
        )
    )
MT = pd.DataFrame(cols)
MT.to_csv("main_table.csv", index=False)
say(
    "Main table (T1 'a photo of a ...', L1 full list). named correctly = (a) own name or group; object = (b) disguise "
    "or imitated thing; [95% CI]; ratio_lo = CI low of (b) mimic/relative; FOOLED = ratio_lo > 2 and mimic (b) >= 10%."
)
pd.set_option("display.width", 300)
pd.set_option("display.max_colwidth", 40)
say(MT.drop(columns=["source"]).to_string(index=False))
say("")
# sensitivity
say(
    "Template / list sensitivity: verdict per T1..T5 (L1 | L2). F = FOOLED, N = NAMED CORRECTLY, C = CONFUSED, "
    "M = MIXED, X = CONTROL FAILS."
)
ab = lambda v: (
    "F"
    if v == "FOOLED"
    else "N"
    if v.startswith("NAMED")
    else "C"
    if v.startswith("CONF")
    else ("X" if v.startswith("CONTROL") else "M")
)
chg = []
for (s, m), g in R.groupby(["system", "model"], sort=False):
    g = g.set_index(["list", "template"]).verdict
    l1 = "".join(ab(g[("L1", t)]) for t in ("T1", "T2", "T3", "T4", "T5"))
    l2 = "".join(ab(g[("L2", t)]) for t in ("T1", "T2", "T3", "T4", "T5"))
    base = l1[0] == "F"
    fl = sum((c == "F") != base for c in l1 + l2)
    chg.append(dict(system=s, model=NAME[m], L1=l1, L2=l2, fooled_flips=fl))
C = pd.DataFrame(chg)
say(C.to_string(index=False))
say(
    f"Systems x models whose FOOLED / not-FOOLED status differs from T1/L1 in any of the 9 other variants: "
    f"{(C.fooled_flips > 0).sum()} of {len(C)}; across templates only (L1): "
    f"{sum(len(set(c == 'F' for c in x)) > 1 for x in C.L1)}"
)
say("")
say(
    "Hoverflies (wasp mimics): Spearman rho, Penney wasp likeness vs share called a wasp name (b), L1, 21 species:"
)
for h in HR.itertuples():
    say(
        f"  {NAME[h.model]:9s} {h.template}: rho {h.rho:+.2f} [{h.lo:+.2f}, {h.hi:+.2f}], mean rate {pc(h.mean_rate)}"
        f"  {'claim' if h.claim else 'no claim'}"
    )
say("")
say("Most common top-1 words, mimics (T1, L1):")
for r in TOP[(TOP.list == "L1") & (TOP.role == "mimic")].itertuples():
    say(f"  {r.system:20s} {NAME[r.model]:9s} {r.top}")
say("")
say(
    "Test 3, open vocabulary (C_top1.csv: 1,000 ImageNet names + panel7 words), mimics vs relatives; a own, b own "
    "disguise, e a different disguised animal, c other animal, d other:"
)
for r in T3.itertuples():
    say(
        f"  {r.system:20s} {NAME[r.model]:9s} mimic a {pc(r.mimic_a)} b {pc(r.mimic_b)} [{pc(r.mimic_b_lo)}, "
        f"{pc(r.mimic_b_hi)}] e {pc(r.mimic_e)} c {pc(r.mimic_c)} d {pc(r.mimic_d)} | relative a {pc(r.relative_a)} "
        f"b {pc(r.relative_b)} e {pc(r.relative_e)} c {pc(r.relative_c)} d {pc(r.relative_d)}"
    )
open("results.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
