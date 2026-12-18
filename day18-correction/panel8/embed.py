# Panel8 text embeddings (PREREG.md), CPU: every word in the L1 lists (lists.py) plus the published control words,
# templates T1-T4 (txt14_<model>.npz) then T5 = mean of the 80 OpenAI ImageNet templates (txt5_<model>.npz).
# Each prompt L2-normalized; T5 mean renormalized. Usage: python embed.py clip_l14|bioclip2 <threads>
import signal, sys, time
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(3 * 3600)
import numpy as np, open_clip, torch
from open_clip.zero_shot_metadata import OPENAI_IMAGENET_TEMPLATES as T80
from lists import build, SYN
from words7 import PANELS, a
import words8 as w8
tag = sys.argv[1]; torch.set_num_threads(int(sys.argv[2]))
W = [w for v in build("L1").values() for w in v["words"]]
for P in PANELS.values():
    for p in P.values():
        W += [p["word"], p["truth"]]
for p in w8.PANEL.values():
    W += [p["word"], p["truth"]]
W += ["bee", "wasp", "fly", "flower", "fish", "seahorse", "pipefish", "frogfish", "sea dragon"]
W = list(dict.fromkeys(W))
TPL = {"T1": lambda w: f"a photo of {a(w)}", "T2": lambda w: f"a close-up photo of {a(w)}",
       "T3": lambda w: f"{a(w)} in the wild", "T4": lambda w: w}
name, pre = {"clip_l14": ("ViT-L-14-quickgelu", "openai"), "bioclip2": ("hf-hub:imageomics/bioclip-2", None)}[tag]
model, _, _ = open_clip.create_model_and_transforms(name, pretrained=pre); model.eval(); tok = open_clip.get_tokenizer(name)
def enc(pr):
    out = []
    with torch.no_grad():
        for i in range(0, len(pr), 256):
            out.append(torch.nn.functional.normalize(model.encode_text(tok(pr[i:i + 256])).float(), dim=-1).numpy())
    return np.concatenate(out)
print(tag, len(W), "words", flush=True)
t0 = time.time()
res = {k: enc([f(w) for w in W]) for k, f in TPL.items()}
np.savez(f"txt14_{tag}.npz", words=np.array(W), **res, prompts_T1=np.array([TPL["T1"](w) for w in W]))
print("T1-T4 done", round(time.time() - t0), "s", flush=True)
acc = np.zeros((len(W), res["T1"].shape[1]))
for j, t in enumerate(T80):
    acc += enc([t(w) for w in W])
    if j % 10 == 9:
        print("T5 template", j + 1, "of 80", round(time.time() - t0), "s", flush=True)
acc /= np.linalg.norm(acc, axis=1, keepdims=True)
np.savez(f"txt5_{tag}.npz", words=np.array(W), T5=acc.astype(np.float32))
print("DONE", round(time.time() - t0), "s", flush=True)
