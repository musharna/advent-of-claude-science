"""What each prediction adds beyond brightness: partial r with the real UV inside the flower, brightness
regressed out of both, for the main U-Net (saved predictions), the baselines, the profile models, pure
noise (should be 0) and the truth itself (1). Output: out/explore3/partial_r.csv.
Usage: python partial_r.py   (after train.py)"""

import os

import numpy as np
import pandas as pd

import explore2 as X
import explore3 as Z
import train as T


def partial(p, t, b, m):
    P, Tt, B = p[m], t[m], b[m]
    A = np.c_[np.ones(len(B)), B]
    rp = P - A @ np.linalg.lstsq(A, P, rcond=None)[0]
    rt = Tt - A @ np.linalg.lstsq(A, Tt, rcond=None)[0]
    return float(np.corrcoef(rp, rt)[0, 1]) if rp.std() > 1e-9 else 0.0


def profile_preds(model, train, test):
    Ftr = np.array([Z.features(d) for d in train])
    mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-6
    Ptr = np.array([Z.profile(d, X.real) for d in train])
    Fte = (np.array([Z.features(d) for d in test]) - mu) / sd
    prof = (Z.knn if model == "knn" else Z.ridge)((Ftr - mu) / sd, Ptr, Fte)
    return [
        T.standardize(d["vis"].mean(0), d["mask"]) + p[Z.bins_of(d["mask"])]
        for d, p in zip(test, prof)
    ]


def main():
    os.makedirs(os.path.join(T.HERE, "out", "explore3"), exist_ok=True)
    data = T.prepare()
    com = [d for d in data if d["source"] == "commons"]
    u4p = [d for d in data if d["source"] == "uv4plants"]
    splits = [("A", com, u4p)] + [
        (
            f"B{k}",
            [d for d in com if d["genus"] not in f],
            [d for d in com if d["genus"] in f],
        )
        for k, f in enumerate(T.folds(com))
    ]
    rng = np.random.default_rng(0)
    rows = []
    for name, tr, te in splits:
        base = T.baselines(tr, [X.real(d) for d in tr], te)
        unet = [
            np.load(os.path.join(T.HERE, "out", "pred", name, d["id"] + ".npy")).astype(
                np.float32
            )
            for d in te
        ]
        prof = {k: profile_preds(k, tr, te) for k in ("knn", "ridge")}
        for i, d in enumerate(te):
            m = d["mask"]
            t = X.real(d)
            b = T.standardize(d["vis"].mean(0), m)
            cand = dict(
                unet=unet[i],
                position=base[i]["position_only"],
                color=base[i]["color_only"],
                knn=prof["knn"][i],
                ridge=prof["ridge"][i],
                noise=rng.normal(size=m.shape).astype(np.float32),
                perfect=t,
            )
            for k, p in cand.items():
                rows.append(
                    dict(test=name[0], id=d["id"], model=k, partial=partial(p, t, b, m))
                )
    s = pd.DataFrame(rows)
    for (t, k), g in s.groupby(["test", "model"], sort=False):
        print(
            f"Test {t} {k:9s} median partial r {g.partial.median():+.2f}, "
            f"{(g.partial > 0).sum()}/{len(g)} above 0"
        )
    s.to_csv(os.path.join(T.HERE, "out", "explore3", "partial_r.csv"), index=False)


if __name__ == "__main__":
    main()
