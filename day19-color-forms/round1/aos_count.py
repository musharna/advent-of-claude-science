"""Count probe: AOS OrchidPro awards per species (one BasicSearch page per species, 3-5 s apart), and how many
carry a form word in the epithet. Writes aos_counts.json. No photos fetched."""
import sys, os, json, time, random, re, collections, signal
sys.path.insert(0, os.path.expanduser("~/advent-work/purpurata-forms/scripts")); import aos_client as a
SP = ["Cattleya walkeriana", "Cattleya labiata", "Cattleya trianae", "Cattleya lueddemanniana", "Cattleya warneri",
      "Cattleya percivaliana", "Cattleya maxima", "Cattleya mossiae", "Cattleya lobata", "Cattleya gaskelliana",
      "Cattleya anceps", "Cattleya warscewiczii", "Cattleya loddigesii", "Cattleya leopoldii", "Cattleya jenmanii",
      "Cattleya guttata", "Phalaenopsis violacea", "Phalaenopsis pulcherrima", "Phalaenopsis bellina",
      "Phalaenopsis equestris"]
FORM = re.compile(r"\b(alba|semi-?alba|coerulea|caerulea|concolor|rubra|flammea|flamea|suave|tipo|typica|vinicolor|striata|aquinii|amesiana|werkhauser\w*|delicata|carnea|perola|indigo)\b", re.I)
if __name__ == "__main__":
    signal.signal(signal.SIGALRM, lambda *_: (sys.stderr.write("aborting: walltime guard\n"), sys.exit(2))); signal.alarm(900)
    s = a.session(); out = {}
    for sp in SP:
        time.sleep(random.uniform(3, 5))
        j = a.basic_search(s, sp, size=500)
        rows, tot = j["Data"]["Data"], j["Data"]["Total"]
        assert len(rows) == tot or len(rows) == 500, (sp, len(rows), tot)
        ep = sp.split()[1]
        mine = [r for r in rows if not r.get("Hybrid") and (r.get("Epithet") or "").lower().startswith(ep)]
        forms = collections.Counter(m.group(1).lower() for r in mine for m in [FORM.search(r.get("Epithet") or "")] if m)
        out[sp] = dict(total=tot, page=len(rows), species_awards=len(mine), form_awards=sum(forms.values()), forms=dict(forms))
        print(sp, out[sp], flush=True)
    json.dump(out, open("aos_counts.json", "w"), indent=1)
