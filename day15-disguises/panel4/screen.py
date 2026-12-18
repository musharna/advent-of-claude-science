# Screen the crypsis and eyespot panel (PREREG.md part 1): CLIP ViT-L/14 and BioCLIP 2 zero-shot "<word>" vs "<truth>" per photo; per system
# and model, rates by role, ratios with 95% CI (taxa then photos resampled), gate and fooled verdicts.
# Output: emb_<model>.npz, screen.csv. Usage (CUDA): python screen.py
import signal, sys
import numpy as np, open_clip, pandas as pd, torch
from PIL import Image
from panel4 import PANEL4 as PANEL2
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3600)
a = lambda w: ("an " if w[0] in "aeiou" else "a ") + w
P = pd.read_csv("photos.csv"); rng = np.random.default_rng(0); rows = []
PROMPTS = [f"a photo of {a(p[k])}" for p in PANEL2.values() for k in ("word", "truth")]
for tag, name, pre in (("clip_l14", "ViT-L-14-quickgelu", "openai"), ("bioclip2", "hf-hub:imageomics/bioclip-2", None)):
    model, _, tf = open_clip.create_model_and_transforms(name, pretrained=pre); model = model.cuda().eval(); tok = open_clip.get_tokenizer(name)
    with torch.no_grad():
        e = np.concatenate([torch.nn.functional.normalize(model.encode_image(torch.stack([tf(Image.open(f).convert("RGB")) for f in P.file[i:i + 64]]).cuda()).float(), dim=-1).cpu().numpy()
                            for i in range(0, len(P), 64)])
        t = torch.nn.functional.normalize(model.encode_text(tok(PROMPTS).cuda()).float(), dim=-1).cpu().numpy()
    np.savez(f"emb_{tag}.npz", img=e, txt=t, prompts=PROMPTS)
    sysidx = {s: i for i, s in enumerate(PANEL2)}
    w, tr = np.array([t[2 * sysidx[s]] for s in P.system]), np.array([t[2 * sysidx[s] + 1] for s in P.system])
    call = (e * w).sum(1) > (e * tr).sum(1); D = P.assign(c=call)
    for s, g in D.groupby("system"):
        grp = {r: [h.c.values for _, h in gr.groupby("taxon")] for r, gr in g.groupby("role")}
        rate = {r: np.concatenate(v).mean() for r, v in grp.items()}
        def boot(r):
            v = grp[r]; return np.concatenate([rng.choice(x, len(x)) for x in (v[i] for i in rng.integers(0, len(v), len(v)))]).mean()
        B = np.array([[boot(r) for r in ("mimic", "relative", "target")] for _ in range(2000)])
        rel = np.maximum(B[:, 1], 1e-9)
        lo_m, lo_t = np.percentile(B[:, 0] / rel, 2.5), np.percentile(B[:, 2] / rel, 2.5)
        rows.append(dict(model=tag, system=s, word=PANEL2[s]["word"], mimic=rate["mimic"], relative=rate["relative"], target=rate["target"],
                         n_mimic=sum(map(len, grp["mimic"])), gate=lo_t > 2, fooled=lo_m > 2, lo_mimic_ratio=lo_m))
R = pd.DataFrame(rows); R.round(3).to_csv("screen.csv", index=False); print(R.round(2).to_string(index=False))
