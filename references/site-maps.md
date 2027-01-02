# Site maps for land and real estate: how to make them

`MPW` means `python scripts/mpw.py` from the plugin root. Loaded on demand from skills/mapwright/SKILL.md.

Scope: maps of one piece of land at lot scale, for a listing, a site review or a planning file. The outlines come from you; the photo and the elevation come from open tile services. Nothing here is a survey.

## 1. The kinds of map

| Map | Made by | What it shows | Good for |
|---|---|---|---|
| Aerial | `site --base aerial` | Outlines over an aerial photo | What is on the ground now: buildings, trees, paving, access |
| Topo | `site --base topo` | Outlines over an elevation tint with hillshade, contours labelled in feet and an elevation key | Slope, high and low ground, where water runs |
| Street | `site --base street --bbox W,S,E,N` | Outlines over a street map: roads, street and place names, water, county lines (USGS Topo, public domain, United States only) | Where the site is in its area: the way in, the highways, the next town. The topo sheet has no roads or names on it |
| Aerial with contours | `site --base aerial --contours` | The photo with contour lines drawn on it | Slope read against what is on the ground |
| All three at once | `site --views all` | The three sheets above on one frame | A site pack: the sheets overlay each other exactly |
| Assemblage | `site` with a `color` on each lot | Several lots, each in its own colour | Lots held by different owners, phases, or keep and sell pieces |
| Neighbourhood | `site --bbox W,S,E,N` with `role: context` lots | The site inside a wider frame, neighbours in thin lines | Access, what sits next door |
| Setting | `relief --bbox W,S,E,N --places P.csv` | Shaded relief of the wider area with named places | Where the site sits in its town or valley |

## 2. Outlines as GeoJSON

`site` reads Polygon and MultiPolygon features in longitude and latitude (WGS 84, the GeoJSON default).

- From a parcel layer: export the lots you want as GeoJSON. `MPW convert lots.shp lots.geojson` turns a shapefile or KML into GeoJSON; `MPW inspect lots.geojson` says what is in a file. A shapefile in a projected grid (state plane, UTM) must be reprojected to longitude and latitude first.
- Without a parcel layer: draw the outline by hand in any GeoJSON editor and save it.
- Each feature takes three optional properties:
  - `label` (or `name`, or `title`): text set at the middle of the lot. `\n` inside it starts a second line.
  - `role`: `subject` (the default; thick outline, faint fill, frames the map) or `context` (thin outline, no fill, never stretches the frame).
  - `color`: an outline colour such as `#00a0ff`, in place of the role's colour.
- One site made of several lots: put the label on one lot and leave it off the rest, or the name repeats on every piece.
- The frame is the subject lots plus a quarter of their longer side as margin, and never less than 120 m around. `--bbox W,S,E,N` sets a frame of your own.

A file to try: [scripts/data/site-sample.geojson](../scripts/data/site-sample.geojson) holds three invented lots and two neighbours. They are not real property lines.

## 3. One run, three sheets

```
MPW site --geojson lots.geojson -o pack/lots.png --views all --title "Example site" --subtitle "26 ac, three lots"
```

writes `pack/lots-aerial.png`, `pack/lots-topo.png` and `pack/lots-aerial-contours.png`.

- All sheets share one frame and one size, so they can be flipped between or laid over each other.
- With `--title`, each sheet's subtitle ends in its own name (`aerial`, `topo`, `aerial + contours`), so a loose print still says what it is.
- `--views topo,aerial` picks sheets and their order. `--views` cannot be mixed with `--base` or `--contours`.
- The topo sheet and the aerial with contours use the same contour interval. `--interval 5` sets it in feet; without it the command picks one from the relief.
- `-o` takes `.svg`, `.png` or `.pdf` (PNG and PDF need Chrome or Edge). `--width` sets the pixel width (default 1600). `--json` prints one record per sheet with its file, frame, scale, elevation range and acres per outline.
- Tiles are kept in `.mpw-tiles` (`--cache DIR`), so a second run of the same frame downloads nothing.

One sheet at a time works as before: `MPW site --geojson lots.geojson -o lots.png --base topo`.

## 4. Check before you send one

- **Credits.** Every sheet prints its sources along the bottom edge. Keep them on the page.
- **Imagery terms.** The default photo is Esri World Imagery, sharp down to lot scale. Read Esri's terms before a commercial print run. `--imagery usgs` uses public-domain USGS imagery, which stops at zoom 16 (about 2 m per pixel) and looks soft on a small lot; the command says so when it happens.
- **Elevation.** Contours come from Terrain Tiles at zoom 15 (USGS 3DEP in the United States). They show the lie of the land. They are approximate and never a survey; a design needs a surveyor's topo.
- **Outlines.** A parcel layer is a tax map, not a boundary survey. The sheet says "not a survey" in its credit line; do not crop that off. `--outlines "city GIS, 2026"` names the source of your outlines in that line; the default is "county parcel GIS".
- **Acres.** `--json` lists the acres inside each outline. Compare them with the record before you print a number.
- **Outside the United States** the aerial default still works; elevation detail depends on what Terrain Tiles holds for the place.

## 5. The wider setting

For the map that shows where the site sits, use `relief` with a places file (`name,lat,lon,kind` rows) and a frame a few miles across. See [cli-render.md](cli-render.md) for its looks and options.

## Limits

- Contour labels sit level; they do not follow the line.
- Roads and street names are drawn on the street base only. Flood zones, zoning and utilities are not drawn on any sheet. Add those as your own polygons, or in a GIS.
- One frame per run. For a sheet per lot, run the command once per file.
