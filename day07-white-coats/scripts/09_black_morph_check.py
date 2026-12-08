"""POST-HOC: split random research-grade squirrel normals into black vs gray morph by BioCLIP 2 zero-shot text
("a photo of a black squirrel" vs "a photo of a gray squirrel"; flags checked on a contact sheet), then score both on w.
w high on RG black morphs too -> w encodes 'atypical coat'; w high only on project melanistics -> project photo style."""
import json, os, sys, signal; signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(900)
os.environ["HF_HUB_OFFLINE"] = "1"
import numpy as np, torch, open_clip
from PIL import Image, ImageDraw
sys.path.insert(0, sys.path[0]); from lib import auc, direction, observer_split
model, _, _ = open_clip.create_model_and_transforms("hf-hub:imageomics/bioclip-2"); tok = open_clip.get_tokenizer("hf-hub:imageomics/bioclip-2")
with torch.no_grad(): T = torch.nn.functional.normalize(model.encode_text(tok(["a photo of a black squirrel", "a photo of a gray squirrel"])), dim=-1).numpy()
man = json.load(open("data/manifest.json")); Z = np.load("data/emb.npz"); ix = {int(p): i for i, p in enumerate(Z["photo_id"])}
man = [x for x in man if x["photo_id"] in ix]; E = Z["emb"][[ix[x["photo_id"]] for x in man]]
y = np.array([x["label"] for x in man]); grp = np.array([x["group"] for x in man]); users = np.array([x["user_id"] for x in man])
bi = np.flatnonzero(grp == "build"); A = observer_split(users[bi]); w = direction(E[bi[A]], y[bi[A]]); s = E @ w
held = bi[~A]; nrm = held[y[held] == 0]; zs = E[nrm] @ T.T; black = zs[:, 0] > zs[:, 1]
print(f"held-out RG normals {len(nrm)}: zero-shot black {black.sum()}")
print("AUC w: RG black vs RG gray", auc(s[nrm], black.astype(int)))
dark = json.load(open("data/dark_control.json"))
# sheet of flagged black + 8 gray for eyeballing
pick = list(nrm[black]) + list(nrm[~black][:8]); S = Image.new("RGB", (8 * 150, ((len(pick) + 7) // 8) * 150), "white")
for i, j in enumerate(pick):
    im = Image.open(f"images/{man[j]['photo_id']}.jpg").convert("RGB"); im.thumbnail((146, 146)); S.paste(im, ((i % 8) * 150, (i // 8) * 150))
S.save("/tmp/black_morph_sheet.jpg", quality=80); print("sheet: first", black.sum(), "tiles flagged black, last 8 gray")
