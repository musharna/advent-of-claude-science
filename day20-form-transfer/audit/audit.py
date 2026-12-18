"""Day 20 adversarial audit: positive control, fair color baseline, owner overlap, form specificity, extra checks.
Reuses the scorer's own setup (exec of transfer/score_transfer.py up to the unit loop), like nearest_form_posthoc.py.
Usage (cwd = purpurata-forms): python audit.py FG_FEATS.npz OUT.json"""

import collections
import json
import signal
import sys

FG, OUT = sys.argv[1], sys.argv[2]
sys.argv = [
    "x",
    "transfer/data/emb_transfer.npz",
    "transfer/data/manifest.csv",
    "x.json",
    "real",
]
src = open("transfer/score_transfer.py").read()
exec(src[src.index("import collections") : src.index("\nR = {")])
signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(45 * 60)
NB, NP = 1000, 100
REF = json.load(open("transfer/results/transfer_real.json"))
TESTED = [
    "alba",
    "coerulea",
    "rubra",
    "striata",
    "semialba",
    "flammea",
    "suave",
    "vinicolor",
]
OUTR = {}

# ---------- 0. positive control: reproduce published A exactly
for fm in TESTED:
    us = REF["forms"][fm]["species"]
    for f in ("orchidclip", "hist_global"):
        a = form_auc(XT[f] @ D[f][0][fm], fm, us)
        assert abs(a - REF["forms"][fm][f]["A"]) < 1e-9, (fm, f, a)
print("positive control: published A reproduced for", TESTED, flush=True)

# ---------- fair color features on the same rows
Z = np.load(FG)
assert list(Z["te_id"]) == [t["id"] for t in T]
nU = len(man)
FULL = {}
for name, fn in (
    ("fg_raw", lambda a: l2(a[:, :578].astype(np.float64))),
    ("fg_sqrt", lambda a: l2(np.sqrt(a[:, :578].astype(np.float64)))),
):
    Xtr = np.full((nU, 578), np.nan)
    Xtr[Z["tr_i"]] = fn(Z["tr"])
    FULL[name] = Xtr
    XT[name] = fn(Z["te"])
mu, sd = Z["tr"][:, 578:].mean(0), Z["tr"][:, 578:].std(0) + 1e-9
Xtr = np.full((nU, 8), np.nan)
Xtr[Z["tr_i"]] = (Z["tr"][:, 578:] - mu) / sd
FULL["fg_scal"] = Xtr
XT["fg_scal"] = (Z["te"][:, 578:] - mu) / sd
for f in ("orchidclip", "hist_global", "bioclip2"):
    FULL[f] = l2(E[f].astype(np.float64))
COLORS = ("hist_global", "fg_raw", "fg_sqrt", "fg_scal")
own_tr = np.array([m["owner"] for m in man])


def dirs(f, y=None, keep=None):
    """Same rule as score_transfer.directions; keep = optional bool mask over U2b rows (drops rows)."""
    X = FULL[f]
    kp = np.ones(nU, bool) if keep is None else keep
    allr = ALL[kp[ALL]]
    m = gb(X, allr)
    out = {}
    for fm, (ax, c) in MAP.items():
        sel = kp[IDX[ax]]
        yy = (YTR[ax] if y is None else y[ax])[sel]
        rows = IDX[ax][sel][yy == c]
        out[fm] = l2(gb(X, rows) - m) if len(rows) else None
    return out, m


for f in ("orchidclip", "hist_global"):  # dirs() == scorer directions()
    d0 = dirs(f)[0]
    assert all(np.allclose(d0[k], D[f][0][k]) for k in TESTED)


def units_for(fm, keep):
    """Prereg unit rule on a kept subset: >=5 form photos from >=2 owners and >=10 negatives."""
    us = []
    for s in np.unique(sp):
        p = np.where(keep & (sp == s) & (form == fm))[0]
        n = np.where(keep & (sp == s) & neg_all)[0]
        if len(p) >= 5 and len(np.unique(owner[p])) >= 2 and len(n) >= 10:
            us.append((s, p, n))
    return us


def A_of(sc, us):
    return float(np.mean([auc(sc[p], sc[n]) for s, p, n in us])) if us else float("nan")


def boot_delta(scs, us, seed=1):
    """owner-cluster bootstrap within units (as the scorer); returns dict feat -> array of A."""
    rng = np.random.default_rng(seed)
    out = {f: [] for f in scs}
    for _ in range(NB):
        draws = []
        for s, p, n in us:
            dd = []
            for idxs in (p, n):
                ow = owner[idxs]
                uo = np.unique(ow)
                dd.append(
                    np.concatenate([idxs[ow == o] for o in rng.choice(uo, len(uo))])
                )
            draws.append(dd)
        for f, sc in scs.items():
            out[f].append(np.mean([auc(sc[a], sc[b]) for a, b in draws]))
    return {f: np.array(v) for f, v in out.items()}


def perm_q(f, us, fm, keep=None, n=NP, seed=2):
    rng = np.random.default_rng(seed)
    v = []
    for _ in range(n):
        y = {ax: rng.permutation(YTR[ax]) for ax in YTR}
        v.append(A_of(XT[f] @ dirs(f, y, keep)[0][fm], us))
    return np.array(v)


ALLKEEP = np.ones(len(T), bool)
UN = {fm: units_for(fm, ALLKEEP) for fm in TESTED}
for fm in TESTED:
    assert [s for s, _, _ in UN[fm]] == REF["forms"][fm]["species"], fm
DIR = {f: dirs(f)[0] for f in FULL}

# ---------- 1. fair color baseline
R1 = {}
for fm in TESTED:
    us = UN[fm]
    scs = {f: XT[f] @ DIR[f][fm] for f in ("orchidclip",) + COLORS}
    B = boot_delta(scs, us)
    o = {f: round(A_of(scs[f], us), 3) for f in scs}
    for f in COLORS:
        d = B["orchidclip"] - B[f]
        o["delta_" + f] = [
            round(o["orchidclip"] - o[f], 3),
            round(float(np.percentile(d, 2.5)), 3),
            round(float(np.percentile(d, 97.5)), 3),
        ]
    R1[fm] = o
    print("1 fair color", fm, o, flush=True)
OUTR["1_fair_color"] = R1

# ---------- 2. owner overlap
tr_owners = set(own_tr[ALL])
te_owners = set(owner)
shared_te = np.isin(owner, list(tr_owners))
R2 = {
    "test_photos_from_training_owners": int(shared_te.sum()),
    "n_test": len(T),
    "by_form": {
        fm: [int((shared_te & (form == fm)).sum()), int((form == fm).sum())]
        for fm in TESTED + ["plain", "tipo"]
    },
    "training_rows_from_test_owners": int(np.isin(own_tr[ALL], list(te_owners)).sum()),
    "n_train": len(ALL),
}
keepA = ~shared_te
keepB = ~np.isin(
    own_tr, list(te_owners)
)  # training rows whose owner never posted a test photo
for fm in ["alba", "coerulea", "rubra", "striata", "semialba"]:
    usA = units_for(fm, keepA)
    o = {}
    if usA:
        for f in ("orchidclip", "fg_raw", "hist_global"):
            o["A_" + f] = round(A_of(XT[f] @ DIR[f][fm], usA), 3)
        pq = perm_q("orchidclip", usA, fm)
        o.update(
            n_units=len(usA),
            n_pos=int(sum(len(p) for _, p, _ in usA)),
            perm_mean=round(float(pq.mean()), 3),
            perm_q95=round(float(np.percentile(pq, 95)), 3),
        )
    R2[fm + "_drop_shared_test"] = o
    dB = dirs("orchidclip", keep=keepB)[0][fm]
    pqB = perm_q("orchidclip", UN[fm], fm, keep=keepB)
    R2[fm + "_relearn_without_test_owners"] = dict(
        A=round(A_of(XT["orchidclip"] @ dB, UN[fm]), 3),
        perm_mean=round(float(pqB.mean()), 3),
        perm_q95=round(float(np.percentile(pqB, 95)), 3),
        A_fg_raw=round(
            A_of(XT["fg_raw"] @ dirs("fg_raw", keep=keepB)[0][fm], UN[fm]), 3
        ),
        n_train_class=int(
            sum((keepB[IDX[MAP[fm][0]]]) & (YTR[MAP[fm][0]] == MAP[fm][1]))
        ),
    )
    # within-owner AUC: only pairs (form photo, negative) posted by the same owner, same species
    for f in ("orchidclip", "fg_raw"):
        sc = XT[f] @ DIR[f][fm]
        num = den = 0.0
        per = []
        for s, p, n in UN[fm]:
            for o_ in np.intersect1d(owner[p], owner[n]):
                a, b = sc[p[owner[p] == o_]], sc[n[owner[n] == o_]]
                w = len(a) * len(b)
                num += auc(a, b) * w
                den += w
                per.append(auc(a, b))
        R2.setdefault(fm + "_within_owner", {})[f] = dict(
            pairwise_auc=round(num / den, 3) if den else None,
            n_owner_units=len(per),
            owner_unit_mean=round(float(np.mean(per)), 3) if per else None,
        )
    # same with the shuffled-label direction mean (the "show photo" bar) within owner
    rng = np.random.default_rng(5)
    vals = []
    for _ in range(50):
        y = {ax: rng.permutation(YTR[ax]) for ax in YTR}
        sc = XT["orchidclip"] @ dirs("orchidclip", y)[0][fm]
        num = den = 0.0
        for s, p, n in UN[fm]:
            for o_ in np.intersect1d(owner[p], owner[n]):
                a, b = sc[p[owner[p] == o_]], sc[n[owner[n] == o_]]
                num += auc(a, b) * len(a) * len(b)
                den += len(a) * len(b)
        vals.append(num / den if den else np.nan)
    R2[fm + "_within_owner"]["shuffled_mean"] = round(float(np.nanmean(vals)), 3)
    R2[fm + "_within_owner"]["shuffled_q95"] = round(
        float(np.nanpercentile(vals, 95)), 3
    )
    print(
        "2",
        fm,
        R2[fm + "_drop_shared_test"],
        R2[fm + "_relearn_without_test_owners"],
        R2[fm + "_within_owner"],
        flush=True,
    )
OUTR["2_owner"] = R2

# ---------- 3. specificity
X = FULL["orchidclip"]
mO = dirs("orchidclip")[1]
gen_lab = l2(
    gb(X, IDX["lipcolor"]) - mO
)  # "any lip-color-named purpurata photo" vs all
rng = np.random.default_rng(7)
shuf = collections.defaultdict(list)
for _ in range(NP):
    y = {ax: rng.permutation(YTR[ax]) for ax in YTR}
    dd = dirs("orchidclip", y)[0]
    for fm in TESTED:
        shuf[fm].append(dd[fm])
shuf_mean = {fm: l2(np.mean(shuf[fm], 0)) for fm in TESTED}
R3 = {"cross_form_A": {}, "form_vs_other_forms": {}}
gen_shift = l2(D["orchidclip"][1] - XT["orchidclip"][neg_all].mean(0))
for fm in TESTED[:5]:
    row = {
        g: round(A_of(XT["orchidclip"] @ DIR["orchidclip"][g], UN[fm]), 3)
        for g in TESTED
    }
    row["GEN_any_lipcolor_named"] = round(A_of(XT["orchidclip"] @ gen_lab, UN[fm]), 3)
    row["GEN_shift_published"] = round(A_of(XT["orchidclip"] @ gen_shift, UN[fm]), 3)
    row["GEN_shuffle_mean_dir"] = round(
        A_of(XT["orchidclip"] @ shuf_mean[fm], UN[fm]), 3
    )
    row["cos(w_f, shuffle_mean)"] = round(
        float(DIR["orchidclip"][fm] @ shuf_mean[fm]), 3
    )
    wres = l2(
        DIR["orchidclip"][fm] - (DIR["orchidclip"][fm] @ shuf_mean[fm]) * shuf_mean[fm]
    )
    row["w_f_residual_on_shuffle_mean"] = round(
        A_of(XT["orchidclip"] @ wres, UN[fm]), 3
    )
    R3["cross_form_A"][fm] = row
    print("3 cross", fm, row, flush=True)
# form f vs photos of the SAME species named another tested form (both are named-form posts)
OTH = [g for g in TESTED]
for fm in ["alba", "coerulea", "rubra", "striata", "semialba"]:
    for excl in (
        [],
        ["semialba"] if fm == "alba" else ["alba"] if fm == "semialba" else [],
    ):
        us = []
        for s in np.unique(sp):
            p = np.where((sp == s) & (form == fm))[0]
            n = np.where(
                (sp == s) & np.isin(form, [g for g in OTH if g != fm and g not in excl])
            )[0]
            if len(p) >= 5 and len(np.unique(owner[p])) >= 2 and len(n) >= 5:
                us.append((s, p, n))
        if not us:
            continue
        o = {
            f: round(A_of(XT[f] @ DIR[f][fm], us), 3)
            for f in ("orchidclip", "fg_raw", "fg_sqrt", "hist_global")
        }
        pq = np.array(
            [
                A_of(XT["orchidclip"] @ d[fm], us)
                for d in [{fm: v[i] for fm, v in shuf.items()} for i in range(NP)]
            ]
        )
        o.update(
            n_units=len(us),
            perm_mean=round(float(pq.mean()), 3),
            perm_q95=round(float(np.percentile(pq, 95)), 3),
            A_gen_any_named=round(A_of(XT["orchidclip"] @ gen_lab, us), 3),
        )
        B = boot_delta(
            {
                "orchidclip": XT["orchidclip"] @ DIR["orchidclip"][fm],
                "fg_raw": XT["fg_raw"] @ DIR["fg_raw"][fm],
            },
            us,
            seed=3,
        )
        o["ci_orchidclip"] = [
            round(float(np.percentile(B["orchidclip"], q)), 3) for q in (2.5, 97.5)
        ]
        d = B["orchidclip"] - B["fg_raw"]
        o["delta_fg_raw_ci"] = [
            round(float(np.percentile(d, q)), 3) for q in (2.5, 97.5)
        ]
        R3["form_vs_other_forms"][fm + ("_excl_" + excl[0] if excl else "")] = o
        print("3 vs-other", fm, excl, o, flush=True)
OUTR["3_specificity"] = R3

# ---------- 5. extras
R5 = {}
# permutation p for the published comparison (200 perms like the scorer, seed 2 -> same draws as the scorer's loop? no: report our own)
for fm in ("alba", "coerulea", "rubra", "striata"):
    pq = perm_q("orchidclip", UN[fm], fm, n=200, seed=11)
    a = REF["forms"][fm]["orchidclip"]["A"]
    R5[fm + "_perm_p"] = dict(
        A=round(a, 3),
        p=round(float((1 + (pq >= a).sum()) / 201), 4),
        q95=round(float(np.percentile(pq, 95)), 3),
    )
# Cattleya-only (drop Phalaenopsis units)
for fm in ("alba", "coerulea"):
    us = [u for u in UN[fm] if not u[0].startswith("Phalaenopsis")]
    R5[fm + "_cattleya_only"] = {
        f: round(A_of(XT[f] @ DIR[f][fm], us), 3) for f in ("orchidclip", "fg_raw")
    } | {"n_units": len(us)}
# near-duplicates between test and training photos (OrchidCLIP cosine)
S = XT["orchidclip"] @ FULL["orchidclip"][ALL].T
mx = S.max(1)
R5["test_train_neardup_cos>0.95"] = int((mx > 0.95).sum())
R5["test_train_neardup_cos>0.98"] = int((mx > 0.98).sum())
R5["neardup_by_form_0.95"] = dict(collections.Counter(form[mx > 0.95]))
# within-test near duplicates crossing form/plain in the same species
Xo = XT["orchidclip"]
cross = 0
for s in np.unique(sp):
    i = np.where(sp == s)[0]
    Ss = Xo[i] @ Xo[i].T
    np.fill_diagonal(Ss, 0)
    a, b = np.where(np.triu(Ss) > 0.97)
    cross += int(
        sum(
            (form[i[x]] != form[i[y]]) and (neg_all[i[x]] != neg_all[i[y]])
            for x, y in zip(a, b)
        )
    )
R5["within_species_form_vs_plain_neardup_pairs_cos>0.97"] = cross
print("5", R5, flush=True)
OUTR["5_extras"] = R5
json.dump(OUTR, open(OUT, "w"), indent=1, default=float)
print("wrote", OUT)
