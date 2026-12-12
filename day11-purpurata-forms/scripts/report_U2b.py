"""Print RESULTS_U2b numbers from results/results_U2b.json (+ U2 counts from results/results.json for the change per class).
Usage: python3 scripts/report_U2b.py results/results_U2b.json results/results.json"""

import json
import sys

R, U = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
U2C = dict(
    U["counts"], icolor=U["counts"]["intermedia"], ipattern=U["counts"]["intermedia"]
)  # U2: one 6-form intermedia task
print(
    {
        k: R[k]
        for k in (
            "verdict_purpurata",
            "controls_ok_purpurata",
            "verdict_intermedia",
            "controls_ok_intermedia",
            "n",
            "near_dups",
            "cross_owner_dups",
            "groups_G1",
            "groups_G2",
            "merges_G2",
            "largest_G2_group",
            "photos_base",
            "photos_capped",
            "groups_G2_cos095",
            "largest_G2_cos095",
            "merges_G2_cos095",
        )
    }
)
f = lambda x: f"{x:.2f}"


def show(name, v, counts_g1=None, u2c=None):
    if v.get("untestable"):
        print(
            f"{name}: UNTESTABLE classes {v['classes']} dropped(dominance) {v.get('dropped_dominance')}"
        )
    else:
        print(
            f"{name}: n {v['n']} groups {v['groups']} classes {len(v['classes'])} chance {f(v['chance'])} dropped(dominance) {v.get('dropped_dominance')}"
        )
        for m in ("orchidclip", "bioclip2", "hist_global", "hist_grid"):
            x = v[m]
            s = f"  {m:11s} BA {f(x['ba'])} [{f(x['ci'][0])}, {f(x['ci'][1])}]"
            if "delta_vs_hist" in x:
                s += f" Δhist {x['delta_vs_hist']:+.2f} [{x['delta_ci'][0]:+.2f}, {x['delta_ci'][1]:+.2f}] Δgrid {x['delta_vs_grid']:+.2f} [{x['delta_grid_ci'][0]:+.2f}, {x['delta_grid_ci'][1]:+.2f}] photo-split {f(x['photo_split_ba'])}"
                if "shuffled_mean" in x:
                    s += f" shuf {f(x['shuffled_mean'])}/q95 {f(x['shuffled_q95'])}"
                s += f" pass {x['pass']} cleanfail {x['clean_fail']}"
            print(s)
        if "group_shuffle" in v:
            print(
                "  group-shuffle",
                {k: round(x, 3) for k, x in v["group_shuffle"].items()},
            )
        pc, ph = v["orchidclip"]["per_class"], v["hist_global"]["per_class"]
        print(
            "  recall oc/hist:",
            ", ".join(f"{k} {pc[k]:.2f}/{ph[k]:.2f}" for k in v["classes"]),
        )
        pairs = sorted(
            (
                (n, k, j)
                for k, c in v["orchidclip"]["confusion"].items()
                for j, n in c.items()
                if j != k
            ),
            reverse=True,
        )[:6]
        print(
            "  top confusions (true->pred n, repeat 0):",
            ", ".join(f"{k}->{j} {n}" for n, k, j in pairs),
        )
    if u2c is not None:
        c = v["counts"]
        print("  counts photos/photographers/plant-groups (U2 photos/groups) maxshare:")
        print(
            "   ",
            ", ".join(
                f"{k} {c[k]['n']}/{counts_g1[k]['groups']}/{c[k]['groups']} ({u2c.get(k, {}).get('n', 0)}/{u2c.get(k, {}).get('groups', 0)}) {c[k].get('max_group_share', float('nan')):.2f}"
                for k in c
            ),
        )


for ax, v in R["primary"].items():
    show(
        "PRIMARY " + ax,
        v,
        R["secondary"][ax]["photographer_groups"]["counts"],
        U2C.get(ax, {}),
    )
for k in ("planted_species", "planted_alba"):
    show(k, R[k])
for ax, d in R["secondary"].items():
    if ax == "intermedia_u2_6forms":
        show("SECONDARY intermedia U2 6 forms", d)
        continue
    for k, v in d.items():
        show(f"SECONDARY {ax} {k}", v)
