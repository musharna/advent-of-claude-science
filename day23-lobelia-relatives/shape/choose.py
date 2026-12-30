"""Which measure puts outlines of one species together? Uses species names only, never DNA."""

import numpy as np, torch
from PIL import Image
from load import load
from transformers import AutoModel, AutoImageProcessor

z = np.load("measures.npz")
sp = z["sp"]
n = len(sp)
torch.set_num_threads(6)
L = load()
name = "facebook/dinov2-base"
P = AutoImageProcessor.from_pretrained(name, local_files_only=True)
M = AutoModel.from_pretrained(name, local_files_only=True).eval()


def sq(m, S=518):
    s = (S - 20) / max(m.shape)
    im = Image.fromarray(255 - m.astype(np.uint8) * 255).resize(
        (max(int(m.shape[1] * s), 1), max(int(m.shape[0] * s), 1)), Image.LANCZOS
    )
    c = Image.new("L", (S, S), 255)
    c.paste(im, ((S - im.width) // 2, (S - im.height) // 2))
    return c


def emb(im):
    x = P(images=im.convert("RGB"), do_resize=False, do_center_crop=False, return_tensors="pt")
    with torch.no_grad():
        h = M(**x).last_hidden_state[0]
    h = torch.cat([h[0], h[1:].mean(0)])
    return h


E = []
for l in L:
    a = sq(l[2])
    e = emb(a) + emb(a.transpose(Image.FLIP_LEFT_RIGHT))
    E.append((e / e.norm()).numpy())
E = np.array(E)
E -= E.mean(0)
zs = lambda X: (X - X.mean(0)) / X.std(0)
eu = lambda X: np.sqrt(((X[:, None] - X[None]) ** 2).sum(-1))
norm = lambda D: D / np.median(D[np.triu_indices(n, 1)])
C = E @ E.T
q = np.sqrt(np.diag(C))
Dd = 1 - C / np.outer(q, q)
g = np.sqrt(z["geo"])
u = np.sqrt(z["up"])
D = {
    "size": eu(zs(z["size"])),
    "outline width along plant": eu(g),
    "width along plant, area removed": eu(g / np.linalg.norm(g, axis=1, keepdims=True)),
    "width by height": eu(u),
    "six traits": eu(zs(z["traits"])),
    "image network": Dd,
}
D["traits + width"] = norm(D["six traits"]) + norm(D["outline width along plant"])
D["network + width"] = norm(Dd) + norm(D["outline width along plant"])
D["network + traits + width"] = D["network + width"] + norm(D["six traits"])
cnt = np.array([(sp == s).sum() for s in sp])
iu = np.triu_indices(n, 1)
same = sp[iu[0]] == sp[iu[1]]
print(
    f"{(cnt > 1).sum()} outlines of {len(set(sp[cnt > 1]))} species have a same-species partner; {same.sum()} same-species pairs"
)
rng = np.random.default_rng(0)
for k, d in D.items():
    d = d + np.eye(n) * 99
    nn = d.argmin(1)
    hit = (sp[nn] == sp)[cnt > 1]
    per = {s: hit[sp[cnt > 1] == s].mean() for s in dict.fromkeys(sp[cnt > 1])}
    a, b = d[iu][same], d[iu][~same]
    auc = np.mean([[x < b] for x in a])
    w = np.concatenate(
        [
            np.mean(
                [(d[i, j] < d[i][(sp != sp[i])]).mean() for j in range(n) if j != i and sp[j] == sp[i]]
            ).reshape(1)
            for i in range(n)
            if cnt[i] > 1
        ]
    )
    sa = np.mean([w[sp[cnt > 1] == s].mean() for s in per])
    print(
        f"{k:34s} nearest is same species {hit.sum():2d}/{len(hit)}  by species {np.mean(list(per.values())):.2f}  pair AUC {auc:.3f}  species-mean AUC {sa:.3f}"
    )
np.savez("candidates.npz", sp=sp, names=z["names"], **{k.replace(" ", "_"): v for k, v in D.items()})
