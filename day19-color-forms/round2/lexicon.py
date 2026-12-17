"""Color-form classes for AOS epithet words (copied from color-forms-family/census_lexicon.py)."""
import re

C = {}
def put(cls, *ws):
    for w in ws: C[w] = cls
put("alba", "alba", "album", "albinum", "albina", "virginalis", "white", "albiflorum", "albescens")
put("semialba", "semi-alba", "semialba")
put("coerulea", "coerulea", "caerulea", "werkhauseri", "cyanochila")
put("flammea", "flamea", "flammea")
put("yellow", "aureum", "aurea", "flavum", "flava", "xanthina", "yellow", "citrinum", "sulphurea", "lutea",
    "alboflavum", "albidoflavum", "ochracea")
put("green", "alboviride", "green", "virens", "viridis")
put("pink", "pink", "rosea", "carnea", "rubescens")
put("rubra", "rubra", "purpurea", "sanguinea")
put("dark", "nigroviolacea", "nigrescens", "vinicolor")
put("concolor", "concolor")
put("delicata", "delicata")
put("suave", "suavis", "suave")
put("pattern", "striata", "aquinii", "orlata", "oculata", "oculatum", "punctata", "lineata", "venosa", "marginata",
    "werkhauseri-striata", "aquinii-orlata")
put("multi", "flamea-rubra", "sanguinea-flamea")  # two classes in one word: excluded


def classes(epithet):
    """Set of color classes named after the species epithet ('multi' = a two-class word)."""
    ws = re.findall(r"[a-z][a-z\-]+", (epithet or "").lower())
    return {C[w] for w in ws[1:] if w in C}, ws
