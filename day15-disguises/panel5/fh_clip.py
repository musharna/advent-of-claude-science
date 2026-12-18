# PREREG.md model b: CLIP ViT-L/14 and BioCLIP 2 compare the left and right halves of the SAM 3 butterfly box with
# "a photo of a butterfly's head". Input fh_a.csv. Output fh_b.csv. Usage (CUDA): python fh_clip.py
import signal, sys
import open_clip, pandas as pd, torch
from PIL import Image
signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(1800)
A = pd.read_csv("fh_a.csv")
for tag, name, pre in (("clip_l14", "ViT-L-14-quickgelu", "openai"), ("bioclip2", "hf-hub:imageomics/bioclip-2", None)):
    model, _, tf = open_clip.create_model_and_transforms(name, pretrained=pre); model = model.cuda().eval(); tok = open_clip.get_tokenizer(name)
    with torch.no_grad():
        t = torch.nn.functional.normalize(model.encode_text(tok(["a photo of a butterfly's head"]).cuda()).float(), dim=-1)[0]
    calls = []
    for r in A.itertuples():
        im = Image.open(r.file).convert("RGB"); im.thumbnail((1024, 1024))
        cx = (r.bx0 + r.bx1) / 2
        halves = [im.crop((int(r.bx0), int(r.by0), int(cx), int(r.by1))), im.crop((int(cx), int(r.by0), int(r.bx1), int(r.by1)))]
        with torch.no_grad():
            e = torch.nn.functional.normalize(model.encode_image(torch.stack([tf(h) for h in halves]).cuda()).float(), dim=-1)
        s = (e @ t).tolist(); calls.append("left" if s[0] > s[1] else "right")
    A[f"{tag}_call"] = calls
    print(tag, "done", flush=True)
A.to_csv("fh_b.csv", index=False)
