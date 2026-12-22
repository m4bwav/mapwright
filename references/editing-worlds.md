# Editing a world

`MPW edit WORLD ACTION POINT [POINT ...] --out NEW` (1.15.0) changes the ground, the coast or a river of a world folder, then reruns what depends on it and reports the changes. WORLD is generated or imported. A region is zoomed from its world: edit the world, then `remake` the region.

A point is `x,y` in map units, 0 to 1000 along the longer side, y down, as in `zoom --window`. It can also be the name of a place on the map. Several points make a line. With `--fill` they are an outline.

**A page to draw on** (1.32.0): `serve world --edit --out world2 --open`. The person drags a line, clicks a spot or outlines an area over the map, sets height and reach, and presses Apply; the page runs the same edit, shows the report and redraws. Offer it when someone wants to try things out or cannot give coordinates. It runs until stopped, so start it in the background, give the person the printed address, and read what they did with `edit world2 list`. Undo on the page takes off only what was done in this sitting. The points are also a text box, so town names and typed points work there too.

A GeoJSON file can stand in for the points: `edit world land plan.geojson --reach 20 --out world2` (1.17.0). Open the world's `features.geojson` in QGIS or another GIS, draw points, lines or outlines over it without reprojecting, and save them. Every shape becomes one edit; an outline is filled.

| Action | `--by` | `--reach`, each side of the points | What it does |
|---|---|---|---|
| `raise` | metres at the crest | 60 | A range or a hill. Land only. `--keep-rivers`: rivers cut through instead of being turned |
| `lower` | metres | 60 | Lower ground. Land stays land |
| `land` | - | 30 | New land: an island, a land bridge, a filled bay |
| `sea` | - | 30 | New sea: a strait, a bay |
| `coast` | map units, plus is out to sea, minus is inland | 80 along the coast | Moves the coast near the points |
| `river` | - | - | From the river nearest to the first point, along the line. Away from any river it is a new spring. If the line ends on dry land the water finds its own way |
| `undo [N]` | - | - | Takes the last N edits off |
| `list` | - | - | Prints the edits |

```sh
python scripts/mpw.py edit world coast 420,430 --by 60 --reach 170 --out world2
python scripts/mpw.py edit world2 raise 210,170 330,250 430,240 --by 2600 --reach 50 --in-place
python scripts/mpw.py edit world2 river 325,330 250,320 170,330 170,400 --in-place
python scripts/mpw.py edit world2 undo --in-place
```

## What reruns and what stays

- The recipe keeps the edits in a list. Each run makes the first world again and plays the list over it, so undo is exact and `check` works. The source folder is not touched unless you say `--in-place`.
- Water reruns. A river holds its bed while the bed still runs downhill. A river that ended at the old coast runs on across new land. Hollows are filled; `--lakes` lets water stand in them.
- Climate reruns. Only rows of the map with changed ground or water can change, because wind blows along them.
- Towns keep their place, rank and name unless they are under water. New towns come only on new land, as many as its size holds. A town that lost its river keeps its name; the report lists it.
- Roads are routed again. Seas, ranges, rivers and lakes keep their names while part of them is left.

## Limits

- Erosion does not run again. A raised range has a rounded crest with some roughness, not carved valleys. `zoom` adds detail.
- Water does not run uphill. A river line that ends higher than it starts is refused. A line through a hill is cut, and the report gives the depth.
- An edit smaller than one map cell does nothing. A world of 5,000 cells has cells of 14 units; make worlds you want to edit with `--cells 12000` or more.
- Maps made from the world do not follow by themselves. `remake region` (1.18.0) makes a folder again from its recipe, so a region, a realm map or a plate map follows its edited world. `remake region --parent world2` makes it from another folder. Drawings and other files the recipe did not make stay the old ones, and the command names them.
