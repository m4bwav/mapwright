# Importing a map made elsewhere

`MPW` means `python scripts/mpw.py` from the plugin root. Loaded on demand from skills/mapwright/SKILL.md.

`MPW import <file> [<file> ...] --out DIR` turns a finished map into a world recipe folder. After that every world command runs on it: `check`, `render`, `zoom`, `gen region`, `gen realms`, `gen tectonic`, `path`, `travel`, `label`, `export`.

**A page to mark the picture on** (1.33.0): `serve picture.png --out mine --open`. The person boxes the legend and title, clicks and names towns and realms, outlines mountains, picks the sea and border colours and draws along the scale bar, then presses Import. Offer it when someone would rather point than describe; run it in the background and give them the printed address. The page prints the `import` command it ran, and keeps the marks in `mine-marks.csv` and `mine-marks.geojson`, so you can add options and run it again. When you can see the picture yourself, writing the command is quicker.

## What to give it

| Input | What it reads | Say this |
|---|---|---|
| Picture (PNG; others need Pillow) | Sea and land by colour, rivers as thin water lines, enclosed water as lakes | `--sea-colour #rrggbb` when the sea is not blue, or `--land-colour` when the land is one flat colour |
| Picture drawn in lines, sea and land the same colour (ink on paper) | Sea and land by the coast line, mountain symbols | `--outline`; `--river-colour #rrggbb` when rivers have a colour of their own; `--sea-at X,Y` for each sea and lake when land runs off the picture or a lake matters |
| Heightmap (8 or 16-bit greyscale PNG) | Heights, and the coast at sea level | `--sea-value V` (the grey value at sea level), `--high-m M` (metres of the highest value) |
| GeoJSON | Land polygons or closed coast lines, lake polygons, river lines, named points as settlements, country polygons. The cells that Azgaar's generator exports bring heights, lakes, biomes and borders too (1.43.0) | `--bbox W,S,E,N` for the whole map; without it the data plus 5 percent, and in degrees at most once round the globe (1.44.0) |
| List of places (`.csv`), after a picture or heightmap | Names read off the picture by eye: towns, capitals, realms, rivers, lakes, seas, land, ranges | nothing; see Names on a picture |
| Azgaar's Fantasy Map Generator: `.map` save, or the JSON export with all data (Full) | Heights, coast, lakes with their water level, rivers, names, towns with their size, states with borders, biomes, latitude, size, title | nothing |
| One Page Dungeon JSON export | A dungeon folder: rooms, round rooms, door kinds, secret doors, notes, columns, water, title and story | `--pps` pixels per square |
| Medieval Fantasy City Generator JSON export | A city folder: buildings, roads, walls, river, sea, piers, fields, greens, trees, named districts, in metres | `--title` (the export holds no city name; the file name is used) |
| Village Generator JSON export (1.43.0) | The same for a village: houses, paths, palisade with its gates, square, fields, woods, river or sea, piers, on all the ground the export shows | `--title` when the file was renamed |

The first file sets the frame. Later files add layers it lacks, for example `import dem.png rivers.geojson --sea-value 1000`. A GeoJSON added to an Azgaar save is placed by the save's own coordinates. Added to a picture or heightmap, it needs a world file beside the first one or `--gcp px,py,lon,lat` (three or more). A picture added to another is taken to cover the same frame.

GeoJSON tags it knows (in `kind`, `type`, `class`, `natural`, `waterway`, `place`): lake or water polygons, `coast` lines, river, stream or canal lines, and points marked as a settlement, or as a sea, ocean, land or range to name one. When two names stand on one land, as Africa and Eurasia do, the map shows one of them, and `gen drift --back` gives each part its own (1.42.0).

Real coasts: `fetch` the land polygons of [Natural Earth](https://github.com/nvkelso/natural-earth-vector) as GeoJSON, `project` them (`--to laea --center LON,LAT`) so that the lands keep their shape, and `import` the result with `--units m --bbox W,S,E,N` in metres. The whole world needs no `project`: `import ne_110m_land.geojson --cells 40000` gives a map of 360 by 180 degrees.

## What it does with it

- The longer side becomes 1000 map units and the shape is kept. `--km WIDTH` states how wide the map really is. A georeference in degrees, `--units m` or an Azgaar save gives the size without asking. Travel times, town count and spacing, climate distances, the scale bar and the ground size of heightmap exports follow it. Without any of these, one unit is taken as one km.
- `--from`, `--to` and windows stay in map units.
- When the size is known and no latitude is, the band is as many degrees as the size covers, centred on 40 north. `--lat-top` moves it.
- `--lat-top` and `--lat-bottom` set the latitude, which drives the climate. The default is the georeference when it is in degrees, else what the known size covers, else 60 at the top and 0 at the bottom, as in `gen world`.
- **Heights.** With none in the input, they are estimated. Every piece of land drains to a drawn river or the coast, and the ground climbs upstream, steeply at first and more gently along large rivers. Every drawn river runs downhill. On a map of the whole globe the ways are measured on the ground and not on the page, so that the relief near a pole is not drawn out into spokes; there it has no finer detail from west to east than from north to south (1.44.0). This is not a reading of the map: relief, rain shadow and any river that was not drawn follow from the estimate.
- **The colours of the legend** (1.27.0). `read PICTURE` lists the swatches of the legend with their exact colours and gives them as one line, `for_import`, for the two options below. Fill in the names you see in the picture, or metres, and leave out the water. When it finds none, or a JPEG lost some, give the box: `read PICTURE --legend x0,y0,x1,y1`.
- **Heights painted on the picture** (1.25.0). A map in height tints states its heights. Give its scale: `--height-colours "#8fbf7f=0,#e3e2a0=500,#b88a5a=2000,#f2f0ee=4500"`, lowest first or not, in metres. Take the colours from the legend, or from the map where the legend gives a range. Add `--height-bands` when each colour is one flat band that starts at its height; heights then follow the way between the edges of the band. A hillshade over the tints is allowed for. Pixels beside lettering, lines and the shore are not read and take the heights around them, and so does any colour off the scale. Nothing above the top colour can be read. On eight held-out worlds drawn in the topographic style the correlation with the true heights was 0.95 to 0.96 (bands 0.94 to 0.96) and the mean error 103 to 433 m, against 0.05 to 0.49 and 526 to 1,157 m for the estimate. Biome or political colours are not a height scale: do not use this on them.
- **Shaded relief** (1.30.0). A map that shows its mountains by light and shadow, without height tints: add `--shaded-relief`. The light is taken to come from the upper left, as on most maps; `--shaded-relief ne`, `sw` or `se` names another corner. The picture gives the order from low to high ground and `--high-m` the metres of the highest (3000 unless given). On nine held-out real regions the correlation with the true heights was 0.34 to 0.81 (mean 0.64) against 0.43 for the plain estimate, on eight generated worlds 0.69 against 0.19 (TESTS.md T-20261222-18). Smooth high plateaus and ice caps have little shadow and come out too low: Iceland and Tasmania were worse than without the option. Do not use it on a map that only has drawn symbols. With height tints under the shading use `--height-colours`, which reads metres.
- **Biomes painted on the picture** (1.26.0). `--biome-colours "#5f7f5a=taiga,#e6d29a=desert,#b9b2a6=rock"` takes the biomes from the legend of the map. Names are those of mapwright (tundra, boreal forest, temperate grassland, cold desert, temperate seasonal forest, temperate rainforest, subtropical desert, savanna, tropical seasonal forest, tropical rainforest, alpine, ice) or short ones: forest, desert, grassland, steppe, jungle, taiga, snow, rock, mountains. Several colours may name one biome. The painted biome wins over the computed one, also in regions cut from the map and after an edit; temperature, rain and Koppen classes stay computed, so they can disagree with it. Alpine areas also mark mountains for the height estimate. On eight held-out worlds in the atlas style, 77 percent of the land kept its biome (70 to 82) against 46 percent when computed. Two colours that differ less than a hillshade does, there cold desert and tundra, are mixed up.
- **Mountains.** They make the estimate much better. On a picture, drawn peaks are found by their shape (1.19.0): two steep sides that meet in a point, at least four in a group. Mountains drawn as round humps are found too (1.29.0), when the map draws them so: beside pointed peaks an arch is taken for a hill. Hills drawn as small loose arcs are found (1.38.0): about two in three of them, 93 percent of the finds right. They get a middle slope, and the ground without symbols a gentler one. Humps that overlap in a dense range are found in part, and a small range can be missed. The command says how many it found. Look at the result: a zigzag road or a jagged coast can pass for peaks. `--no-find-mountains` turns this off, and marks you give replace it. `--mountain-colour #rrggbb` takes everything drawn in that colour, and `--mountain-box x0,y0,x1,y1` takes a box in pixels (repeatable). In GeoJSON, tag polygons, lines or points as `mountains`, `range`, `ridge`, `peak` or `volcano`. Ground outside the marks is then taken as lower, unless the marks cover under 8 percent of the land.
- **Names on a picture** (1.23.0). Lettering is not read by the program. Look at the picture, write what it says into a CSV and give it after the picture: `import map.png places.csv`. The first line is `kind,x,y,name`, with `population` if known; x and y are pixels of the picture. Kinds are `capital`, `city`, `town`, `village`, `realm`, `river`, `lake`, `sea`, `ocean`, `land` and `range`. Point at the dot of a town, and anywhere inside a realm (without `--border-colour`, see Realms by name). Two rows with one realm name join their areas, which mends a realm split at a narrow neck. A river, lake, sea or range takes the nearest one of its kind within 60 map units, and a `range` also marks mountains there. The command lists the names it found no feature for. An agent that can see the picture can write this file: check a few points against the picture before trusting it.
- **Finding the towns** (1.39.0). `read PICTURE --towns towns.csv --ignore X0,Y0,X1,Y1` finds the round, dark, filled dots and writes that list with empty names, plus `towns.png`: numbered close-ups in the order of the list, the town between the two red marks. Read each name off the close-ups into its row, delete rows that are no town (a river fork, a symbol), add towns that were missed, then import with the same `--ignore` boxes. The kind is a guess from the size of the dot. A town whose name stays empty gets a new one, and the import says how many. On generated maps every city and town was found in three styles, and 55 to 76 percent of the villages; 93 to 99 percent of the finds were right. On maps full of drawn trees and castles only 58 percent were. Towns drawn as rings, squares or little houses are not found.
- **Rivers.** Drawn rivers win over the heights. The bed is lowered until it runs downhill, gaps of up to three cells are bridged, and a river that stops on land is carried on to the nearest water. The command prints how many of each and the deepest cut. A large cut means the heights and the rivers disagree.
- **Lakes.** Enclosed water under 2 percent of the map is a lake; more is a sea. An Azgaar file says how high the water of a lake stands, and the import keeps that (1.43.0). A lake needs 6 m of ground around it here, so the shore of a lower one, and the rivers that run into it, are raised to 12 m. A lake with a neck narrower than a cell stays one lake.
- **One name for two things.** A lake or river that shares its name with a town becomes "Lake Driz" or "Dorg River" (1.43.0), since each name stands on a map once.
- **Settlements.** The largest 150 are kept (`--max-places`); the rest are counted. Roads are always computed.
- **Borders** (1.20.0). GeoJSON polygons tagged `country`, `state`, `realm` or `kingdom` keep their borders and names, and so do the states of an Azgaar save. `gen realms --parent DIR` then draws those realms instead of growing new ones. Since 1.35.0 a save without a drawn states layer keeps its borders too, from its cells. A town with `capital` set to `yes`, or a capital in a save, is the capital of its realm; without one the largest town is.
- **Realms by name** (1.28.0). A map that writes the names of its realms and draws no borders: list each name as a `realm` row where it stands on the map, and the capitals as `capital` rows. `gen realms --parent DIR` grows each realm from its name. A capital goes to the realm whose name is the easiest to reach from it, one to a realm, and the realm grows from both. The borders are a guess, slowed by hills, high ground and rivers. A name in the sea means the nearest land; a name on two rows is one realm with two parts; `--count` or `--capitals` shares the land out the old way.
- **Borders on a picture** (1.22.0). `--border-colour "#7b2d62"` names the colour of the lines between realms, solid or dashed. The areas they enclose become realms, numbered in place of names. A break in a line, where a town name lies over it, does not join two areas unless it is wide for their size. Give `--ignore` boxes for the legend and the title, and raise `--tol` (40) when a thin line is only partly picked up. Look at the result: on 12 generated worlds drawn in the atlas style with 6 realms each, 86 percent of the land fell in the right realm on average (58 percent on the worst), against 62 percent for realms grown without the lines. Two areas joined through a gap, or one split at a narrow neck, are the usual faults.
- **Edges.** Land may run off the map, and rivers may leave there.
- Climate, biomes and roads are computed by the same rules of thumb as for a generated world.

The last lines say which layers were imported, stated, computed, estimated or filled in, and recipe.json keeps the list under `import.layers`. Pass that on with the map.

`import.json` holds the layers as sampled, so `check` can rebuild the folder without the original file. `names DIR --style S` renames only what was not imported.

## How close it gets

Measured on generated worlds exported and imported again at 16000 cells (TESTS.md T-20261221-1): land and sea agree on 98.5 to 99.6 percent of cells. All drawn river cells come back from vectors and 96 to 99 percent from a picture. Up to one imported river cell in six has no match in the original when the source is a picture, mostly narrow straits read as rivers.

On a finished map with labels, legend and title, land and sea agree on 97 to 98 percent of cells once the boxes are ignored (1.34.0), and 77 percent of the original river cells are found, since lettering and roads cut the rivers.

Real Azgaar files (1.43.0, TESTS.md T-20261222-31): on four saves land and sea agree with the save on 99.4 to 99.5 percent of cells, 23 of 24 lakes stay, 99 percent of the rivers keep their own name, and every state keeps its place. The full JSON export of one of these worlds, and its cells and rivers as GeoJSON, give the same map: land and sea and realms the same on 99 percent, heights within 2 m on nine cells in ten.

With `--outline` (1.36.0) land and sea agree on 97 to 99 percent of cells on pictures 1000 pixels wide, and on 97 percent with 25 gaps of 8 pixels cut in the coast (TESTS.md T-20261222-24).

## Maps drawn in lines

`--outline` takes as sea what can be reached from the edge of the picture without crossing a line, and everything else as land.

- Box the legend and the title with their border lines included. What is left of a border counts as a coast.
- Gaps in the coast are closed by themselves. The output says how wide a gap was closed. If land is missing or the import finds no closed coast, raise `--gap PX`. If two islands grew together, lower it.
- Land that runs off the picture: the largest area along the edge is taken as sea, which can be the land. Name a pixel in every sea with `--sea-at X,Y`. Once one point is given, only the named waters are water, so name the lakes too.
- Rivers and lakes: `--river-colour #rrggbb` (1.37.0) with the colour from the darkest part of a wide river. It reads the lines of that colour, and takes a closed one as a lake. Parts hidden under roads and names are bridged. It works on coloured maps too, when the rivers are thin or not blue. Rivers in the same ink as roads and borders cannot be told apart: leave the option out and they are computed from the estimated heights. With the option, only the drawn rivers are in the world.
- Islands under 170 pixels (on a picture 1000 wide) are dropped, because the inside of a letter at sea looks like one. Lower `--min-px` when the map has real islets and no lettering at sea.

## What it does not do

- It does not recognise forest symbols, or names lettered on a picture (list them in a CSV). Mountains drawn as shaded relief or from above are not found by shape either; use `--mountain-box`.
- `gen tectonic` on an import fits plates to the land (1.14.0): one plausible answer, and little better than chance when the map has neither heights nor marked mountains. See [geologic-maps.md](geologic-maps.md).
- An Azgaar save stores rivers, states and biomes by the number of a cell and leaves out where the cells lie. The importer works that out from the grid by the generator's rule (1.35.0): 99.8 percent of the cells land within one cell of their place. The JSON export holds the places, so prefer it when the person can still open the map. The GeoJSON of the cells has no names, towns or scale, and its heights are read as metres: a map set to feet comes out too high. A file of rivers or cells exported as GeoJSON and given after the save wins over what the save says. If the import says that the packed cells could not be placed, the save comes from a version with another rule: ask for the JSON export.
- Azgaar's wetland has no counterpart among the biomes here and takes the biome beside it. Cultures, religions, provinces, routes and markers are not kept.
- A coast line that does not close is refused, because its land side is unknown. Give land polygons.
- The licence of the source map still applies to what you make from it.

## Traps

- A legend, title, scale bar or compass on the picture reads as land. Give each one as a box in pixels: `--ignore 0,1100,220,1600`. The box takes the side of whatever surrounds it.
- Lettering with a white rim is left out since 1.34.0, and so is a frame or page margin of one colour. Where a word covers the coast, the coast under it is a guess. Large lettering in a colour of its own can still read as islands: raise `--min-px`, which drops specks up to that size, or box the word with `--ignore`.
- A strip of white land under about 5 pixels wide can be taken for the rim of a letter.
- A picture with blue land tints reads as sea there. Name the sea with `--sea-colour` and lower `--tol`.
- On a small picture a wide river reads as sea. Raise `--river-px`.
- Large pictures are read at every second or third pixel, which can lose hairline rivers.

## How far to trust the analysis

Four generated worlds were exported without their towns, imported again and compared with the originals (TESTS.md T-20261221-4).

- **With heights**, the Koppen group agrees on 88 to 91 percent of the land and the exact class on 80 to 83 percent; most of the rest lies one cell from a class border. 95 to 100 percent of the original cities and towns have a new one within 35 km.
- **Without heights** (a picture or outlines), the group agrees on 59 to 73 percent, and on 71 to 81 percent when the mountains are marked exactly (TESTS.md T-20261221-5). Mean land height came out at 59 to 83 percent of the original without marks and 96 to 104 percent with them. Treat climate, biomes and town sites as a first guess. Folders imported before 1.9.0 keep their old placeholder heights; import again to get the estimate.
- **With round humps found by shape** (TESTS.md T-20261222-17), the estimated heights of 24 drawn sheets of eight held-out worlds followed the real relief at r 0.68 on average (0.60 to 0.79), against 0.20 without.
- **With drawn peaks found by shape** (TESTS.md T-20261222-5), the estimated heights of eight fantasy maps followed the real relief at r 0.70 to 0.82, against 0.22 to 0.52 without, and the mean error fell by 15 to 35 percent.
- **Realms** (TESTS.md T-20261222-6). Six realms grown on eight maps, imported again with their towns and heights, agree with the original on 79 to 99 percent of the land, and on 72 to 95 percent from outlines and towns. Without towns it is 52 to 90 percent, and from a bare picture 47 to 84, no better than realms grown from random capitals (43 to 78).
- **Currents** need only the coast and the latitude, so they agree for every input. The ones in the climate are rules by coast and latitude; `render --gyres` draws currents from a circulation model (1.24.0).

## Dungeons and cities

- The export is imported on its own, not combined with other files.
- Door squares are doors, portcullises, double, barred and secret doors. Archways, stairs and the ways out are open squares; `features.geojson` names each one.
- A round room keeps the squares whose middle lies inside the circle. Water outside the rooms is left out and counted.
- Where two passages touch with only a wall line between them, the line is kept in `thin_walls` and in the VTT walls. `path` moves by squares and does not see it.
- Room numbers are the note numbers of the export. The note texts are in `features.geojson`. `export --to player` drops the texts, the secret doors and what lies behind them.
- City gates are worked out: a gate stands where a road meets the wall. The export closes the wall ring along the shore; that stretch is taken out.
- Bridges are worked out too (1.43.0): one stands wherever a road crosses a river or other water and comes out on the far side. The exports list piers only.
- A palisade is drawn as a row of stakes. Its gates are the houses that stand over the road, so they get no mark of their own.
- A city has no blocks or lots, so the bars that need them are replaced by bars on the import: nothing lost, outlines closed, roads cross the wall only at gates and the water only on bridges.
- A part of the file that the reader does not know is named in the output, not dropped in silence.
- Watabou's Neighbourhood generator is said to export the same layout ([a reader for all three](https://github.com/PCGEx/PCGExElementsWatabou)). No file of it was tried.

## Sources

- Watabou's [One Page Dungeon](https://watabou.itch.io/one-page-dungeon) and [Medieval Fantasy City Generator](https://watabou.itch.io/medieval-fantasy-city-generator). The JSON layouts are not documented; they were read from real exports on 2026-12-21 and 2026-12-22: dungeons 1.1.1 and 1.2.4b, cities 0.9.2 and 0.12.3, villages 1.6.10 ([Village Generator](https://watabou.github.io/village-generator/)). Door numbers follow the list in [one-page-dungeon-navigator](https://github.com/rendall/one-page-dungeon-navigator), `lib/dungeon.ts`. The [FAQ](https://watabou.github.io/faq.html) of the author lets you copy, change and use the maps; credit is welcome and not required.
- Azgaar's Fantasy Map Generator, `src/services/io/save.ts` (record order of the save file), `export-json.ts` (JSON export), `src/model/graph/pack-generator.ts` (rule of the packed cells), `export.ts` (river export) and `src/model/units.ts` (height formula) and the MIT licence, [repository](https://github.com/Azgaar/Fantasy-Map-Generator), read 2026-12-21. Files tried: the saves of versions 1.112.1, 1.139.4, 1.143.1 and 1.154.0 among its tests, and exports of 1.163.2. Height in metres is (value - 18) ^ exponent above a sea level of 20.
- Lowering river beds until they run downhill is stream burning, or breaching: Lindsay, J. B. (2016), The practice of DEM stream burning revisited, *Earth Surface Processes and Landforms* 41(5), 658-668.
- Distance transform: Borgefors, G. (1986), Distance transformations in digital images, *Computer Vision, Graphics, and Image Processing* 34(3), 344-371.
- Priority-Flood and the climate rules: [realistic-land.md](realistic-land.md).
