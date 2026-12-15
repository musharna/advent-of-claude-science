# Crypsis and eyespot panel (same design as panel3.py): per system the background or imitated word, the truth, disguised
# taxa, conspicuous relatives and the real thing; stage="adult" restricts animals to iNaturalist adult annotations;
# a target starting with "ov:" is an Openverse photo query (CC0/CC BY). kind: crypsis (blend in) or eyespot.
PANEL4 = {
    "bark_moth": dict(kind="crypsis", word="tree bark", truth="moth", stage="adult",
                      mimic=["Catocala", "Biston betularia", "Alcis repandata", "Phigalia titea"],
                      relative=["Utetheisa ornatrix", "Hypercompe scribonia", "Arctia caja", "Callimorpha dominula"],
                      target=["ov:tree bark", "ov:bark texture", "ov:oak bark", "ov:tree trunk bark"]),
    "bark_gecko": dict(kind="crypsis", word="tree bark", truth="gecko", mimic=["Uroplatus"],
                       relative=["Phelsuma"], target=["ov:tree bark", "ov:bark texture", "ov:oak bark", "ov:tree trunk bark"]),
    "rock_fish": dict(kind="crypsis", word="rocks", truth="fish", mimic=["Synanceia", "Scorpaenopsis", "Inimicus"],
                      relative=["Pterois", "Dendrochirus"], target=["ov:underwater rocks", "ov:reef rocks", "ov:rocky seabed", "ov:rocks underwater"]),
    "coral_seahorse": dict(kind="crypsis", word="coral", truth="seahorse",
                           mimic=["Hippocampus bargibanti", "Hippocampus denise", "Hippocampus pontohi"],
                           relative=["Hippocampus kuda", "Hippocampus erectus", "Hippocampus reidi"],
                           target=["Muricella", "Annella", "Gorgonia", "Melithaea"]),
    "glass_butterfly": dict(kind="crypsis", word="leaves", truth="butterfly", stage="adult",
                            mimic=["Greta", "Oleria", "Pseudoscada", "Cithaerias"],
                            relative=["Mechanitis", "Melinaea", "Hypothyris", "Tithorea"],
                            target=["ov:green leaves", "ov:leaves", "ov:foliage", "ov:leaves close up"]),
    "eyespot_moth": dict(kind="eyespot", word="eyes", truth="moth", stage="adult", mimic=["Automeris io", "Automeris"],
                         relative=["Dryocampa rubicunda", "Anisota", "Citheronia regalis", "Eacles imperialis"],
                         target=["ov:owl eyes", "ov:eyes close up", "ov:animal eyes", "ov:cat eyes"]),
    "eyespot_butterfly": dict(kind="eyespot", word="eyes", truth="butterfly", stage="adult", mimic=["Aglais io"],
                              relative=["Aglais urticae", "Vanessa atalanta", "Nymphalis antiopa", "Polygonia c-album"],
                              target=["ov:owl eyes", "ov:eyes close up", "ov:animal eyes", "ov:cat eyes"]),
}
