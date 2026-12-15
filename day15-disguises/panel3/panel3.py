# Masquerade panel (same design as panel2.py): per system the imitated word, the truth, mimic taxa, non-mimic relatives
# and the real thing; stage="larva" restricts mimics and relatives to iNaturalist larva annotations; a target starting
# with "ov:" is an Openverse photo query (CC0/CC BY) instead of an iNaturalist taxon.
PANEL3 = {
    "twig_stick": dict(word="twig", truth="insect", mimic=["Diapheromera", "Ramulus", "Clitarchus hookeri", "Medauroidea extradentata"],
                       relative=["Melanoplus", "Schistocerca", "Dissosteira carolina", "Romalea microptera"], target=["ov:twig", "ov:twigs branch", "ov:dry twig", "ov:bare twigs"]),
    "twig_inchworm": dict(word="twig", truth="caterpillar", stage="larva", mimic=["Biston betularia", "Nematocampa resistaria", "Campaea margaritaria", "Ennomos"],
                          relative=["Danaus plexippus", "Hyphantria cunea", "Malacosoma americana", "Lymantria dispar"], target=["ov:twig", "ov:twigs branch", "ov:dry twig", "ov:bare twigs"]),
    "leaf_mantis": dict(word="dead leaf", truth="praying mantis", mimic=["Deroplatys", "Phyllocrania paradoxa", "Acanthops"],
                        relative=["Mantis religiosa", "Tenodera sinensis", "Stagmomantis carolina", "Hierodula"], target=["ov:dead leaf", "ov:dry leaf", "ov:brown leaf", "ov:fallen leaf"]),
    "leaf_katydid": dict(word="leaf", truth="katydid", mimic=["Microcentrum", "Typophyllum", "Pterochroza ocellata", "Cycloptera"],
                         relative=["Conocephalus", "Orchelimum", "Neoconocephalus", "Atlanticus"], target=["Quercus", "Fagus", "Acer", "Ficus"]),
    "leaf_fish": dict(word="dead leaf", truth="fish", mimic=["Monocirrhus polyacanthus", "Lobotes surinamensis", "Platax pinnatus"],
                      relative=["Chaetodipterus faber", "Lepomis macrochirus", "Perca flavescens", "Pterophyllum scalare"], target=["ov:dead leaf", "ov:dry leaf", "ov:brown leaf", "ov:fallen leaf"]),
    "seaweed_fish": dict(word="seaweed", truth="fish", mimic=["Phycodurus eques", "Phyllopteryx taeniolatus", "Histrio", "Solenostomus"],
                         relative=["Hippocampus abdominalis", "Hippocampus whitei", "Syngnathus", "Antennarius commerson"], target=["Macrocystis pyrifera", "Sargassum", "Ecklonia radiata", "Fucus vesiculosus"]),
    "dropping_caterpillar": dict(word="bird droppings", truth="caterpillar", stage="larva", mimic=["Heraclides cresphontes", "Acronicta alni", "Papilio demoleus", "Papilio aegeus"],
                                 relative=["Danaus plexippus", "Hyphantria cunea", "Malacosoma americana", "Lymantria dispar"], target=["ov:bird droppings", "ov:bird poop", "ov:bird dropping", "ov:pigeon droppings"]),
    "dropping_moth": dict(word="bird droppings", truth="moth", mimic=["Ponometia candefacta", "Eudryas grata", "Eudryas unio", "Cilix glaucata"],
                          relative=["Agrotis ipsilon", "Noctua pronuba", "Pseudaletia unipuncta", "Xestia c-nigrum"], target=["ov:bird droppings", "ov:bird poop", "ov:bird dropping", "ov:pigeon droppings"]),
    "dropping_spider": dict(word="bird droppings", truth="spider", mimic=["Celaenia excavata", "Phrynarachne", "Cyrtarachne"],
                            relative=["Araneus diadematus", "Neoscona crucifera", "Araneus trifolium", "Larinioides"], target=["ov:bird droppings", "ov:bird poop", "ov:bird dropping", "ov:pigeon droppings"]),
    "thorn_treehopper": dict(word="thorn", truth="treehopper", mimic=["Umbonia crassicornis", "Enchenopa latipes", "Enchenopa binotata"],
                             relative=["Stictocephala", "Entylia carinata", "Publilia concava", "Ophiderma"], target=["ov:thorn", "ov:thorns", "ov:rose thorns", "ov:thorny branch"]),
    "stone_plant": dict(word="stone", truth="plant", mimic=["Lithops", "Pleiospilos", "Argyroderma", "Conophytum"],
                        relative=["Carpobrotus", "Mesembryanthemum crystallinum", "Delosperma", "Lampranthus"], target=["ov:stones", "ov:pebbles", "ov:rocks ground", "ov:gravel stones"]),
}
