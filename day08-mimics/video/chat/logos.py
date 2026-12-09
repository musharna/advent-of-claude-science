# Round logo avatars for the four models (logos: Meta and OpenAI from LobeHub icons, Qwen from LobeHub,
# Imageomics badge from its Hugging Face avatar). logo(name, d) -> (RGB image, L mask), d x d, white disc + ring.
import os
HERE = os.path.dirname(os.path.abspath(__file__))
from functools import lru_cache
from PIL import Image, ImageDraw
L = os.path.join(HERE, "logos")
SRC = {"SAM 3": ("meta_lobe.png", 0.78, None), "Qwen2.5-VL": ("qwen.png", 0.66, None),
       "BioCLIP 2": ("imageomics.jpg", 1.0, (40, 52, 160, 172)), "CLIP": ("openai_lobe.png", 0.70, None)}
COLOR = {"SAM 3": (0, 100, 224), "Qwen2.5-VL": (80, 70, 230), "BioCLIP 2": (104, 128, 36), "CLIP": (20, 20, 20)}
TAG = {"SAM 3": "Meta · finds objects", "Qwen2.5-VL": "Alibaba · chat model", "BioCLIP 2": "Imageomics · biology model",
       "CLIP": "OpenAI · image-text model"}


@lru_cache(None)
def logo(name, d):
    f, scale, box = SRC[name]
    s = d * 4
    out = Image.new("RGB", (s, s), (255, 255, 255))
    im = Image.open(f"{L}/{f}").convert("RGBA")
    if box:
        im = im.crop(box)
    inner = int(s * scale)
    im = im.resize((inner, inner), Image.LANCZOS)
    out.paste(im, ((s - inner) // 2, (s - inner) // 2), im)
    dr = ImageDraw.Draw(out)
    dr.ellipse([2, 2, s - 3, s - 3], outline=(225, 225, 228), width=max(2, s // 40))
    m = Image.new("L", (s, s), 0)
    ImageDraw.Draw(m).ellipse([0, 0, s - 1, s - 1], fill=255)
    return out.resize((d, d), Image.LANCZOS), m.resize((d, d), Image.LANCZOS)
