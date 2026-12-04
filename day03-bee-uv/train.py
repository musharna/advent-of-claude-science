"""Predicts a flower's UV photo from its color photo (U-Net, ResNet-18 encoder) and scores the
pattern in the flower against three baselines and two controls (README, Methods).
Inputs: pairs/pairs.csv, pairs/<id>_{vis,uv,mask}.png. Outputs: out/scores.csv (one row per test
photo and run), out/pred/<run>/<id>.npy, out/data.npz (256 px crops).
Usage: python train.py [--pilot]   (pilot = one fold of the planted control, for timing)"""

import csv
import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F
import torchvision
from PIL import Image
from scipy import ndimage
from torch import nn

HERE = os.path.dirname(os.path.abspath(__file__))
S, SEED, ITERS, BATCH, LR = 256, 0, 1500, 8, 3e-4
DEV = "cuda"


# ---------- data ----------
def prepare():
    """256 px crops around each kept pair's flower mask: vis (3,S,S), uv (S,S), mask (S,S)."""
    rows = [r for r in csv.DictReader(open(os.path.join(HERE, "pairs", "pairs.csv")))]
    data = []
    for r in rows:
        if float(r["align_after"]) < 0.3:
            continue
        p = os.path.join(HERE, "pairs", r["id"])
        vis = np.asarray(Image.open(p + "_vis.png").convert("RGB"), np.float32) / 255
        uv = np.asarray(Image.open(p + "_uv.png").convert("RGB"), np.float32).mean(2) / 255
        m = np.asarray(Image.open(p + "_mask.png")) > 127
        if r["source"] == "uv4plants":
            m[int(0.92 * m.shape[0]) :] = False  # copyright line
        if m.mean() < 0.01:
            print("no flower mask, left out:", r["id"])
            continue
        ys, xs = np.where(m)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        side = int(max(y1 - y0, x1 - x0) * 1.2)
        cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
        pad = side

        def crop(a):
            a = np.pad(a, [(pad, pad), (pad, pad)] + [(0, 0)] * (a.ndim - 2), mode="constant")
            return a[
                cy - side // 2 + pad : cy - side // 2 + pad + side,
                cx - side // 2 + pad : cx - side // 2 + pad + side,
            ]

        def resize(a, nearest=False):
            im = Image.fromarray(
                (a * 255).astype(np.uint8) if a.dtype != bool else a.astype(np.uint8) * 255
            )
            im = im.resize((S, S), Image.NEAREST if nearest else Image.BILINEAR)
            return np.asarray(im, np.float32) / 255

        v = resize(crop(vis)).transpose(2, 0, 1)
        u = resize(crop(uv))
        mm = resize(crop(m), nearest=True) > 0.5
        data.append(
            dict(
                id=r["id"],
                source=r["source"],
                genus=r["genus"],
                align=float(r["align_after"]),
                vis=v,
                uv=u,
                mask=mm,
            )
        )
    return data


def standardize(a, m):
    return (a - a[m].mean()) / (a[m].std() + 1e-6)


def planted_target(vis, m):
    """Known spatial function of the color photo: blur(blue - red, sigma 4 px)."""
    return standardize(ndimage.gaussian_filter(vis[2] - vis[0], 4), m)


# ---------- model ----------
class UNet(nn.Module):
    def __init__(self):
        super().__init__()
        r = torchvision.models.resnet18(weights=torchvision.models.ResNet18_Weights.IMAGENET1K_V1)
        self.stem = nn.Sequential(r.conv1, r.bn1, r.relu)  # 64 @ S/2
        self.pool = r.maxpool
        self.l1, self.l2, self.l3, self.l4 = (
            r.layer1,
            r.layer2,
            r.layer3,
            r.layer4,
        )  # 64@/4 128@/8 256@/16 512@/32

        def up(cin, cskip, cout):
            return nn.Sequential(
                nn.Conv2d(cin + cskip, cout, 3, padding=1),
                nn.BatchNorm2d(cout),
                nn.ReLU(True),
                nn.Conv2d(cout, cout, 3, padding=1),
                nn.BatchNorm2d(cout),
                nn.ReLU(True),
            )

        self.u4, self.u3, self.u2, self.u1 = (
            up(512, 256, 256),
            up(256, 128, 128),
            up(128, 64, 64),
            up(64, 64, 64),
        )
        self.u0 = up(64, 3, 32)
        self.out = nn.Conv2d(32, 1, 1)
        self.register_buffer("mean", torch.tensor([0.485, 0.456, 0.406]).view(1, 3, 1, 1))
        self.register_buffer("std", torch.tensor([0.229, 0.224, 0.225]).view(1, 3, 1, 1))

    def forward(self, x):
        xn = (x - self.mean) / self.std
        s0 = self.stem(xn)
        s1 = self.l1(self.pool(s0))
        s2 = self.l2(s1)
        s3 = self.l3(s2)
        s4 = self.l4(s3)

        def cat_up(a, skip, f):
            return f(
                torch.cat(
                    [
                        F.interpolate(
                            a,
                            size=skip.shape[-2:],
                            mode="bilinear",
                            align_corners=False,
                        ),
                        skip,
                    ],
                    1,
                )
            )

        d = cat_up(s4, s3, self.u4)
        d = cat_up(d, s2, self.u3)
        d = cat_up(d, s1, self.u2)
        d = cat_up(d, s0, self.u1)
        d = cat_up(d, x, self.u0)
        return self.out(d)[:, 0]


def augment(v, t, m, rng):
    k = rng.integers(4)
    v, t, m = np.rot90(v, k, (1, 2)), np.rot90(t, k), np.rot90(m, k)
    if rng.random() < 0.5:
        v, t, m = v[:, :, ::-1], t[:, ::-1], m[:, ::-1]
    return v.copy(), t.copy(), m.copy()


def fit(train, targets):
    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    net = UNet().to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=LR, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=LR, total_steps=ITERS)
    net.train()
    for it in range(ITERS):
        idx = rng.integers(len(train), size=BATCH)
        b = [augment(train[i]["vis"], targets[i], train[i]["mask"], rng) for i in idx]
        v = torch.tensor(np.stack([x[0] for x in b]), device=DEV)
        t = torch.tensor(np.stack([x[1] for x in b]), device=DEV)
        m = torch.tensor(np.stack([x[2] for x in b]), device=DEV)
        loss = ((net(v) - t) ** 2 * m).sum() / m.sum().clamp(min=1)
        opt.zero_grad()
        loss.backward()
        opt.step()
        sched.step()
    net.eval()
    return net


def predict(net, items):
    with torch.no_grad():
        v = torch.tensor(np.stack([d["vis"] for d in items]), device=DEV)
        return net(v).float().cpu().numpy()


# ---------- baselines ----------
def radial(m):
    """Distance of each mask pixel from its flower's center, as a fraction of its radius."""
    lab, n = ndimage.label(m)
    d = np.zeros(m.shape, np.float32)
    yy, xx = np.mgrid[: m.shape[0], : m.shape[1]]
    for k in range(1, n + 1):
        c = lab == k
        cy, cx = yy[c].mean(), xx[c].mean()
        rad = np.sqrt(c.sum() / np.pi)
        d[c] = np.hypot(yy[c] - cy, xx[c] - cx) / max(rad, 1)
    return d


def baselines(train, targets, test):
    X = np.concatenate([d["vis"][:, d["mask"]].T for d in train])
    y = np.concatenate([t[d["mask"]] for d, t in zip(train, targets)])
    A = np.c_[np.ones(len(X)), X]
    coef = np.linalg.lstsq(A, y, rcond=None)[0]
    bins = np.linspace(0, 2, 21)
    dist = np.concatenate([radial(d["mask"])[d["mask"]] for d in train])
    which = np.clip(np.digitize(dist, bins) - 1, 0, 19)
    prof = np.array([y[which == k].mean() if (which == k).any() else 0 for k in range(20)])
    out = []
    for d in test:
        bright = d["vis"].mean(0)
        color = np.tensordot(coef[1:], d["vis"], 1) + coef[0]
        rd = radial(d["mask"])
        pos = prof[np.clip(np.digitize(rd, bins) - 1, 0, 19)]
        out.append(dict(brightness=bright, color_only=color, position_only=pos))
    return out


def r_in(pred, true, m):
    a, b = pred[m], true[m]
    if a.std() < 1e-9:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


# ---------- runs ----------
def run(name, train, test, target_fn, shuffle=False):
    t0 = time.time()
    targets = [target_fn(d) for d in train]
    if shuffle:
        perm = np.random.default_rng(SEED + 1).permutation(len(train))
        # each photo gets another photo's UV, read inside its own flower mask
        targets = [standardize(train[j]["uv"], train[i]["mask"]) for i, j in enumerate(perm)]
    net = fit(train, targets)
    preds = predict(net, test)
    base = baselines(train, targets, test)
    rows = []
    os.makedirs(os.path.join(HERE, "out", "pred", name), exist_ok=True)
    for d, p, b in zip(test, preds, base):
        true = target_fn(d)
        np.save(
            os.path.join(HERE, "out", "pred", name, d["id"] + ".npy"),
            p.astype(np.float16),
        )
        rows.append(
            dict(
                run=name,
                id=d["id"],
                genus=d["genus"],
                source=d["source"],
                align=d["align"],
                unet=round(r_in(p, true, d["mask"]), 3),
                **{k: round(r_in(v, true, d["mask"]), 3) for k, v in b.items()},
            )
        )
    print(
        f"{name}: {len(train)} train, {len(test)} test, {time.time() - t0:.0f} s",
        flush=True,
    )
    return rows


def folds(items, k=5):
    genera = sorted({d["genus"] for d in items})
    rng = np.random.default_rng(SEED)
    rng.shuffle(genera)
    return [[g for i, g in enumerate(genera) if i % k == f] for f in range(k)]


def main():
    pilot = "--pilot" in sys.argv
    data = prepare()
    np.savez_compressed(
        os.path.join(HERE, "out", "data.npz"),
        ids=[d["id"] for d in data],
        vis=np.stack([d["vis"] for d in data]),
        uv=np.stack([d["uv"] for d in data]),
        mask=np.stack([d["mask"] for d in data]),
    )
    com = [d for d in data if d["source"] == "commons"]
    u4p = [d for d in data if d["source"] == "uv4plants"]
    print(
        f"pairs kept: {len(com)} Commons ({len({d['genus'] for d in com})} genera), "
        f"{len(u4p)} uv4plants"
    )
    real = lambda d: standardize(d["uv"], d["mask"])
    plant = lambda d: planted_target(d["vis"], d["mask"])
    rows = []
    fs = folds(com)
    if pilot:
        f = fs[0]
        # timing pilot on the planted target, so no real UV score is seen before the full run
        rows += run(
            "pilot_planted",
            [d for d in com if d["genus"] not in f],
            [d for d in com if d["genus"] in f],
            plant,
        )
    else:
        rows += run("A", com, u4p, real)
        for name, fn, sh in (
            ("B", real, False),
            ("planted", plant, False),
            ("shuffled", real, True),
        ):
            for k, f in enumerate(fs):
                rows += run(
                    f"{name}{k}",
                    [d for d in com if d["genus"] not in f],
                    [d for d in com if d["genus"] in f],
                    fn,
                    shuffle=sh,
                )
    out = os.path.join(HERE, "out", "scores_pilot.csv" if pilot else "scores.csv")
    with open(out, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", out)


if __name__ == "__main__":
    main()
