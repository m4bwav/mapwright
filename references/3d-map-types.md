# 3D map types: what each is, examples and recipes

Loaded on demand from skills/mapwright/SKILL.md. Five looks people mean by "a 3D map", what makes each one striking, where to see good examples, and a recipe for each one using mapwright commands plus the hand-off that finishes it. Added 2026-12-15 from a chat answer that listed the five types; the product facts below are from memory and marked "(unverified)" until checked against the linked page.

## Pick one

| Type | Best for | What makes it striking | mapwright's part |
|---|---|---|---|
| Photorealistic 3D tiles | Virtual tours, real estate, travel | Real textures on every roof and tree | None of the data; point to the licensed viewers, add the outlines (recipe 1) |
| Stylized architectural | Navigation and interactive web maps | Clean extruded blocks, landmark models, dawn and dusk light | Footprints and heights as GeoJSON from OSM (recipe 2) |
| Shaded relief and raytraced terrain | Posters, hiking, topography | Long shadows on exaggerated ridges | `relief` for the flat print, `export -o t.obj` for the 3D render (recipe 3) |
| 3D extruded data (prism, hexbin) | Analytics, demographics, journalism | Bar heights compare numbers at a glance | Boundaries only; the data map is chartwright's (recipe 4) |
| Voxel and low-poly | Games, playful city guides, dioramas | Toy-like blocks or facets | A heightmap or mesh to quantise (recipe 5) |

Ask what the map is for before picking: a web app, wall art, a data story or a game. That choice decides the type, then the tools.

## 1. Photorealistic 3D tiles

Aerial photogrammetry meshes with photo textures, served as OGC 3D Tiles (glTF in a tile tree).

- Examples: Google Earth (earth.google.com) and the Google Maps Platform 3D demos (mapsplatform.google.com/demos/3d-maps). Cesium's ion platform serves the same tiles and its own (unverified).
- Terms: Google's Photorealistic 3D Tiles come through the Map Tiles API with a key, must show Google's attribution, and may not be cached or exported beyond the terms (unverified, read the current terms first). mapwright never downloads them; `fetch` refuses Google hosts ([cli-find.md](cli-find.md)).
- Recipe:
  1. Draw the subject as GeoJSON (a parcel, a route): `MPW convert` from the user's file, or a source picked with `MPW find` ([cli-find.md](cli-find.md)).
  2. Load the tiles and the GeoJSON in a viewer the user runs with their own key: CesiumJS (`Cesium.createGooglePhotorealistic3DTileset()`, then `GeoJsonDataSource.load` with `clampToGround: true`) (unverified API names).
  3. Want a printable or owned model of a real place instead? Hand off to polywright-capture, which builds one from open data.

## 2. Stylized architectural maps

Buildings extruded from footprints to a height, a few hand-made landmark models, and light that changes with the time of day, with fog and shadows.

- Examples: Mapbox Standard style with its `lightPreset` of day, dawn, dusk or night and its 3D landmarks (mapbox.com/blog/powerful-elegant-3d-visualizations) (unverified). MapLibre GL `fill-extrusion` layers do the free version.
- Recipe:
  1. Get footprints with heights from OpenStreetMap (`building=*` with `height` or `building:levels`; about 3 m a level when only levels are given) with an Overpass query (`[out:json]; way["building"](S,W,N,E); out geom;`), saved with `MPW fetch URL -o DIR` so the ODbL credit lands in `sources.json`, then turn it into GeoJSON with osmtogeojson or overpass-turbo's export (`MPW convert` does not read Overpass JSON).
  2. In MapLibre GL, add the GeoJSON as a `fill-extrusion` layer, `fill-extrusion-height` from `height`, pitch the camera 45 to 60 degrees.
  3. Keep the palette to two or three greys plus one accent; dawn or dusk light carries the drama ([cartography-design.md](cartography-design.md)).
  4. As a printed or rendered model: hand the footprints to polywright-capture.

## 3. Shaded relief and raytraced terrain

Elevation drawn with exaggerated shadows: a flat hillshade print, or a true 3D render with ray-traced shadows, often tilted, with bathymetry.

- Examples: raised-relief prints (Muir Way's 3D raised relief series), and renders made with the R package rayshader (Tyler Morgan-Wall; `sphere_shade`, `plot_3d`, `render_highquality`) (unverified). Tom Patterson's shadedrelief.com shows the flat craft.
- Recipe, flat poster of a real place:
  1. `MPW relief --bbox W,S,E,N -o poster.png --look swiss --frame --title "Name" --width 4000`. Try `--look antique` or `night` for wall art; `--exaggerate 2` for gentle land. Options and traps: [cli-render.md](cli-render.md).
- Recipe, 3D render of an invented land:
  1. `MPW gen world --seed 7 --out w` (or `gen region`).
  2. `MPW export w -o terrain.obj --size 513 --exaggeration 3 --flat-sea` ([cli-export.md](cli-export.md)).
  3. Hand off to polywright-blender: low sun (10 to 20 degrees) from the north-west, a light haze, camera tilted 30 to 45 degrees. That gives the rayshader look.
- Recipe, raised-relief print: `MPW export w -o tile.obj --base 5 --print-mm 150 --exaggeration 4`, then polywright-print. A sliced block with rock layers: `MPW gen geology`, then `block.obj`.
- Light from the north-west keeps ridges reading as ridges ([relief-and-labels.md](relief-and-labels.md) section 1.6).

## 4. 3D extruded data maps (prism and hexbin)

Regions or grid cells (often H3 hexagons) raised into columns whose height, and often colour, shows a value: population, night lights, sales.

- Examples: CARTO's best-maps roundups (carto.com/blog/2023-best-maps-dataviz), ArcGIS StoryMaps collections, deck.gl `H3HexagonLayer` and `ColumnLayer` with `extruded: true` (unverified).
- Boundary: a statistical map is chartwright's ground, as choropleths are. mapwright supplies the shapes.
- Recipe:
  1. Boundaries: `MPW find` for an admin-area source (Natural Earth admin-1, for one), or `MPW convert` the user's shapefile to GeoJSON with WGS84 rings ([cli-read-write.md](cli-read-write.md)).
  2. Hand the GeoJSON and the data table to chartwright for the extruded map. Height from a count needs the area normalised first (a density), or big regions win by size.
  3. Keep the camera low and add a 2D legend: tall bars hide short ones behind them.

## 5. Voxel and low-poly maps

The land as a grid of cubes, or as a few large flat facets: the diorama look of block-building games and stylized guides.

- Examples: MagicaVoxel scenes (`.vox` files), Minecraft-scale terrain maps; low-poly islands in many indie games (unverified, no single source).
- Recipe, voxel:
  1. `MPW gen world --seed 7 --out w`, then `MPW export w --to godot -o h.png --size 129` (a 16-bit PNG heightmap) for a small heightmap; a small size gives big blocks.
  2. Quantise the heights to whole blocks (height / step, rounded) and stack one cube per level. Block games: minewright. Other engines: polywright-finish.
  3. Colour each column from the biome in `features.geojson` (sand, grass, rock, snow) and keep water as one flat layer.
- Recipe, low-poly:
  1. `MPW export w -o t.obj --size 65 --exaggeration 2`: a coarse grid is already faceted.
  2. Hand off to polywright-finish for a flat-shaded game asset, or polywright-blender to render with flat shading and one warm light.
- Not built: a direct `.vox` writer. Listed as a candidate.

## Sources

From a chat answer the user pasted on 2026-12-15, not opened in this session: mapsplatform.google.com/demos/3d-maps, mapbox.com/blog/powerful-elegant-3d-visualizations, storymaps.arcgis.com/collections/315f80bb5b0944a09aec2767c56e6fe6, muir-way.com/collections/3d-raised-relief-series, carto.com/blog/2023-best-maps-dataviz, flourish.studio/blog/choosing-the-right-map-type-for-your-data, gis.stackexchange.com/questions/50020/seeking-examples-of-3d-maps. mapwright commands and options are from this repo and tested in tests/.
