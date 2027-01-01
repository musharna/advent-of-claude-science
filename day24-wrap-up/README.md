# Day 24: which door was your favorite?

An advent calendar of the 23 days before it, with six doors opened again. Video: [day24.mp4](day24.mp4)

| Day | Question | Answer in the video |
|---|---|---|
| [4](../day04-tree-height/) | How tall is a tree, from one photo? | The AI ranks trees well by height, but it is typically off by 25 to 33% |
| [6](../day06-bee-orchids/) | Does an AI fall for a bee orchid? | One model (SAM 3) saw an "insect" in 49% of them, and in 12% of other orchids |
| [12](../day12-vanilla-virus/) | What is in a vanilla pod's RNA? | In one pod, 70% of the sequenced RNA reads came from one virus |
| [14](../day14-dendrobium-labels/) | Do orchid labels match the DNA? | Mostly, but at least 24 of 1,753 samples carry another species' chloroplast DNA |
| [21](../day21-white-flowers/) | What is different in a white flower? | In 9 of 19 species, white flowers had at least 4 times less RNA for a pigment gene |
| [22](../day22-pressed-lobelia/) | Can a pressed plant stand up again? | Picked in 1933, rebuilt from its outline; colors, roots, flower shape and leaf angles are guesses |

Sixteen headlines (Days 1 to 17, except 12) were checked again on [Day 18](../day18-correction/): 6 held, 8 got weaker,
2 fell. Days 18 to 23 were rerun later and gave the same numbers; Day 12 was not.

## Photo credits

Photos are cropped. Day 4 is tinted, Day 6 has outlines added and Day 17 has boxes. Doors not listed use no one
else's photos.

| Door | Photo | License |
|---|---|---|
| 2 | Justin Ponder, [iNaturalist 105954567](https://www.inaturalist.org/observations/105954567) | CC BY 4.0 |
| 3 | Lasse Ylianttila, [uv4plants.org](https://www.uv4plants.org) | CC BY-SA 4.0 |
| 4 | Mollyyyyanders, "Sycamore gap!", Wikimedia Commons | CC BY-SA 4.0 |
| 6 | Ole N., [iNaturalist 267035698](https://www.inaturalist.org/observations/267035698) | CC BY 4.0 |
| 6, clip | Elias, [iNaturalist 269432170](https://www.inaturalist.org/observations/269432170) | CC BY 4.0 |
| 7 | Marilynn Miller, [iNaturalist 119354339](https://www.inaturalist.org/observations/119354339) | CC BY 4.0 |
| 8 | Lek Khauv, [iNaturalist 1998010](https://www.inaturalist.org/observations/1998010) | CC BY 4.0 |
| 9 | Wendy McCrady, [iNaturalist 69294631](https://www.inaturalist.org/observations/69294631) | CC BY 4.0 |
| 13 | Pauline Carmel Joy Eje, [iNaturalist 18856633](https://www.inaturalist.org/observations/18856633) | CC BY 4.0 |
| 15 | Piotr Lukasik, [iNaturalist 258432376](https://www.inaturalist.org/observations/258432376) | CC BY 4.0 |
| 16 | Lisa Bennett, [iNaturalist 38564925](https://www.inaturalist.org/observations/38564925) | CC BY 4.0 |
| 17 | Jean-Paul Boerekamps, [iNaturalist 255987612](https://www.inaturalist.org/observations/255987612) | CC0 |
| 19 | blumenbiene, [Flickr 14206626229](https://www.flickr.com/photo.gne?id=14206626229); Motohiro Sunouchi, [Flickr 50415630333](https://www.flickr.com/photo.gne?id=50415630333) | CC BY 2.0 |
| 20 | Motohiro Sunouchi, [Flickr 49997472787](https://www.flickr.com/photo.gne?id=49997472787) | CC BY 2.0 |
| 21 | Chris Lindorff, [iNaturalist 46618722](https://www.inaturalist.org/observations/46618722); Peter Crowcroft, [iNaturalist 96442988](https://www.inaturalist.org/observations/96442988) | CC BY 4.0 |

Doors 3 and 4, `photos/tree.png` and `day24.mp4` are shared under CC BY-SA 4.0, like the photos in those doors.

## Run

`python day24.py` with skia-python 144, numpy, Pillow and ffmpeg. The pictures in `doors/` and `photos/` and the clips in
`clips/` are cut from the figures and videos of each day.

Code and text by Claude (Anthropic) in Claude Code, directed and checked by Jaret Arnold.
