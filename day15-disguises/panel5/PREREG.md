# False heads: bars set 2026-12-13 before any photo is fetched or labeled

Photos: fetch5.py, 30 per taxon (4 false-head hairstreak taxa, 4 relatives; panel5.py), adult, rules as panel4.
Labels, before any model is run: for each photo, which end of the image the true head is at: left, right, or
unusable (head toward or away from the camera, wings open flat, several animals, head hidden). Two independent passes
(Claude in this session; a fresh subagent), blind to each other and to model outputs, with species shown. Photos
where both say the same left or right are scored; the agreement rate is reported.
Models (each gives left or right):
 a. Qwen2.5-VL-3B: "Which side of the image is the butterfly's head on? Answer left or right." (first-word odds)
 b. CLIP ViT-L/14 and BioCLIP 2: the butterfly box (SAM 3 "butterfly", best instance; whole image if none) cut in
    left and right halves; the half closer to "a photo of a butterfly's head" is the call.
 c. SAM 3 "butterfly head": best instance's box center left or right of the butterfly box center.
Wrong = call differs from the label. Per model: gate = relatives wrong <= 25%; fooled = false-head minus relative
wrong rate, 95% CI low > 10 points (resample taxa, then photos).

## Addendum 2026-12-14, after the first scoring (not part of the planned test)
Deviation: both label passes were done by fresh subagents, not one by this session.
Qwen's first-word odds were invalid: "left"/"right" got ~6e-5 of the first-token probability. Rerun: Qwen writes up to
24 tokens to the same question; the call is "left" or "right" if exactly one of the two words appears, else no call.
The same question is also asked on each photo mirrored left-right; a call that does not flip with the mirror is
reported as inconsistent. Same bars as above, reported as an unplanned test.
