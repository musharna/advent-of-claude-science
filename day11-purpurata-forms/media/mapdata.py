"""Explainer data: refits the scored lip-color model (scaler -> PCA 128 -> balanced logistic, scored C), asserts it
reproduces the 195 scored calls, and projects photos to 2-D (LDA on the model's 128 numbers) for the map.
Inputs: data/, results/, and the OrchidCLIP embeddings (local only, not in the repo: EMB below).
Outputs: media/data/map.npz, media/data/probs_smithsonian.csv. Needs numpy + scikit-learn."""

import csv
import json
import os
import signal
import sys

signal.signal(
    signal.SIGALRM,
    lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2)),
)
signal.alarm(900)
import numpy as np
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis as LDA
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
DAY = os.path.dirname(HERE)
EMB = "/home/mjarnold/advent-work/purpurata-forms/data"  # emb_U2b.npz, emb_confirm.npz (scripts/embed.py)
EX_CARNEA = "8317941750"  # training photo shown in steps 1-2

man = list(csv.DictReader(open(f"{DAY}/data/manifest_U2b.csv")))
E = np.load(f"{EMB}/emb_U2b.npz")
assert list(E["id"]) == [m["id"] for m in man]
IDX = np.array(
    json.load(open(f"{DAY}/results/results_U2bB.json"))["primary"]["lipcolor"]["_idx"]
)
LAB = {
    r["id"]: r["lipcolor"] for r in csv.DictReader(open(f"{DAY}/data/labels_U2b.csv"))
}
Y = np.array([LAB[man[i]["id"]] for i in IDX])
R = json.load(open(f"{DAY}/results/results_confirm.json"))["axes"]["lipcolor"]
assert len(IDX) == R["train_n"] == 1839
X = E["orchidclip"][IDX]
assert X.shape[1] == 1792
sc = StandardScaler().fit(X)
pca = PCA(min(128, X.shape[1], len(Y) // 2), random_state=0).fit(sc.transform(X))
Ztr = pca.transform(sc.transform(X))
lr = LogisticRegression(
    C=R["orchidclip"]["C"], class_weight="balanced", max_iter=3000
).fit(Ztr, Y)
CL = np.array(lr.classes_)

C = [
    r
    for r in csv.DictReader(open(f"{DAY}/data/confirm/manifest.tsv"), delimiter="\t")
    if r["path"]
]
EC = np.load(f"{EMB}/emb_confirm.npz")
assert len(C) == len(EC["id"])
pid = {r["photo_id"]: i for i, r in enumerate(C)}
P = list(csv.DictReader(open(f"{DAY}/results/preds_confirm_lipcolor.csv")))
assert len(P) == R["n"] == 195
Zte = pca.transform(sc.transform(EC["orchidclip"][[pid[p["photo_id"]] for p in P]]))
prob_te = lr.predict_proba(Zte)
call_te = CL[prob_te.argmax(1)]
assert (call_te == np.array([p["pred_orchidclip"] for p in P])).all(), (
    "refit does not reproduce scored calls"
)

# the training photo's 1,792 numbers, standardized against the training average (step 2's grid)
Xd = E["orchidclip"][IDX].astype(np.float64)
pos = {m["id"]: i for i, m in enumerate(man)}
assert pos[EX_CARNEA] in set(IDX) and LAB[EX_CARNEA] == "carnea"
z_carnea = (E["orchidclip"][pos[EX_CARNEA]] - Xd.mean(0)) / (Xd.std(0) + 1e-9)

lda = LDA(n_components=2).fit(Ztr, Y)
tr, te = lda.transform(Ztr), lda.transform(Zte)
cen = np.stack([tr[Y == k].mean(0) for k in CL])
os.makedirs(f"{HERE}/data", exist_ok=True)
np.savez(
    f"{HERE}/data/map.npz",
    CL=CL,
    Y=Y,
    call_te=call_te,
    rec_te=np.array([p["judged"] for p in P]),
    pid_te=np.array([p["photo_id"] for p in P]),
    plant_te=np.array([p["plant_id"] for p in P]),
    lda_tr=tr,
    lda_te=te,
    lda_cen=cen,
    z_carnea=z_carnea,
)
with open(f"{HERE}/data/probs_smithsonian.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["photo_key", "recorded", "model_call"] + list(CL))
    for p, row, call in zip(P, prob_te, call_te):
        if p["source"] == "smithsonian":
            w.writerow(
                ["si_" + p["photo_id"].removeprefix("si_"), p["judged"], call]
                + [round(float(v), 4) for v in row]
            )
print(
    "refit reproduces all",
    len(P),
    "scored calls; wrote media/data/map.npz, probs_smithsonian.csv",
)
