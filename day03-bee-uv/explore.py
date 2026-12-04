"""Checks chosen after the main result: more seeds, a model that starts from brightness, lighting
augmentation, and a center-to-rim (bullseye) score. Reuses train.py's data, model, folds, baselines.
Output: out/explore/scores.csv (one row per variant, seed, run, test photo).
Usage: python explore.py"""

import csv
import os
import time

import numpy as np
import torch
from scipy import ndimage

import train as T

OUT = os.path.join(T.HERE, "out", "explore")


def bullseye(a, m):
    """Mean of the map (standardized in the mask) near the flower center minus near its rim."""
    a = T.standardize(a, m)
    rd = T.radial(m)
    inner, outer = m & (rd < 0.4), m & (rd > 0.6)
    if not inner.any() or not outer.any():
        return float("nan")
    return float(a[inner].mean() - a[outer].mean())


def std_bright(v, m):
    return T.standardize(v.mean(0), m)


def light(v, rng):
    """Smooth random light field and gamma on the visible photo only."""
    field = ndimage.zoom(rng.normal(size=(4, 4)), T.S / 4, order=3)
    field = (field - field.mean()) / (field.std() + 1e-6)
    v = np.clip(v * np.exp(0.4 * field)[None], 0, 1)
    return np.clip(v ** rng.uniform(0.7, 1.4), 0, 1).astype(np.float32)


class Residual(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.net = T.UNet()
        torch.nn.init.zeros_(self.net.out.weight)
        torch.nn.init.zeros_(self.net.out.bias)

    def forward(self, v, base):
        return base + self.net(v)


def fit(train, targets, seed, variant):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net = (Residual() if variant == "residual" else T.UNet()).to(T.DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=T.LR, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=T.LR, total_steps=T.ITERS)
    net.train()
    for _ in range(T.ITERS):
        idx = rng.integers(len(train), size=T.BATCH)
        b = [T.augment(train[i]["vis"], targets[i], train[i]["mask"], rng) for i in idx]
        vs = [light(x[0], rng) if variant == "lighting" else x[0] for x in b]
        v = torch.tensor(np.stack(vs), device=T.DEV)
        t = torch.tensor(np.stack([x[1] for x in b]), device=T.DEV)
        m = torch.tensor(np.stack([x[2] for x in b]), device=T.DEV)
        if variant == "residual":
            base = np.stack([std_bright(x, y[2]) for x, y in zip(vs, b)]).astype(
                np.float32
            )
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
    with torch.no_grad():
        v = torch.tensor(np.stack([d["vis"] for d in items]), device=T.DEV)
        if variant == "residual":
            base = np.stack([std_bright(d["vis"], d["mask"]) for d in items]).astype(
                np.float32
            )
            return net(v, torch.tensor(base, device=T.DEV)).float().cpu().numpy()
        return net(v).float().cpu().numpy()


def score(variant, seed, name, train, test, preds):
    targets = [T.standardize(d["uv"], d["mask"]) for d in train]
    base = T.baselines(train, targets, test)
    rows = []
    for d, p, b in zip(test, preds, base):
        true = T.standardize(d["uv"], d["mask"])
        maps = dict(unet=p, **b)
        row = dict(variant=variant, seed=seed, run=name, id=d["id"], genus=d["genus"])
        row["true_bullseye"] = round(bullseye(true, d["mask"]), 3)
        for k, a in maps.items():
            row[k] = round(T.r_in(a, true, d["mask"]), 3)
            row[k + "_bullseye"] = round(bullseye(a, d["mask"]), 3)
        rows.append(row)
    return rows


def main():
    os.makedirs(OUT, exist_ok=True)
    data = T.prepare()
    com = [d for d in data if d["source"] == "commons"]
    u4p = [d for d in data if d["source"] == "uv4plants"]
    fs = T.folds(com)  # seed 0 genus split, as in the main run
    splits = [("A", com, u4p)] + [
        (
            f"B{k}",
            [d for d in com if d["genus"] not in f],
            [d for d in com if d["genus"] in f],
        )
        for k, f in enumerate(fs)
    ]
    path = os.path.join(OUT, "scores.csv")
    fh = open(path, "w", newline="")
    w = None
    jobs = [("base", 0)] + [("base", s) for s in (1, 2)]
    jobs += [(v, s) for v in ("residual", "lighting") for s in (0, 1, 2)]
    for variant, seed in jobs:
        for name, train, test in splits:
            t0 = time.time()
            if variant == "base" and seed == 0:  # the main run's saved predictions
                preds = [
                    np.load(
                        os.path.join(T.HERE, "out", "pred", name, d["id"] + ".npy")
                    ).astype(np.float32)
                    for d in test
                ]
            else:
                targets = [T.standardize(d["uv"], d["mask"]) for d in train]
                preds = predict(fit(train, targets, seed, variant), test, variant)
            rows = score(variant, seed, name, train, test, preds)
            if w is None:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader()
            w.writerows(rows)
            fh.flush()
            print(f"{variant} seed {seed} {name}: {time.time() - t0:.0f} s", flush=True)
    fh.close()
    print("wrote", path)


if __name__ == "__main__":
    main()
