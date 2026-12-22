# W1 scope: import a map made somewhere else

Problem: a map drawn or generated elsewhere cannot be checked, restyled, zoomed or measured by the commands that work on a world mapwright grew.

## Shape

`mpw.py import INPUT [INPUT ...] --out DIR` writes an ordinary `world` recipe folder, so every world command runs on it. The first input sets the frame. Later inputs add layers it lacks (a picture plus a rivers GeoJSON).

- Inputs, first release: a map picture, a greyscale heightmap, GeoJSON outlines, an Azgaar `.map`. Second release: Watabou JSON (a dungeon or a city, not a world).
- Outputs: the eight files of a world recipe plus `import.json`, which holds the layers sampled on the mesh. `check` rebuilds the folder from it, so the original file is not needed again.
- The recipe records each layer as imported, computed or filled in.

## Small rulings

- The longer side of the map is 1000 map units, as in a generated world. A map that is not square keeps its shape. Travel times and settlement spacing read those units as km until W7 adds a real scale.
- Land may touch the map edge. Rivers leave there through edge outlets, as in a landlocked region.
- Latitude defaults to 60 at the top and 0 at the bottom, as `gen world` does, unless the georeference is in degrees.
- Without heights, land rises with distance from the coast plus noise. This is a stated placeholder; W6 replaces it.
- Drawn rivers win over the heights: the bed is lowered until it runs downhill. The number of cells and the largest cut are reported.
- Drawn rivers that stop on land are carried on to the sea or the nearest river, because `check` needs every river to reach water. The number is reported.
- An enclosed water body under 2 percent of the map is a lake; larger ones are sea.
- Azgaar saves hold river courses only as ids of cells the file does not store. Courses are read from the drawn river layer when the save has it; otherwise rivers are computed from the heights and the command says so.

## Bars

On generated worlds, exported and imported again at the same cell count:

1. Land and sea agree on at least 98 percent of cells, from vectors and from a colour picture.
2. At least 95 percent of the original river cells have an imported river within 1.5 cell spacings. The reverse holds for 90 percent from vectors and 80 percent from a picture. (First written as 95 percent both ways, before anything was measured. The measurements and the reasons for the extra cells are in TESTS.md T-20261221-1.)
3. `check` passes on every import, and `render`, `gen region`, `gen tectonic`, `gen realms`, `path` and `travel` run.

## State

The first release shipped in 1.6.0, `--ignore` in 1.6.1 and the Watabou reader in 1.7.0. W1 is done.

## Second release: Watabou exports

- `scripts/mpw_watabou.py`. One Page Dungeon JSON becomes a `dungeon` recipe, Medieval Fantasy City Generator JSON a `city` recipe. import.json holds the used parts and `check` rebuilds from it.
- Bars: the floor squares equal the export's (round rooms lose their corners), every city shape keeps its coordinates, every check bar passes on real exports, generated places stay byte-identical. All met (TESTS.md T-20261221-3).
- The village generator came later, see Real exports below. The neighbourhood generator was not tried.

## Not in W1

Heights read from mountain symbols (W6), plates fitted to the land (W5: `gen tectonic` runs but draws plates from the seed), real distances (W7), names read from the picture, borders and cultures.

## Import page (second pass, 1.33.0)

Problem: a good import needs pixel boxes for the legend, a CSV of towns, a colour for the borders and the real width. All of that is typed.

- `serve PICTURE --out NEW` opens a page over the picture: box what is not map, click towns and realms and name them, outline mountains, pick the sea and border colours off the picture, draw a line of known length, tick shaded relief. Import runs, the result shows beside the picture, and marks can be changed and imported again.
- The page writes `NEW-marks.csv` and `NEW-marks.geojson` beside NEW and shows the command that does the same. So the marks are kept, and the import can be repeated without the page.
- `import PICTURE marks.geojson` takes GeoJSON in pixels of the picture when the file says so (`"mapwright": {"coordinates": "pixel"}`, as `trace` writes).

Bars: the folder made by the page and the one made by the printed command have the same bytes; refusals change nothing; the same guards on the server as the drawing page.

## Maps drawn in lines (second pass, 1.36.0)

Problem: on an ink map the sea has the colour of the land, and the import finds the sea by colour.

- `scripts/mpw_outline.py`: flood from the edge or from `--sea-at` over what is not a line, held away from the lines by half a gap, then grown back to them. Widths are tried from narrow to wide until the land area holds twice running.
- 1.37.0: `--river-colour` reads rivers and closed lake shores by the colour of their lines (`scripts/mpw_lines.py`).
- Not done: rivers in the same ink as the roads, lakes in that ink that nobody named, hatching thick enough to close a sea.

Bar: at least 95 percent of cells on the right side for line maps 1000 pixels wide, with gaps up to 8 pixels. Met: 96.8 percent at worst (TESTS.md T-20261222-24).

## Finding the towns (second pass, 1.39.0)

- `scripts/mpw_towns.py`: a solid disc of the darkest ink with a mostly clear ring around it. A dot under 2.4 px radius also needs lettering beside it and may not be part of a letter. The kind follows the radius against the largest dot.
- `read PICTURE --towns FILE.csv` writes the list and close-ups; the marking page asks for the same through POST `/towns`.
- Names stay with a person or an agent that can see. A blank name on a town is allowed.
- Bar: at least 90 percent of finds right and every city and town found on maps without drawn symbols. Met in three styles; not in the fantasy style, 58 percent (TESTS.md T-20261222-27).
- Not done: towns drawn as rings, squares or houses.

## Real exports (second pass, 1.43.0)

Problem: the readers for Azgaar's generator had been tried on one real JSON export and on small files written for the tests. Real saves lost most of their lakes.

- Files: four saves among the generator's own tests (versions 1.112.1 to 1.154.0), one of those worlds exported from the public page (1.163.2) as full JSON, packed cells and GeoJSON, a second world as full JSON, three villages and three cities of Watabou's generators. They are not in the repository.
- Lakes: the save puts every lake at sea level and says its real level in the packed features. `mpw_azgaar.lakes` matches the two lists by the whole shore. `fit_water(lift=True)` raises the shore of a lake on low ground, and `_join` keeps a lake with a narrow neck in one piece.
- Names: each cell votes for the name of its river or lake (`mpw_human.name_features`). A name that a town has too becomes "Lake X" or "X River".
- JSON: the grid list also holds the middle of large lakes, which the packed list leaves out. They count as lake now.
- GeoJSON cells: heights, lakes and biomes are read (`cell_layers`).
- Villages: palisade, bridges, the whole ground as frame, pale paths under the houses (`mpw_watabou.py`, version `watabou-2`).
- New behaviour is tied to the version strings `import-3` and `watabou-2`. Folders with the older ones keep their bytes.

Bars: every folder passes `check`; land and sea agree with the save on 99 percent of cells; no lake of a file is lost unless it touches the sea; the formats of one world agree on 99 percent of land and sea. Met, with 23 of 24 lakes in the saves and all in the exports (TESTS.md T-20261222-31).
