"""Print the RESULTS numbers from results/results.json plus per-form counts and showable-license counts.
Usage: python3 scripts/report.py data/manifest.csv results/results.json"""

import collections
import csv
import json
import sys

man = list(csv.DictReader(open(sys.argv[1])))
R = json.load(open(sys.argv[2]))
SHOW = {"4", "5", "9", "10", "11", "12"}
print(
    "verdict",
    R["verdict"],
    "controls_ok",
    R["controls_ok"],
    "groups",
    R["groups_total"],
    "near-dups",
    R["near_dups"],
    "cross-owner",
    R["cross_owner_dups"],
)
f = lambda x: f"{x:.2f}"


def show(name, v):
    if v.get("untestable"):
        print(f"{name}: untestable, classes {v['classes']}")
        return
    print(
        f"{name}: n {v['n']}, groups {v['groups']}, classes {len(v['classes'])}, chance {f(v['chance'])}"
    )
    for m in ("orchidclip", "bioclip2", "hist_global", "hist_grid"):
        x = v[m]
        s = f"  {m:12s} BA {f(x['ba'])} [{f(x['ci'][0])}, {f(x['ci'][1])}]"
        if "delta_vs_hist" in x:
            s += f"  Δhist {x['delta_vs_hist']:+.2f} [{x['delta_ci'][0]:+.2f}, {x['delta_ci'][1]:+.2f}]  Δgrid {x['delta_vs_grid']:+.2f} [{x['delta_grid_ci'][0]:+.2f}, {x['delta_grid_ci'][1]:+.2f}]"
            s += f"  photo-split {f(x['photo_split_ba'])}"
            if "shuffled_mean" in x:
                s += f"  shuf {f(x['shuffled_mean'])}/q95 {f(x['shuffled_q95'])}"
            s += f"  pass {x['pass']} cleanfail {x['clean_fail']}"
        print(s)
    pc = v["orchidclip"]["per_class"]
    ph = v["hist_global"]["per_class"]
    print(
        "  per-class recall orchidclip/hist:",
        ", ".join(f"{k} {pc[k]:.2f}/{ph[k]:.2f}" for k in v["classes"]),
    )


for a, v in R["axes"].items():
    show(a, v)
for k in R:
    if k.startswith(("planted", "petal_within", "intermedia_forms")):
        show(k, R[k])
print("confusion lipcolor (orchidclip, repeat 0):")
for k, c in R["axes"]["lipcolor"].get("orchidclip", {}).get("confusion", {}).items():
    print("  ", k, dict(sorted(c.items(), key=lambda t: -t[1])[:4]))
for ax in ("lipcolor", "petal", "lippattern"):
    c, s = collections.Counter(), collections.Counter()
    for m in man:
        if m["species"] == "purpurata" and m[ax] and "|" not in m[ax]:
            c[m[ax]] += 1
            s[m[ax]] += m["license"] in SHOW
    print(
        ax,
        "downloaded/showable:",
        ", ".join(f"{k} {c[k]}/{s[k]}" for k, _ in c.most_common()),
    )
