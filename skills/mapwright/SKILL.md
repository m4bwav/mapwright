---
name: mapwright
description: "Cartography for real, fantasy and sci-fi worlds: read, write, find and generate maps of places. Reads and converts GeoJSON, GPX, KML and shapefiles, finds OpenStreetMap or Overpass data with its licence, measures distance, area and scale, imports existing maps (pictures, heightmaps, Azgaar), grows seeded worlds, regions, cities, dungeons, battle maps, geologic and plate tectonic maps, star sectors, systems, planets and ship deck plans. Exports engine heightmaps (Unity, Unreal, Godot, Roblox), Tiled tilemaps, Universal VTT, meshes and PDFs. Use for any map of a place or world: 'what is in this GPX', 'KML to GeoJSON', 'find OpenStreetMap data for this area', 'make a fantasy continent map', 'import my Azgaar map', 'generate a dungeon for my game', 'star sector or deck plan for my sci-fi setting', 'shortest path or chokepoints on my game map', 'export it as a Unity heightmap, Tiled map or dd2vtt'. Also 'refresh mapwright'. Not for code or repository maps (evergreen-map), data charts on a map such as choropleths (chartwright), 3D models of real places (polywright-capture) or pixel-art tiles (pixelwright)."
license: MIT
metadata:
  version: 1.7.0
---

# mapwright

Outcome: a map someone can open, trust and redraw. Files stay in open formats (GeoJSON, GPX, KML, PNG with a world file). Numbers (distance, area, scale, projected coordinates) come from `mpw.py`, never from memory.

`MPW` means `python scripts/mpw.py` from the repository root (run it, do not read it).

## Step 0: tools

Run `MPW doctor` once per machine. Python 3.9+ is all it needs. It reports Chrome or Edge (used later for PNG and PDF export) and the optional extras numpy, shapely, pyproj, GDAL and geographiclib. None is required.

## Step 1: which kind of world, which verb

Three kinds of world:

- **Real places**: Earth data in WGS84 lon/lat. Licences and credit lines matter; never scrape Google, Apple or MapTiler tiles ([references/sources-and-terms.md](../../references/sources-and-terms.md)).
- **Fantasy worlds**: invented land with believable coasts, rivers and mountains ([references/fantasy-maps.md](../../references/fantasy-maps.md), [references/realistic-land.md](../../references/realistic-land.md)).
- **Sci-fi**: galaxies, sectors, star charts, planets and deck plans ([references/scifi-maps.md](../../references/scifi-maps.md)).

Four verbs, below. Pick one, then read only the reference that step names.

Requests and where they go: a file to read or convert (Read, Write); "I have a map already, show its climate, kingdoms or routes" (Read: `import`); a real place's data (Find); "make me a world, city, dungeon, battle map, star sector, star system, planet or deck plan" (Generate); "shortest path", "how long to travel", "chokepoints", "is this map fair" (Generate: `path`, `travel`, `check`); "as a Unity, Unreal, Godot or Roblox heightmap", "Tiled map", "Universal VTT / dd2vtt", "mesh", "print it" (Export).

## Read: what a map file holds

- `MPW inspect <file> [--json]`: feature counts by geometry type, extent, property names and the CRS when the file states one (GeoJSON, GPX, KML/KMZ, shapefiles, dBASE, PNG heightmaps with .pgw, GeoPackage, MBTiles). Report "CRS not stated" plainly; never guess it.
- `MPW read <image>` and `MPW trace <image>` for a map picture (scan, screenshot, fantasy map image). The script measures; your vision finds; neither invents.

Read [references/cli-read-write.md](../../references/cli-read-write.md) before reading a map picture (`read --gcp`, `--prompt`, `--answers`, `trace`) or when a world file's extent matters, and [references/reading-map-pictures.md](../../references/reading-map-pictures.md) for the method.

- `MPW import <file> [<file> ...] --out DIR`: a map made elsewhere (picture, greyscale heightmap, GeoJSON outlines, Azgaar `.map`) becomes a world recipe folder, so `check`, `render`, `zoom`, `gen realms`, `path` and `travel` run on it. The first file sets the frame; later ones add layers it lacks. It prints which layers were imported, computed or filled in: pass that on, and say that filled-in heights are a placeholder. On a picture, look first and pass `--ignore x0,y0,x1,y1` for each legend, title or scale box. Read [references/importing-maps.md](../../references/importing-maps.md) first.
- `MPW import dungeon.json --out DIR` (a One Page Dungeon or Medieval Fantasy City Generator JSON export): a dungeon or city recipe folder, so `check`, `render`, `path` (dungeon) and every dungeon `export`, the player copy included, run on it.

## Write: convert, measure, project

- `MPW convert <in> <out>` between GeoJSON, GPX and KML (reads shapefiles and KMZ).
- `MPW measure distance LAT1 LON1 LAT2 LON2` (latitude first), `MPW measure area <file>`, `MPW measure compact <file>`, `MPW measure scale 1:50000 --map 2cm`.
- `MPW project <name> LON LAT [--inverse]`, `MPW explain <term>`.

Read [references/cli-read-write.md](../../references/cli-read-write.md) for options and per-command traps (GPX drops polygons, ring order, ellipsoids, projection list). Picking a projection: [references/projections.md](../../references/projections.md). Drawn-map design: [references/cartography-design.md](../../references/cartography-design.md) and [references/relief-and-labels.md](../../references/relief-and-labels.md).

## Find: data for a real place

- `MPW find QUERY [--online]` lists candidate sources (OpenStreetMap, Overpass, elevation, old maps, stars) with each one's licence and credit line; `MPW find --list` prints the catalogue.
- `MPW fetch URL -o FOLDER` downloads one file into the recipe folder with `sources.json` and `CREDITS.txt`, at each source's rate, cached, and refuses never-scrape hosts, planet-sized files and unknown hosts without `--licence` and `--credit`.

Read [references/cli-find.md](../../references/cli-find.md) before any `--online` lookup or `fetch` (refusal list, size cap, cache, OpenTopography key), and [references/sources-and-terms.md](../../references/sources-and-terms.md) for the terms.

## Generate: invented worlds

- `MPW gen world|region|city|dungeon|battle|sector|system|planet|deck|hexcrawl|nodemap|roomgrid|platformer|wfc|skirmish|metro|maze|realms|metroidvania|geology|tectonic --seed N --out DIR`, then `MPW check DIR` (exit 1 on any failed bar; run it before handing a map over).
- `MPW gen hexcrawl --seed N --out DIR [--cols 20 --rows 16 --keyed 0.33 --miles 6]`: a fantasy wilderness hex sandbox. Hex IDs are column+row in four digits, terrain grows in coherent patches, each patch of two or more hexes is lettered once and listed A-Z, about a third of land hexes are keyed (`--keyed`), each terrain has a hazard (chance in 10 per hex entered) and a top predator with a level as a soft gate, and landmarks carry a sight radius in hexes. Writes `sandbox.json` (overview, terrain, geography, 8 rumor slots marked true, false or half, 10 encounter slots with home hex and purpose plus one clash result, keyed hexes with empty `text` to fill) and `map.svg` with a scale. `MPW lint DIR` checks a hand-edited `sandbox.json`: every hex inside the map, one key per hex, encounter homes and true rumors on keyed hexes, a clash result, landmarks with sight. Kit format after Points of Light (Goodman Games); no content from it.
- `MPW path DIR --from X,Y --to X,Y`, `MPW travel DIR --from X,Y`, `MPW check DIR --chokepoints [--fair]` for routes, travel times and fairness.
- `MPW gen dungeon --method cave --cave-type solution|lava|sea|canyon|crevice|talus|glacial [--rock R --above A --water-table 0-1 --heat H --humidity H --built]`: a natural cave drawn in that type's shape; `grid.json` `cave` tags floor sections with clearance band, ceiling, climb surface, flooded and slick shares and collapse zones, plus cell overlays (flooded, slick, collapse; lit, shadow band, dark). `MPW grow --seed N --out DIR [--transitions 8 --trick-every 3 --lair --edge south]`: a room plan grown from one edge, transition first, for `lint`. City districts now carry `people`, `quarter` and `shops` (kinds, no spots). `grow --stronghold STYLE [--facade-only]` writes a stronghold plan (rolled footprint shape, storeys, day and night shifts, door and window `break` values); `gen hexcrawl --anchors-only --risk-rings` keys one anchor per feature and tiers hexes by distance from villages. Lint families `traps` and `base` and the lair home checks: [references/cities-and-dungeons.md](../../references/cities-and-dungeons.md). Lint `forks` (plan `forks: true`) and `lair-charge` (plan `solo: [{name, room, rest, speed}]`, room `doors`); `gen world --hook PRESET --survey-report PCT` (survey_player.json, survey_gm.json); `gen region --prospects` (prospects.json). `gen dungeon --deck`: room cards from a seeded shuffled deck laid door to door from a start room; `grid.json` `deck` holds the draws, a depth-first walk with a wander check on each re-entry, and the run ends back at the start (check bar replaces the far-goal length).
- `MPW lint DIR [--landmarks A,B] [--strict] [--json]`: design warnings on the recipe's optional `plan` (rooms with `role`, `kind`, `danger`, `empty`, `combat`, `terrain`, `level`, `entrance`, `exit`, `treasure`, `door`, `stairs`, `area`; `links`; `goal`; `landmarks`). Warns on one entrance, danger not rising with distance, fewer than 2 routes between levels, empty rooms outside 15-50%, a combat room with no terrain, five-room roles out of path order (one climax, a setback on the path), tavern layout (taproom largest public room, kitchen next to it, front and rear doors, vault next to staff, no stairs in drinking rooms) missing landmarks, a climax room with fewer than 2 links (no retreat), a level with no vertical feature (`vertical`, `stairs`, or terrain ledge, balcony, pit, shaft), an `empty` room with no `hook`, a plan faction without `eats` and `tolerates`, two links joining the same rooms with the same `length` and `hazard` (no route trade-off), a hub (3+ neighbours) with a link lacking a `cue` once any link has one, and for city plans with district rooms (`kind`, `tags`) a nuisance district bordering a residential one or a market with no link to a gate, dock or main road; with an opt-in `supply` block (your own `weights` per hex `ground`: road, settled, wild, desert, river; `bases`, `max`, `daily_hex`, `ratio`) it traces the cheapest supply line from a base to each `army` hex, warns on a cut or over-`max` line or an unweighted ground, and reports the weekly hex width (`ratio` daily-march hexes across, default 4); with an opt-in `layers` block (`order` outer to deepest, `arrival`; rooms carry `layer`) it warns when arrival is not the outer layer or a deeper layer has no link tagged `portal` or `guarded`; a terrain entry with `special: true` needs both `cost` and `boon`; with an opt-in `lair` block (`owner` size or squares, `hoard` squares; entrances may give `opening`) it warns on fewer than 2 entrances, no entrance narrower than the owner and a treasure room smaller than the hoard, and reports room area against the hoard; with an opt-in `locks` list (`at` a room or link `id`, `key`, `key_in` a room or `wander`, `kind` key, word or toll, `oneway`, `drop_from`) it warns when a key cannot be reached from an entrance with its own lock closed (softlock), when all keys sit in one room, a toll lock not marked `oneway` and a wandering key with no `drop_from` foe; a `decoy: true` room with no `secret` room or link within 2 rooms warns; with opt-in `hostile: true` a `lethal` room needs a `warning`, a gate needs a `baffle` neighbour and the goal a `decoy` neighbour; an opt-in `doom` block (`track` of linked rooms, `circle`) is checked as a closed path to draw on the map; locked, pit, secret and goal features each get an open question until they carry an `answer`; an opt-in `omens` map warns on a room kind with none; a `oneway` portal or shift link needs a way back (`return` on the far room or a path home); a room `cue` 0-5 warns when it drops on the path to the goal; an opt-in `signal` block (`keep`, `range`, `routes`, `ridges`; rooms with `outpost`, `x`, `y`, `elev`) warns on an approach route with no outpost and an outpost with no line-of-sight chain to the keep; a room with `fire_load: high` needs `secret_exit` or a secret link; `under` rooms are reported as hard to retrofit; reports the path length from each treasure room to the nearest exit. Warnings, not bars: `check` does not run it. Schema in the `scripts/mpw_lint.py` docstring.

Read [references/cli-generate.md](../../references/cli-generate.md) before running any `gen`, `zoom`, `names`, `path`, `travel` or `check` option beyond the line above: it holds every kind's options, outputs, timings and proof bars. The nine game and diagram types (run node map, room-grid floor, side-view platformer level, wave function collapse tiles, fair 2 or 4 player skirmish map, octilinear metro diagram with placed labels, maze, political realms grown on a world with `--parent`, metroidvania world map with ability gates proven completable): [references/more-map-types.md](../../references/more-map-types.md). Background: [references/cities-and-dungeons.md](../../references/cities-and-dungeons.md), [references/scifi-maps.md](../../references/scifi-maps.md), [references/game-map-generation.md](../../references/game-map-generation.md), [references/pathfinding.md](../../references/pathfinding.md).

- `MPW gen geology --seed N --out DIR [--units 7 --vex 2 --no-fold --no-fault --no-pluton]`: a bedrock geologic map from a folded, faulted layer model cut by the land surface, with strike and dip, a pluton and alluvium; also the cross-section A-A', a stratigraphic column, `block.svg` (block diagram) and `block.obj` (vertex-coloured mesh). `MPW gen tectonic --parent WORLD --seed N --out DIR`: plates and boundaries of a generated world, subduction teeth, arc volcanoes, plate motion. Read [references/geologic-maps.md](../../references/geologic-maps.md) first.

## Render: print maps and pages

- `MPW render DIR -o out.svg|png|pdf [--style S]` draws the map from the recipe folder alone (PNG and PDF need Chrome or Edge). `MPW style --list` names the styles. Showpiece looks: `fantasy` (hand-drawn peaks in five outlines with dark east faces on the highest, forests (pines toward peaks, willows on river banks), shore ripples, compass rose, region names on a gentle arc, a red initial on the title, a slight hand tremor on water and roads; worlds, regions, cities), `limned` (the fantasy look with limned colour: a green wash only along the coasts, fading inland), `old-school` and `vellum` (dungeons and caves), `battlemat` (battle maps); systems take `--view schematic|scale|log`, planets `--view globe`. Set `MAPWRIGHT_PNG_SCALE=2` for a PNG at twice the pixels.
- `MPW relief --bbox W,S,E,N -o out.png [--look relief|desert|swiss|contour|antique|night] (antique adds engraved hatching, crossed on the steepest slopes) [--places P.csv] [--title T]`: a shaded relief map of a real place from open elevation tiles (Terrain Tiles, cached), lakes found as dead-flat areas, labels from a name,lat,lon,kind CSV, Natural Earth rivers, lakes and coast, scale bar and credit line; `--frame --graticule 1` for a print sheet.
- `MPW render DIR -o out.svg|png|pdf [--style S]` draws the map from the recipe folder alone (PNG and PDF need Chrome or Edge). `MPW style --list` names the styles. Showpiece looks: `fantasy` (hand-drawn peaks in five outlines with dark east faces on the highest, forests (pines toward peaks, willows on river banks), furrowed fields around towns, shore ripples, compass rose, region names on a gentle arc, a red initial on the title, a slight hand tremor on water and roads; worlds, regions, cities), `limned` (the fantasy look with limned colour: a green wash only along the coasts, fading inland), `old-school` and `vellum` (dungeons and caves), `battlemat` (battle maps); systems take `--view schematic|scale|log`, planets `--view globe`. Set `MAPWRIGHT_PNG_SCALE=2` for a PNG at twice the pixels.
- `MPW relief --bbox W,S,E,N -o out.png [--look relief|desert|swiss|contour|antique|night] [--places P.csv] [--title T]`: a shaded relief map of a real place from open elevation tiles (Terrain Tiles, cached), lakes found as dead-flat areas, labels from a name,lat,lon,kind CSV, Natural Earth rivers, lakes and coast, scale bar and credit line; `--frame --graticule 1` for a print sheet.
- `MPW site --geojson lots.geojson -o out.png [--base aerial|topo] [--contours] [--views all] [--imagery esri|usgs] [--interval FT]`: a site map at lot scale. Parcels or other polygons outlined over an aerial photo (Esri World Imagery to zoom 19, or public-domain USGS to zoom 16), or a topographic sheet (stretched elevation tint, hillshade, vector contours labelled in feet, elevation key); feature properties `label`, `role` (subject or context), `color`. Elevation is Terrain Tiles at zoom 15 (USGS 3DEP in the US): approximate, never a survey. `--views all` writes three sheets on one frame from one run: `out-aerial.png`, `out-topo.png` and `out-aerial-contours.png`. For a land or real estate site pack read [references/site-maps.md](../../references/site-maps.md) first: the kinds of map, the GeoJSON it wants and what to check before sending one.

Read [references/cli-render.md](../../references/cli-render.md) for `label`, `legend`, `serve` (127.0.0.1 only), `sheet`, star charts from RA/Dec (`sky`) and the AI style pass (`aistyle`, denoise 0.45 or below; with `--control canny` up to 0.75; the model never draws text). AI image models: [references/ai-image-models.md](../../references/ai-image-models.md).

## Export: games, tabletop, 3D and print

- `MPW export DIR -o FILE [--to TARGET]` writes the file, reads it back and prints its proof bars (exit 1 when one fails). The extension picks the target: `.raw` Unity, `.r16`, `.obj`, `.tmj` Tiled, `.dd2vtt` Universal VTT; `--to unreal|godot|roblox|mesh|png|print`. A `.tmj` also gets two bars on what Tiled draws (hidden, faded, shifted or wrongly sized layers fail) and on the tile type names; `MPW check DIR --tmj X.tmj` reruns all Tiled bars on a file edited since.

Read [references/cli-export.md](../../references/cli-export.md) before any export: the recipe-to-target table, sizes, sidecars, what is not verified in the engines (say so when handing files over) and print limits. Games, film and print: [references/games-film-print.md](../../references/games-film-print.md).

## Hand-offs

- Code and repository maps: evergreen-map. mapwright never maps a codebase.
- Statistical maps of data (choropleth, bubble, cartogram): chartwright; mapwright supplies the boundaries as GeoJSON.
- Which 3D map (photorealistic tiles, stylized architectural, shaded relief or raytraced terrain, extruded data, voxel or low-poly), with examples and a recipe for each: [references/3d-map-types.md](../../references/3d-map-types.md). Ask what it is for first.
- 3D maps: make the map data here, then hand it to polywright to build the 3D object (`block.obj` from `gen geology`, `export -o t.obj` from a world): polywright-blender to render, polywright-print to print, polywright-finish for a game asset. A real place as a 3D scene or print: polywright-capture. An invented terrain as a mesh or print tile: `export -o t.obj`, then polywright-print or polywright-finish. Sprites and tiles: pixelwright. Game level design: ludowright. Generator technique and proof (seeded RNG, noise, WFC, determinism tests, expressive range over seeds): procwright.
- A full desktop GIS: QGIS. mapwright points to it and does not wrap it ([references/prior-art.md](../../references/prior-art.md)).

## Traps

- Lon/lat order: GeoJSON and KML are x = lon, y = lat; `measure distance` takes lat first; Leaflet takes [lat, lon]. Test with a point whose swap lands in the sea.
- Web Mercator stops at 85.0511 degrees and inflates area; never use it for area or density.
- XML with a DOCTYPE or ENTITY is refused (entity-expansion attacks).
- Never scrape Google, Apple, Bing, Mapbox, MapTiler, OSM tile servers or other never-scrape hosts; `fetch` refuses them ([references/cli-find.md](../../references/cli-find.md)).
- Privacy: never send a home address or any person's private location to a geocoder or online lookup.
- Never ask the user for an API key; tell them where to get one.
- Format traps in detail: [references/formats-and-tools.md](../../references/formats-and-tools.md) (section "Traps checklist").

## Maintenance

Lessons go in [LEARNINGS.md](../../LEARNINGS.md), changes in [CHANGELOG.md](../../CHANGELOG.md), test runs in [TESTS.md](../../TESTS.md). Research and schedule: [RESEARCH.md](../../RESEARCH.md) and `evergreen.json` at the plugin root; protocol in [MAINTENANCE.md](../../MAINTENANCE.md). Refresh with evergreen-refresh when due.
