# Geologic maps

How mapwright draws geologic maps, and what a reader expects from one. Load this before `gen geology`, `gen tectonic` or `gen drift`.

## The views

| View | Command | File | What it shows |
|---|---|---|---|
| Bedrock geologic map | `gen geology` | `map.svg` | Units where they reach the surface, contacts, a fault, strike and dip symbols, line of section |
| Cross-section | `gen geology` | `section.svg` (also under the map) | The units below the line A-A', with vertical exaggeration stated |
| Stratigraphic column | `gen geology` | right of `map.svg` | Units oldest at the bottom, symbol, period, rock and thickness |
| Block diagram | `gen geology` | `block.svg`, `block.obj` | The land surface coloured by unit with two cut faces showing the layers |
| Plate tectonic map | `gen tectonic --parent WORLD` | `map.svg` | Plates, convergent, divergent and transform boundaries, subduction teeth, arc volcanoes, plate motion |
| Plates drawn by hand | `gen tectonic --parent WORLD --boundary "KIND:X,Y X,Y"`, or `serve WORLD --plates` | `map.svg`, `tectonic.json` | The same, from lines you draw (1.40.0) |
| Plates fitted to a map | `gen tectonic --parent IMPORTED [--plates N]`, or `--fit` on a generated world | `map.svg`, `tectonic.json` | The same, but worked out from the land as drawn (1.14.0) |
| Plates run forward in time | `gen drift --seed N`, or `gen drift --parent WORLD` | a world folder, `history.svg`, `plates.svg`, `history.txt` | A world made by its plates moving, or a map some million years on (1.41.0) |
| Lands put together again | `gen drift --back --parent WORLD` | a world folder, `history.svg`, `plates.svg`, `history.txt` | How the lands of a map may have lain before the seas between them opened (1.42.0) |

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
- The map is taken as flat, plates shift but do not turn, and nothing is said about the past. What the plates would do next is `gen drift`, below, and where the lands may have come from is `gen drift --back`.

## Plates drawn by hand

`MPW gen tectonic --parent WORLD --out DIR --boundary "closing:640,40 650,200 530,560" --boundary "parting:30,480 490,600"` (1.40.0), or `--lines FILE.geojson` with LineStrings or rings whose `kind` is closing, parting or sliding. Coordinates are map units, y down; a GeoJSON uses the metres of features.geojson. Without a kind the land decides, as in the fit. `MPW serve WORLD --plates --out DIR --open` is the same with a mouse, and it can start from fitted plates.

- An end within 60 units of another line or the edge is joined to it. One further off is carried straight on until it meets something. The command names each stretch it added: pass that on.
- A tail that has run over another line stays loose and parts nothing. Enclosed scraps under 0.3 percent of the map join the plate beside them.
- Each plate gets one motion, searched for so that most of the lines are the kind asked for. The kinds on the map follow from the motions, never the other way round.
- A line that is another kind along more than 30 percent of its length is reported. "It turns too much" is certain: a plate moves one way, so a ring cannot close on every side. "No motion was found" is the result of a search and not a proof. The usual cure is one more line, so that the plate on the far side is a plate of its own.
- Plates shift and do not turn, the land does not change, and which side goes under follows from where land lies by the boundary.

## Plates run forward in time

`MPW gen drift --seed N --out DIR [--myr 50] [--speed 5] [--cells 16000] [--lat-top 60 --lat-bottom 0]` (1.41.0) makes a new world. It starts with one large continent about to break up and one or two small ones, and moves the plates.

`MPW gen drift --parent MAP --out NEW [--myr 50] [--speed 5]` starts from a map:

| MAP is | The plates come from |
|---|---|
| a world of `gen world` | the plates it grew from |
| an imported map | plates fitted to its land; each covers at least 6 percent of the map |
| a plate map of `gen tectonic` | that map, so plates can be fitted with `--plates N` or drawn by hand first |
| a drifted world | where its last run stopped |

NEW is an ordinary world folder, so `check`, `render`, `zoom`, `edit`, `gen realms`, `path` and `export` run on it. It also holds:

| File | What it shows |
|---|---|
| `history.svg` | six stages from the start to the end, with the plates and their letters |
| `plates.svg` | the plates at the end, sea floor coloured by age, motion arrows |
| `history.txt` | the story the command prints: which lands tore apart, which met, what went under, why each range stands |
| `drift.json` | the start, the end, every event and the balance of the crust at each step |

Lands and ranges that can still be recognised keep their names. Towns, rivers, climate and roads are worked out again. `gen tectonic --parent NEW` draws the plates of the run in the style of a plate map, `edit` and `names` keep the run and tell the story again.

### How it works

1. The crust lies on the cells of the world. A plate moves as one rigid block by whole cells, so land keeps its shape and nothing blurs. Plates shift and do not turn.
2. Height follows from the crust, which floats. Crust of 35 km stands at sea level. 6 km more of it stand 1 km higher, or 4.2 km under water (densities of 2,750 and 3,300 kg per m3) [D1]. Sea floor is 2.5 km deep when it is new. It sinks with the square root of its age, and more slowly after 40 million years [D2].
3. Where plates part, land is stretched, sinks and breaks. New sea floor fills the gap, shared out so that both sides grow alike.
4. Sea floor goes under land, and older sea floor goes under younger. Behind the trench volcanoes add 1 km3 of crust for each km2 that goes under. Measured arcs give about 0.5 to 1.5 [D3].
5. Where continents meet, half of the crust that overlaps sinks for good, as between India and Asia [D4]. The other half is stacked beside the front. Crust thicker than 70 km spreads sideways: under Tibet it is 60 to 80 km thick [D5].
6. Two continents slow each other down as they crumple, as India did [D6]. They become one plate when half of the smaller one is used up.
7. High ground wears down.
8. The last stage gets ridges along young belts, trenches, valleys, lakes, climate and towns from the code that builds every world.

Three numbers are choices and not measurements: half of the smaller continent (step 6), 80 million years for high ground to lose 63 percent of its height above a plain of 300 m (step 7), and the default 5 cm a year for the fastest plate. They were set so that 20 worlds look right: on average 15 percent of the land above 1,000 m, 6 percent above 2,000 m and 2 percent above 3,000 m, with a mean of 665 m, against 797 m on the Earth with Antarctica and Tibet [D7]. Measured ranges take from 1 to 70 million years and more to wear down [D8]. The median plate of the Earth does about 4 cm a year, and more than 15 for long is suspect [D9].

### Bars and measurements

`check` adds four bars: the crust balances at every step to one part in a million, every plate moved as one block, sea floor is youngest where plates part, and the run made again gives the same files. Measured on many worlds (TESTS.md T-20261222-29):

- Half the time step, or four times the cells, moves the share of land by about 0.2 points on average and 1.1 at most, and the mean height by 7 percent at most.
- The high ground lies nearer to a closing boundary than land in general on 19 of 20 worlds: 690 km against 1,130 km.
- A run of 0 million years gives the coast and the heights of the map back.

### What to tell the reader

- It is a rule of thumb and one plausible future or past among many, not a simulation of the Earth.
- The land changes, so a finished map comes out as another map. The parent stays as it is.
- The map is flat and has an edge. What drifts over it is gone. What comes in is sea, or the land at the edge running out. The command says how far the fastest plate went; a shorter `--myr` keeps more.
- Plates keep their motion until continents collide. No plate breaks up by itself: draw the break with `serve WORLD --plates`, then run that folder on.
- It is meant for maps of a continent or more. A small map is refused with the longest run it can take.

### Sources for the run

The way of working, plates as rigid pieces with crust that is made, lost and stacked in steps of about 2 million years, follows Viitanen 2012 (see [realistic-land.md](realistic-land.md)) and Cortial, Peytavie, Galin and Guérin 2019, Procedural Tectonic Planets, Computer Graphics Forum 38(2), https://doi.org/10.1111/cgf.13614. No code was taken from either.

- D1: Airy's balance, https://en.wikipedia.org/wiki/Isostasy
- D2: Parsons and Sclater 1977, as given in https://en.wikipedia.org/wiki/Seafloor_depth_versus_age
- D3: 33 to 89 km3 for each km of arc in a million years for the Aleutians and 12 to 100 elsewhere, compiled in https://se.copernicus.org/preprints/se-2019-179/se-2019-179.pdf, divided by plates closing at about 6 cm a year
- D4: Ingalls, Rowley, Currie and Colman 2016, Nature Geoscience 9, 848-853, https://doi.org/10.1038/ngeo2806
- D5: https://www.frontiersin.org/articles/10.3389/feart.2022.821497 and https://link.springer.com/doi/10.1007/s11589-009-0021-6
- D6: Copley, Avouac and Royer 2010, JGR 115, B03410: 15 cm a year fell to 4 between 50 and 35 million years ago, https://authors.library.caltech.edu/17952
- D7: Eakins and Sharman 2012, as quoted in https://publications.pik-potsdam.de/pubman/item/item_30443_1/component/file_30444/1-s2.0-S0012821X2400503X-main.pdf
- D8: 1 to 10 million years for the river alone and about six times longer with rebound (Baldwin, Whipple and Tucker 2003); 3 to 70 for flat-topped ranges, https://hal.science/hal-01172307
- D9: Zahirovic and others 2015, https://www.earthbyte.org/Resources/Pdf/Zahirovic_2015_Tectonic_speed_limits_plate_reconstructions.pdf

## Lands put together again

`MPW gen drift --back --parent MAP --out OLD [--myr N | --speed 4] [--guess 2] [--beside "A+B"] [--cut "X,Y X,Y"]` (1.42.0) closes the seas of a map and shows how its lands may have lain as one continent. It is a guess, since a made-up map has no past.

Give it a map of the whole globe when there is one (1.44.0). Then every land is there in full, none is cut by the edge of the map, and the lands move on the ball. See "A map of the whole globe" below. On a map of a region the lands move on the page, and a land that runs off the map is completed beyond its frame (1.45.0). See "Lands that run off the map".

MAP is a world, generated, imported or drifted, or a plate map of one. OLD is an ordinary world folder with the old land on it, so `check`, `render`, `zoom`, `edit` and `export` run on it. The map itself is not changed. Nobody lives on the old land, so it has no towns, roads or realms. The title gives the time, as in "The Seven Reaches, 18 million years ago". The folder also holds:

| File | What it shows |
|---|---|
| `history.svg` | six stages from the old land to the map |
| `plates.svg` | the old land with the coasts of today on it, each land in a colour, beside the same lands today; what is made up is paler |
| `history.txt` | the story the command prints: which sea opened when and how wide it is, which coasts lay side by side and how well they fit, how far each land came and turned |
| `drift.json` | the motion of every land |

### How it works

1. **Pieces.** Every land is a piece. Where two lands hang together by a neck that is narrow against the smaller of them, they are two. A land with less than 3 percent of all land rides with the piece it touches, and so does an island within 250 km. An island further out is taken as younger and is not there yet. With a plate map as MAP, the plates say what the pieces are, so a land can come apart along a line drawn by hand.
2. **Fit.** A piece may shift, and turn by up to 60 degrees. It goes where as much coast as possible lies beside a coast it faces, with little land over land. The idea is that of Bullard, Everett and Smith, who fitted the lands around the Atlantic by computer [B1]. They used the edge of the shelf, since it fits better than the coast. A map seldom shows its shelves, so 150 km are left between the coasts for them. Coasts with mountains behind them count half, because they faced another ocean. A long way and a wide turn count against a fit.
3. **All together.** The best few arrangements are kept while piece after piece is added, and the best one is then adjusted as a whole. An arrangement in which more than 4 percent of the land would have to go through other land on the way is passed over.
4. **Order and time.** Going back, the narrowest sea closes first. The time is the width of the widest sea over the speed: 4 cm a year, about the median plate of the Earth [D9], or what `--speed` says, in whole million years. `--myr` sets the time instead.
5. **Way.** Each part shifts and turns evenly from the old place to the new one.
6. **Ground.** The land keeps the heights of today. Between two pieces lies low ground, since the shelves are land that was stretched when it broke [B2]. Rivers, lakes and climate are worked out again.

`--guess 2` up to `--guess 5` give other arrangements. In each of them at least one pair of neighbours lies clearly otherwise. Some maps have only three or four, and the command says so.

### What people know of the past

The shape of the coasts is all the program goes by. Two options add what a person knows or wants:

- `--beside "Recife+Douala"`: two places that lay side by side, each the name of a town on the map or `x,y` in map units. They come to lie within about 400 km of each other, and the rest is fitted round them. One pair says where a land lay, and a second one far from the first says how it was turned. Give two for each land that must be right.
- `--cut "684,182 705,154 760,190"`: a line along which a land comes apart, so that a part of it moves on its own, such as India from Asia. It runs through the land from sea to sea. A line through a strait sets an island free that would ride with the land beside it (on a whole globe from about 150,000 km2 on). A plate map as MAP says the same for every land at once.

Both can be given as often as needed, or once with `;` between several: `--beside "Recife+Douala; Dakar+Hatteras"`. The story lists each pair with its distance then and now, and says so when a pair could not be had with the rest.

### Lands that run off the map

A map of a region shows a part of its continents. Laid together as they are they would be sections with straight edges, so the rest of each land is made up:

1. **The fit comes first**, by the real coasts alone. Nothing that is made up decides where a land lay.
2. **The coast.** How far a place lies inside the coast is known up to the frame. Beyond it that number is carried on from the places at the rim, each weighted by the inverse square of its distance and followed along its slope close by [B7]. So a coast leaves the map in the direction it had, and a land that is cut along a line closes in about half a circle. The number falls the further out, sooner here than there. A gulf that stays between two lands is closed where one of them can fill it, so one outer coast runs around all of them. Noise then bends that coast, in bends of every length from a third of the map down to a few cells. The small ones are strong beside a ragged coast of your map and weak beside a calm one. No thin arms and no islands are made up.
3. **Which land it is.** The old continent is completed as one and then cut where the lands tore apart. The crack between two lands goes on beyond the frame, with bends and a width that changes, and next to the place where the frame cuts it a land goes on along the coast of its neighbour. So the made-up parts fit each other too. Each part then goes with its land to where that lies today.
4. **The ground.** A range that the frame cuts goes on for some hundred km, gets wider and lower, and comes down to the new coast.
5. **The map.** OLD covers more than MAP, as much as the lands need, with cells of the same size and at most 60,000 of them. No land reaches the edge of that map or a pole.

The pictures draw what is made up paler, with a dashed line where your map ends. The story names the lands that run off and says how much of all land is made up. Another `--seed` gives other coasts there. `--no-beyond` ends each land at the frame. An island that rides with no land is not on the old map, and the picture of today shows it grey.

A picture with a border has a strip of sea along its edge, and so has the `heights.png` of a region made by `gen region`. Where land begins right behind such a strip all along it, the program takes the strip for no coast, and the story says so.

### A map of the whole globe

A map counts as one of the whole globe when it is 360 degrees wide by its shape and its latitudes, and at least 120 degrees high: a picture twice as wide as high with `--lat-top 90 --lat-bottom -90`, open data in degrees, or a save of another generator that covers the world. The steps are the same as above, with these differences:

1. **Cells.** The lands are fitted on cells of one size all over the globe, about 111 km wide, so a land near a pole counts for no more than it is.
2. **Motions.** A land turns about a pole through the middle of the globe, the way atlases of plate motions write it (latitude, longitude, degrees). It keeps its shape and size wherever it goes. `drift.json` holds these poles. When groups of lands part, each group turns about its own pole, found by least squares [B3].
3. **The coast.** The main line of each coast is compared: bays and straits narrower than 200 km are filled, and horns narrower than 400 km are left out, since they are younger than the break as a rule.
4. **Islands.** An island of 120,000 km2 or more rides with the nearest land from up to 2,000 km away, as Madagascar does with Africa. An island that would lie under another land at the break, or that is too far out, is left out of the old map. The globe of today shows it without a colour.
5. **The old map.** OLD is a map of the whole globe too. Its middle meridian is chosen so that the edge of the map cuts as little land as possible.
6. **Pictures.** `plates.svg` shows the old lands from above their middle, beside the globe of today, and `history.svg` shows six ovals. Both views keep areas true (Lambert's azimuthal and Hammer's [B4]). A map of the world draws a coast near a pole out into long steps from west to east, so the pictures smooth it there, by a way that does not shrink the land [B6].

### Bars and measurements

`check` adds four bars, and a fifth on a map of a region whose lands were completed. The four: every land lies in the old one with its shape and size, at most 5 percent of the land lies over other land at any stage, at least 90 percent of the land is one piece, and the run made again ends with the map of today and gives the same files. The fifth: inside its frame the wider map is your map, so 99.9 percent of the cells off the coasts and the frame are land or sea as before. Measured (TESTS.md T-20261222-30):

- **The Earth.** The lands around the Atlantic, taken from open coast data with the commands alone, close as they do in every atlas. South America comes to lie 236 km from its published place [B1] and turns by the published 30 degrees. No motion on a flat map gets nearer than 210 km, because the published one is a turn on a globe.
- **Worlds with a hidden past.** In 48 worlds of `gen drift` 114 pairs of lands had torn apart. 80 of them (70 percent) came back to within 300 km of where they had been, 143 km in the median. Pushing every land straight to the others does that for 25 pairs (22 percent), with 731 km in the median.
- **By eye.** Eight maps drawn by lot were shown both ways, fitted and pushed, to judges who did not know which was which. All 16 verdicts went to the fit.
- About 3 to 6 seconds at 16,000 cells, and about 11 at 60,000.

On the whole globe (TESTS.md T-20261222-32):

- **Globes with a known past.** Lands were torn along wavy lines and moved round the globe. Of 326 pairs that had touched, 285 (87 percent) come back to within 300 km of where they lay, 169 km in the median. Pushing every land straight to the others does that for 1 pair. All lands together, 97 percent of the ground lies right; on 37 of 48 globes every land does.
- **The Earth, coasts alone.** South America goes beside Africa, 520 km from its published place. The other lands do not find theirs: too many coasts of the Earth have changed since. This is what to expect of any map without hints.
- **The Earth with ten pairs of places and two cuts.** The old continent of every atlas. Over all lands the ground lies 430 km from its published place 200 million years ago [B5], and 2,980 km if the lands had never moved.
- About 10 to 20 seconds at 16,000 cells, 20 to 45 at 40,000.

On maps of a region (TESTS.md T-20261223-1):

- **Maps cut out of worlds that are known in full.** All 48 together, the made-up land is as large as the real one (0.99 times), and 62 percent of it stands where there is land. On half of the maps it is between 0.58 and 1.4 times as large. So the picture shows how whole continents may have lain together, not what is there.
- **By eye.** Thirteen maps were shown with their lands completed and with the lands cut at the frame, to a judge who did not know which was which. All 13 verdicts went to the completed ones.
- **How much is made up.** On these maps 10 to 65 percent of all land, 41 percent on the map of the Atlantic. The more of its continents a map shows, the less.
- About 13 seconds at 16,000 cells, 5 with `--no-beyond`.

### What to tell the reader

- It is one guess among many. The coasts of a made-up map fit by chance, unless somebody drew them to fit. Lands made of noise, such as those of `gen planet`, have no common past at all: their coasts meet mostly at points, with seas between.
- Coasts do not tell which lands came from elsewhere. A continent that ran into the others later is laid beside them all the same. With a plate map as MAP, lands that hang together today stay together unless their plates close.
- Mountains stay on their land, also those that rose after the break.
- A map of a region is flat. A projection that stretches the lands far from the equator spoils their fit, so give it one that keeps shapes well. A map of the whole globe has to be the plain one, with even steps of latitude and longitude (`project` makes it from others).
- What lies beyond the frame of a map of a region is made up: the pale parts are one way the lands may go on, not what is there. When the person has the wider map, use that one.
- For a world made by `gen drift --seed`, the real past is in its own `history.svg`.

### Sources for the way back

No published method was found that rebuilds an old continent from the coasts of a map by itself, so steps 1, 3 and 4 are choices of this project, set on the measurements above.

- B1: Bullard, Everett and Smith 1965, The fit of the continents around the Atlantic, Philosophical Transactions of the Royal Society A 258 (1088), 41-51, https://doi.org/10.1098/rsta.1965.0020. Table 1, fit 9: South America turns 57.0 degrees about 44.0 N, 30.6 W against Africa, with 88 km of misfit.
- B2: Dewey 2015, https://pmc.ncbi.nlm.nih.gov/articles/PMC4360082/: "Underlaps are mainly the result of continental stretching rather than a sharp break."
- B3: Davenport's way to the best rotation between two sets of directions, by the largest eigenvector of a matrix of four by four: Markley and Mortari 2000, https://ntrs.nasa.gov/citations/20000034107
- B4: Snyder and Voxland 1989, An Album of Map Projections, USGS Professional Paper 1453, https://pubs.usgs.gov/publication/pp1453
- B5: Seton and others 2012, Global continental and ocean basin reconstructions since 200 Ma, Earth-Science Reviews 113, 212-270, https://doi.org/10.1016/j.earscirev.2012.03.002. Its rotations were used for measuring only, and nothing of them is in the program.
- B6: Taubin 1995, Curve and surface smoothing without shrinkage, Fifth International Conference on Computer Vision, 852-857, https://doi.org/10.1109/ICCV.1995.466848
- B7: Shepard 1968, A two-dimensional interpolation function for irregularly-spaced data, Proceedings of the 1968 23rd ACM national conference, 517-524, https://doi.org/10.1145/800186.810616
