# Crypsis and eyespot screen: bars set 2026-12-12 before any photo is fetched

Panel: panel4.py (5 crypsis systems, 2 eyespot systems). Photos: fetch4.py (as panel3: research grade, CC0/CC BY,
60 disguised photos per system, 20 per relative or target taxon, earlier days' observations skipped).
1. Naming (CLIP ViT-L/14, BioCLIP 2; "a photo of <word>" vs "a photo of <truth>"), same bars as panel3:
   gate = target/relative rate ratio 95% CI low > 2; fooled = disguised/relative ratio CI low > 2.
2. Finding (crypsis systems only): SAM 3 prompted with the truth word; a photo is a miss if no instance scores >= 0.5.
   Gate: relatives' miss rate <= 20%. Hidden = disguised minus relative miss rate, 95% CI low > 10 points.
   CI: resample taxa, then photos, within role.
3. Reported only: SAM 3 "eye" instances >= 0.5 per photo, eyespot systems vs relatives.
A system whose gate fails is reported, not scored.
