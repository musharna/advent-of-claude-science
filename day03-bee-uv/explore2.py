"""Checks chosen after the main result, round 2: learning curve, a planted yellow-center target,
Test A at Commons resolution, and a frozen-encoder model. Reuses train.py and explore.py.
Output: out/explore2/scores.csv (one row per experiment, variant, seed, size, run, test photo).
Usage: python explore2.py"""

import csv
import math
import os
import time

import numpy as np
import torch
from PIL import Image

import explore as E
import train as T

OUT = os.path.join(T.HERE, "out", "explore2")
COMMONS_SIDE = 236  # median Commons flower crop, px


def real(d):
    return T.standardize(d["uv"], d["mask"])


def yellow_center(d):
    """Brightness, with a dark center on yellow flowers."""
    v, m = d["vis"], d["mask"]
    t = T.standardize(v.mean(0), m)
    if ((v[0] + v[1]) / 2 - v[2])[m].mean() > 0.15:
        t = t - 2.5 * np.exp(-((T.radial(m) / 0.35) ** 2)) * m
    return T.standardize(t, m)


def shrink(d):
    """The crop blurred to Commons resolution: down to COMMONS_SIDE px and back up."""

    def rs(a):
        im = Image.fromarray(a.astype(np.float32), mode="F")
        im = im.resize((COMMONS_SIDE, COMMONS_SIDE), Image.BILINEAR)
        return np.asarray(im.resize((T.S, T.S), Image.BILINEAR), np.float32)

    return dict(d, vis=np.stack([rs(c) for c in d["vis"]]), uv=rs(d["uv"]))


def fit(train, targets, seed, variant):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = (E.Residual() if variant == "residual" else T.UNet()).to(T.DEV)
    enc = []
    if variant == "frozen":
        enc = [net.stem, net.l1, net.l2, net.l3, net.l4]
        for mod in enc:
            for p in mod.parameters():
                p.requires_grad_(False)
    params = [p for p in net.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=T.LR, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=T.LR, total_steps=T.ITERS)
    net.train()
    for mod in enc:
        mod.eval()  # keep ImageNet batch-norm statistics
    for _ in range(T.ITERS):
        idx = rng.integers(len(train), size=T.BATCH)
        b = [T.augment(train[i]["vis"], targets[i], train[i]["mask"], rng) for i in idx]
        v = torch.tensor(np.stack([x[0] for x in b]), device=T.DEV)
        t = torch.tensor(np.stack([x[1] for x in b]), device=T.DEV)
        m = torch.tensor(np.stack([x[2] for x in b]), device=T.DEV)
        if variant == "residual":
            base = np.stack([E.std_bright(x[0], x[2]) for x in b]).astype(np.float32)
            pred = net(v, torch.tensor(base, device=T.DEV))
        else:
            pred = net(v)
        loss = ((pred - t) ** 2 * m).sum() / m.sum().clamp(min=1)
        opt.zero_grad()
        loss.backward()
        opt.step()
        sched.step()
    net.eval()
    return net


def predict(net, items, variant):
    return E.predict(net, items, "residual" if variant == "residual" else "base")


def score(exp, variant, seed, frac, name, train, test, preds, target_fn):
    targets = [target_fn(d) for d in train]
    base = T.baselines(train, targets, test)
    rows = []
    for d, p, b in zip(test, preds, base):
        true = target_fn(d)
        row = dict(
            experiment=exp, variant=variant, seed=seed, frac=frac, run=name, id=d["id"]
        )
        m = d["mask"]
        v = d["vis"]
        row["yellow"] = bool(((v[0] + v[1]) / 2 - v[2])[m].mean() > 0.15)
        row["true_bullseye"] = round(E.bullseye(true, m), 3)
        bright = T.standardize(v.mean(0), m)
        true_dev = T.standardize(true, m) - bright
        for k, a in dict(unet=p, **b).items():
            row[k] = round(T.r_in(a, true, m), 3)
            row[k + "_bullseye"] = round(E.bullseye(a, m), 3)
            if k != "brightness":
                dev = T.standardize(a, m) - bright
                ok = true_dev[m].std() > 1e-6  # zero on non-yellow flowers in E2
                row[k + "_added"] = (
                    round(T.r_in(dev, true_dev, m), 3) if ok else float("nan")
                )
        rows.append(row)
    return rows


def subsample(train, frac, k):
    if frac == 1:
        return train
    idx = np.random.default_rng(100 + k).permutation(len(train))
    return [train[i] for i in sorted(idx[: math.ceil(frac * len(train))])]


def main():
    os.makedirs(OUT, exist_ok=True)
    data = T.prepare()
    com = [d for d in data if d["source"] == "commons"]
    u4p = [d for d in data if d["source"] == "uv4plants"]
    u4p_small = [shrink(d) for d in u4p]
    fs = T.folds(com)
    bsplits = [
        (
            f"B{k}",
            [d for d in com if d["genus"] not in f],
            [d for d in com if d["genus"] in f],
        )
        for k, f in enumerate(fs)
    ]
    fh = open(os.path.join(OUT, "scores.csv"), "w", newline="")
    w = None

    def emit(rows, label, t0):
        nonlocal w
        if w is None:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
        w.writerows(rows)
        fh.flush()
        print(f"{label}: {time.time() - t0:.0f} s", flush=True)

    # E2: planted yellow-center target, 25 / 50 / 100% of training photos
    for frac in (0.25, 0.5, 1):
        for k, (name, train, test) in enumerate(bsplits):
            t0 = time.time()
            tr = subsample(train, frac, k)
            net = fit(tr, [yellow_center(d) for d in tr], 0, "base")
            rows = score(
                "E2",
                "base",
                0,
                frac,
                name,
                tr,
                test,
                predict(net, test, "base"),
                yellow_center,
            )
            emit(rows, f"E2 {frac} {name}", t0)
    # E3: Test A at full and at Commons resolution, same trained models
    for variant in ("base", "residual"):
        for seed in (0, 1, 2):
            t0 = time.time()
            net = fit(com, [real(d) for d in com], seed, variant)
            for label, test in (("A", u4p), ("A_small", u4p_small)):
                rows = score(
                    "E3",
                    variant,
                    seed,
                    1,
                    label,
                    com,
                    test,
                    predict(net, test, variant),
                    real,
                )
                emit(rows, f"E3 {variant} {seed} {label}", t0)
    # E4: frozen encoder, Tests A and B
    for seed in (0, 1):
        for name, train, test in [("A", com, u4p)] + bsplits:
            t0 = time.time()
            net = fit(train, [real(d) for d in train], seed, "frozen")
            rows = score(
                "E4",
                "frozen",
                seed,
                1,
                name,
                train,
                test,
                predict(net, test, "frozen"),
                real,
            )
            emit(rows, f"E4 {seed} {name}", t0)
    # E1: learning curve on the real target, 25 / 50% (100% = round 1)
    for variant in ("base", "residual"):
        for frac in (0.25, 0.5):
            for k, (name, train, test) in enumerate(bsplits):
                t0 = time.time()
                tr = subsample(train, frac, k)
                net = fit(tr, [real(d) for d in tr], 0, variant)
                rows = score(
                    "E1",
                    variant,
                    0,
                    frac,
                    name,
                    tr,
                    test,
                    predict(net, test, variant),
                    real,
                )
                emit(rows, f"E1 {variant} {frac} {name}", t0)
    fh.close()
    print("wrote", os.path.join(OUT, "scores.csv"))


if __name__ == "__main__":
    main()
