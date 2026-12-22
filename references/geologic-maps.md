# Geologic maps

How mapwright draws geologic maps, and what a reader expects from one. Load this before `gen geology` or `gen tectonic`.

## The four views

| View | Command | File | What it shows |
|---|---|---|---|
| Bedrock geologic map | `gen geology` | `map.svg` | Units where they reach the surface, contacts, a fault, strike and dip symbols, line of section |
| Cross-section | `gen geology` | `section.svg` (also under the map) | The units below the line A-A', with vertical exaggeration stated |
| Stratigraphic column | `gen geology` | right of `map.svg` | Units oldest at the bottom, symbol, period, rock and thickness |
| Block diagram | `gen geology` | `block.svg`, `block.obj` | The land surface coloured by unit with two cut faces showing the layers |
| Plate tectonic map | `gen tectonic --parent WORLD` | `map.svg` | Plates, convergent, divergent and transform boundaries, subduction teeth, arc volcanoes, plate motion |
| Plates drawn by hand | `gen tectonic --parent WORLD --boundary "KIND:X,Y X,Y"`, or `serve WORLD --plates` | `map.svg`, `tectonic.json` | The same, from lines you draw (1.40.0) |
| Plates fitted to a map | `gen tectonic --parent IMPORTED [--plates N]`, or `--fit` on a generated world | `map.svg`, `tectonic.json` | The same, but worked out from the land as drawn (1.14.0) |

## How the geology is made

It is a model, not a picture. Layers of set thickness (35 to 110 m) are stacked oldest at the bottom, then folded (a sine fold with a set axis, wavelength and plunge), tilted, and offset across one straight fault. A granite pluton cuts them, and alluvium fills the river valley. The land surface (noise plus a meandering valley) cuts this stack. Each map cell shows the youngest unit whose base lies below the surface there.

Because of that, the map obeys the rules a geologist reads:

- Superposition: younger units lie on older ones in every section column.
- The rule of Vs: contacts bend where they cross the valley.
- A fault offsets contacts; U and D mark the up-thrown and down-thrown sides.
- Strike and dip come from the slope of the folded surface at that spot, not from a random number.

## Conventions used

- Colours: the CGMW (Commission for the Geological Map of the World) period colours, which USGS maps also use. Quaternary alluvium is pale yellow; the intrusion is pink.
- Unit symbols: period letter plus the first letter of the rock (Ds = Devonian shale). USGS uses the same pattern (FGDC Digital Cartographic Standard for Geologic Map Symbolization, 2006).
- Patterns: dots for sandstone and chert, circles for conglomerate, bricks for limestone and dolomite, dashes for shale, mudstone and siltstone, crosses for granite. These follow the FGDC lithologic patterns loosely; they are not the exact FGDC pattern numbers.
- Strike and dip: a long line along strike, a short tick toward the dip, the dip in degrees beside it.
- Tectonic map: teeth on the overriding plate point toward it, as on USGS and textbook maps. Only an oceanic plate subducts under a continent; between two oceanic plates the higher-numbered one subducts (a fixed, stated rule, not physics).

## Proof bars

`MPW check DIR` on a geology folder: every cell is one legend unit and every legend unit is on the map; units in age order in their period's colour; superposition with no gaps down every section column; the section's top unit matches the map along A-A'; strike and dip within 0.5 degrees of the folded surface; the fault offsets contacts; byte-identical regeneration of all six files. On a tectonic folder: one plate per cell, counts add up, boundaries typed and only oceanic plates subduct under continents, volcanoes on the overriding plate, byte-identical regeneration.

## 3D maps: hand to polywright

`block.obj` is the block as a mesh in metres (x east, y up, z south, vertical exaggeration applied) with a colour per vertex by unit. For anything past a quick look, hand it to polywright: polywright-blender to light, texture and render it, polywright-print to make a printable model (solid, flat base), polywright-finish for a game-ready asset. The same goes for any 3D map from mapwright: `export -o t.obj` for worlds and regions, `block.obj` for geology. mapwright makes the map data; polywright makes the 3D object.

## Sources

- FGDC Digital Cartographic Standard for Geologic Map Symbolization (FGDC-STD-013-2006), USGS.
- CGMW, International Chronostratigraphic Chart colours; ICS chart 2023/09 for period base ages.
- Lisle, Geological Structures and Maps (rule of Vs, strike and dip, section drawing).
- Plate boundary symbols: USGS "This Dynamic Planet" map.

## Plates fitted to the land (1.14.0)

Plates drawn by hand are the third way (1.40.0), see Plates drawn by hand below. An imported map has no plates of its own. `gen tectonic` then finds plates that would explain what is drawn:

1. Mountain belts, coasts with mountains behind them, curved island chains and the middle of open seas count as signs of a boundary.
2. Plates grow between those signs. Boundaries with few signs along them are dropped.
3. Each plate gets one motion, chosen so that boundaries at mountains close and boundaries in mid-sea open.
4. The kind of each boundary is read from the two motions. Teeth stand on the upper plate; teeth on both sides mean two continents collide.

- `--plates N` (2 to 14) sets the number. `--seed` gives another answer. `--no-fit` draws the seed's plates instead.
- `tectonic.json` holds the plates with their velocities, each boundary with its kind, crust and speed, and `fit.explained`: the share of the high ground, and of all land, within 100 units of a closing boundary.
- Say to the reader that this is one plausible answer. Tested on 12 generated worlds whose plates were hidden from it, the closing boundaries agree with the true ones at F1 0.60 within 70 units of 1000, against 0.34 for plates of another seed (TESTS.md T-20261221-10).
- A map without heights and without marked mountains gives little to go on: 0.37 to 0.50 against 0.30 to 0.35. Mark the mountains at import (`--mountain-colour`, `--mountain-box`) first: 0.66 to 0.69.
- Peaks drawn on a picture are found by shape since 1.19.0, and that is enough: over 22 worlds the fit scores 0.31 to 0.32 within 40 units against 0.19 to 0.22 by chance, better than chance on 18. A bare coast stays near chance. Taking the middle of the land for high ground won on 12 worlds (0.29 against 0.19) and not on 10 others (0.21 against 0.22), so it was left out.
- The map is taken as flat, plates shift but do not turn, and nothing is said about the past.

## Plates drawn by hand

`MPW gen tectonic --parent WORLD --out DIR --boundary "closing:640,40 650,200 530,560" --boundary "parting:30,480 490,600"` (1.40.0), or `--lines FILE.geojson` with LineStrings or rings whose `kind` is closing, parting or sliding. Coordinates are map units, y down; a GeoJSON uses the metres of features.geojson. Without a kind the land decides, as in the fit. `MPW serve WORLD --plates --out DIR --open` is the same with a mouse, and it can start from fitted plates.

- An end within 60 units of another line or the edge is joined to it. One further off is carried straight on until it meets something. The command names each stretch it added: pass that on.
- A tail that has run over another line stays loose and parts nothing. Enclosed scraps under 0.3 percent of the map join the plate beside them.
- Each plate gets one motion, searched for so that most of the lines are the kind asked for. The kinds on the map follow from the motions, never the other way round.
- A line that is another kind along more than 30 percent of its length is reported. "It turns too much" is certain: a plate moves one way, so a ring cannot close on every side. "No motion was found" is the result of a search and not a proof. The usual cure is one more line, so that the plate on the far side is a plate of its own.
- Plates shift and do not turn, the land does not change, and which side goes under follows from where land lies by the boundary.
