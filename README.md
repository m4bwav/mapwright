# mapwright

![mapwright: a generated world painted as an atlas](.github/images/banner.jpg)

mapwright makes maps. Ask your AI coding agent for "a fantasy continent with rivers and towns", "a dungeon for tonight's game", "a relief map of the Alps" or "turn this GPX hike into KML", and it does the work with one small script, `mpw.py`.

- **It is an agent plugin.** You talk to your agent in plain words; the agent runs `mpw.py` for you. You can also run the script yourself.
- **It needs only [Python](https://github.com/m4bwav/mapwright/wiki/Install-Python).** No packages to install, no GPU, no account. Pillow, numpy and headless Chrome make some things faster or prettier when present.
- **It checks its own work.** Every generated map comes with "proof bars": tests that every room is reachable, rivers run downhill, the same seed gives the same file, and so on. Distances match published survey values to the millimetre.

New to this? Start with [Getting started](https://github.com/m4bwav/mapwright/wiki/Getting-Started).

## Gallery

Real places, invented worlds, site maps of invented lots, and game maps and climate, geologic maps, and 3D maps (bottom row), each made by one `mpw.py` command (the 3D row adds a short matplotlib script). All 135 maps with their commands are on the [Gallery](https://github.com/m4bwav/mapwright/wiki/Gallery) page.

**From maps people already had.** A flat map, the same map with drawn mountains and forests, a picture redrawn in the fantasy style, and a city from another generator. Below them: numbered hexes over a world and a city, and one hex opened into small ones. Then one world picture in three projections, and a finished map moved to a conic. Then a map that came in as a picture, with its climates and with plates fitted to its land. Then two maps before and after `edit`. Last row: a map today, what its plates do in fifty million years, the map they leave, and a world made by moving plates from the start.

<p>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/picture-before.jpg" width="24%" alt="a flat-coloured map picture"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/picture-symbols.jpg" width="24%" alt="the same picture with drawn mountains and trees"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/import-fantasy.jpg" width="24%" alt="an imported map redrawn in the fantasy style"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/import-city.jpg" width="24%" alt="a Watabou city export drawn by mapwright"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/hexes-world.jpg" width="24%" alt="a world map under numbered hexes"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/hexes-city.jpg" width="24%" alt="a city map under 100 m hexes"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/subhex-world.jpg" width="24%" alt="one hex of a world map in small hexes"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/subhex-hexcrawl.jpg" width="24%" alt="one hex of a hexcrawl in small hexes"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/project-before.jpg" width="24%" alt="a world picture in the equirectangular projection"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/project-conic.jpg" width="24%" alt="the same world on an equidistant conic"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/project-laea.jpg" width="24%" alt="the same world centred on another place"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/project-region.jpg" width="24%" alt="a finished map picture moved to a conic projection"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Imports"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/import-fantasy.jpg" width="24%" alt="an imported map in the fantasy style"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Imports"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/import-koppen.jpg" width="24%" alt="Koppen climates of the imported map"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Imports"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/import-plates.jpg" width="24%" alt="plates fitted to the land of the imported map"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Imports"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/import-plates-few.jpg" width="24%" alt="the same land explained with five plates"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Edits"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/edit-before.jpg" width="24%" alt="a generated world before any edit"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Edits"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/edit-after.jpg" width="24%" alt="the same world with a bay filled, a new range, a new island and a turned river"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Edits"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/edit-import-before.jpg" width="24%" alt="an imported map before any edit"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Edits"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/edit-import-after.jpg" width="24%" alt="the same imported map with a new island, a new range and a coast cut back"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Drift"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/drift-map-before.jpg" width="24%" alt="an imported map in the fantasy style"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Drift"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/drift-map-strip.jpg" width="24%" alt="six stages of its plates over fifty million years"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Drift"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/drift-map-after.jpg" width="24%" alt="the same lands fifty million years later"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Drift"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/drift-strip.jpg" width="24%" alt="a world made by moving plates, in six stages"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Back"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/back-earth.jpg" width="24%" alt="the continents of the Earth laid together as one, beside the globe of today"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Back"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/back-earth-strip.jpg" width="24%" alt="the continents of the Earth coming apart in six stages"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Back"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/back-map-cut.jpg" width="24%" alt="the lands of an imported map laid together as one continent"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Back"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/back-map.jpg" width="24%" alt="that old continent in the fantasy style"></a>
</p>

**Made from scratch.**

<p>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/real-alps.jpg" width="24%" alt="Western Alps relief"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/real-nz.jpg" width="24%" alt="South Island of New Zealand"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/real-everest.jpg" width="24%" alt="Everest in the night look"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/real-scotland.jpg" width="24%" alt="Scottish Highlands, antique look"></a>
</p>
<p>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/fic-elder-coasts.jpg" width="24%" alt="invented realm in the hand-drawn fantasy style"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/fic-battle-road.jpg" width="24%" alt="battle map with trees, ruins and torchlight"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/fic-sector.jpg" width="24%" alt="sci-fi star sector"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/fic-ocean-globe.jpg" width="24%" alt="ocean planet globe"></a>
</p>
<p>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/site-aerial.jpg" width="24%" alt="site map over an aerial photo"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/site-topo.jpg" width="24%" alt="topographic site map with contours"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/site-aerial-contours.jpg" width="24%" alt="aerial site map with contours"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/site-assemblage.jpg" width="24%" alt="assemblage of lots, a colour each"></a>
</p>
<p>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/game-metroidvania.png" width="24%" alt="Metroidvania world map with ability gates"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/game-metro.png" width="24%" alt="metro diagram with placed station labels"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/fic-koppen.jpg" width="24%" alt="invented world coloured by Koppen climate"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/game-realms.png" width="24%" alt="political realms on an invented world"></a>
</p>
<p>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/game-nodemap.png" width="24%" alt="roguelike run node map"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/game-skirmish.png" width="24%" alt="fair two-player skirmish map"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/game-maze.png" width="24%" alt="maze with its solution"></a>
</p>
<p>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/3d-raytraced-terrain.jpg" width="24%" alt="raytraced 3D terrain"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/3d-stylized-city.jpg" width="24%" alt="stylized 3D city blocks"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/3d-extruded-hexbin.jpg" width="24%" alt="extruded hexbin data map"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/3d-voxel.jpg" width="24%" alt="voxel island"></a>
</p>

<p>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/geo-map.png" width="32%" alt="bedrock geologic map with cross-section"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/geo-block.png" width="32%" alt="geologic block diagram"></a>
  <a href="https://github.com/m4bwav/mapwright/wiki/Gallery"><img src="https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/geo-tectonic.png" width="32%" alt="plate tectonic map of a world"></a>
</p>

## What you can make

| You want | Ask for, or run | Out comes |
|---|---|---|
| An invented world | `gen world`, then `zoom` into a region | Coasts, rivers, climate, towns, roads and names, drawn in atlas, fantasy, parchment, Koppen climate and other looks |
| A game map | `gen metroidvania`, `gen nodemap`, `gen roomgrid`, `gen platformer`, `gen wfc`, `gen skirmish`, `gen metro`, `gen maze`, `gen realms` | Ability-gated world maps, run maps, floors, levels, tile maps, fair arenas, metro diagrams, mazes, kingdoms |
| A tabletop map | `gen dungeon`, `gen city`, `gen battle`, `gen hexcrawl` | Gridded maps for Foundry and other virtual tabletops, or Tiled, plus a player copy |
| A geologic map | `gen geology`, `gen tectonic` | Bedrock maps with strike and dip, cross-sections, stratigraphic columns, block diagrams (also as a 3D mesh), plate tectonic maps of a world, or plates fitted to the land of an imported map or drawn by hand |
| A world with a past, or a map in the far future | `gen drift` | A world whose land was made by its plates moving, or your map some million years on, with a strip of its stages and the reason for every range |
| The old continent your lands came from | `gen drift --back` | The lands of your map laid together as one, on the globe when your map shows a whole world, as a map of its own, with a strip of how they came apart |
| A science fiction setting | `gen sector`, `gen system`, `gen planet`, `gen deck` | Star charts, orbits, planet globes, ship deck plans |
| A map of a real place | `relief`, `site`, `sky` | Hillshaded relief, parcels over aerial photos and topo sheets, star charts |
| Help with a map file | `inspect`, `convert`, `measure`, `project`, `trace` | Answers about GeoJSON, GPX, KML, shapefiles and pictures, or the whole map in another projection |
| More from a map you already have | `import` | Your picture, heightmap, GeoJSON or Azgaar map as a world folder: restyle it, zoom in, add climate, roads, realms and travel times. A Watabou dungeon, city or village export becomes a dungeon or city folder |
| Hills, mountains, trees or hexes on your own map | `render map.png` with `--mountains`, `--hills`, `--forest`, `--hexes 10km` | Your picture with drawn symbols in the colours or outlines you name, or where `import` found high ground and woods, and a numbered hex grid at its real scale, or those alone on a clear layer |
| Open map data | `find`, `fetch` | Sources with their licence and a credit line |
| The map in another tool | `export` | Unity, Unreal, Godot, Roblox, Tiled, Universal VTT, 3D print, print PDF |

## Quick start

1. Install the plugin in your agent (or clone this repository).
2. Check that Python is ready: `python scripts/mpw.py doctor`
3. Ask your agent for a map, or try one yourself:

```
python scripts/mpw.py gen world --seed 7 --out isles.map
python scripts/mpw.py render isles.map -o isles.png --style fantasy
python scripts/mpw.py check isles.map
```

The same seed always gives the same map, so you can share a seed instead of a file.

## Site maps for land and real estate

`site` draws the lots you give it, as GeoJSON, over an aerial photo, over a topographic sheet, or over the photo with contour lines. One run makes all three on the same frame:

```
python scripts/mpw.py site --geojson scripts/data/site-sample.geojson -o pack/lots.png --views all --title "Example site"
```

| Sheet | File | Shows |
|---|---|---|
| Aerial | `lots-aerial.png` | What is on the ground now |
| Topo | `lots-topo.png` | Elevation tint, hillshade, contours in feet, elevation key |
| Aerial with contours | `lots-aerial-contours.png` | Slope read against what is on the ground |

The sample file holds invented lots, not real property lines. The same command also makes assemblage maps (a colour per lot) and neighbourhood maps (a wider frame with the neighbours in thin lines). [How to make site maps](references/site-maps.md) covers the GeoJSON, the options and what to check before you send one. Outlines and contours are approximate and never a survey.

## What's new: work on a map you already have

[![A page with a map, a range drawn on it, and buttons to raise or lower ground, make land or sea, move a coast or lead a river](https://raw.githubusercontent.com/wiki/m4bwav/mapwright/gallery/edit-page.jpg)](https://github.com/m4bwav/mapwright/wiki/Edit-A-World#draw-on-the-map)

- **Ink maps come alive** (1.36.0). `import --outline` reads a map drawn in lines on paper, where sea and land have the same colour, and closes the gaps in the coast. `--river-colour` adds its rivers and lakes (1.37.0), and drawn hills shape the land between the ranges (1.38.0). [Before and after](https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Imports#a-map-drawn-in-ink)
- **Your towns stay where they were** (1.39.0). `read map.png --towns towns.csv` finds the dots of the towns and draws a numbered close-up of each, so their names are quick to fill in. The marking page does it with one button. [See it](https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Imports#towns-found-by-their-dots)
- **Azgaar maps come over whole** (1.35.0). Give `import` your `.map` save or the full JSON export: coast, heights, rivers, lakes, towns, realms with their borders, and biomes. [See one](https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Exports)
- **Names on your map no longer turn into islands** (1.34.0). `import` sees lettering, frames and page margins for what they are, so coasts come out clean. [Imported maps](https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Imports)
- **Import by pointing** (1.33.0). `serve my-map.png --out mine --open` opens your picture in the browser. Box the legend, click the towns and name them, draw along the scale bar, press Import. [Import a map](https://github.com/m4bwav/mapwright/wiki/Import-Maps#mark-the-picture-in-your-browser)
- **Draw your changes on the map** (1.32.0). `serve mine --edit --out new --open` opens a page in your browser. Drag a new range, move a coast or lead a river, press Apply, and rivers, climate, towns and roads follow. Undo is one button. [Edit a world](https://github.com/m4bwav/mapwright/wiki/Edit-A-World#draw-on-the-map)
- **Drawn mountains without pointing** (1.31.0). `render map.png --symbols-from mine` puts peaks, hills and trees on your picture where `import` found high ground and woods.
- **Heights from light and shadow** (1.30.0). Does your map show its mountains by shading alone? `import --shaded-relief` works out high and low ground from it. On shaded maps of real countries it was a clear gain on seven of nine.
- **Round mountains, both ways** (1.29.0). `render --peaks hump` draws mountains as the round humps of old maps, and `import` now raises the land under humps on a map you already have.
- **Kingdoms from their names alone** (1.28.0). Does your map name its realms but draw no borders? List the names where they stand, and `gen realms` works out likely borders.
- **The legend read for you** (1.27.0). `read` finds the swatches of a legend and lists their exact colours, ready to paste into `import`.
- **Forests and deserts off a painted map** (1.26.0). Name the colours of its legend, and `import` keeps the biomes where they were painted.
- **Heights off a tinted map** (1.25.0). Give the colours of its legend, and `import` reads the heights a green-to-brown map paints instead of guessing them.
- **Ocean gyres** (1.24.0). `render WORLD --gyres` works out the currents from the winds and your coast: great gyres, fast warm currents on one side, cold ones on the other. On the real Earth it gets 17 of 18 named currents right.
- **Names off a picture** (1.23.0). List the towns, realms and ranges a picture shows in a small CSV, and `import map.png places.csv` keeps them where they stand.
- **Borders off a picture** (1.22.0). `import map.png --border-colour "#7b2d62"` reads the kingdoms from the lines between them, solid or dashed.
- **Kingdoms on the drawn map** (1.21.0). `render WORLD --realms DIR` puts the borders and names of your realms on the map in any style, and on every region you zoom into.
- **Your borders and capitals stay yours** (1.20.0). Countries in a GeoJSON file and states in an Azgaar save keep their borders, names and capitals, and `gen realms` draws them. `--capitals "First;Second"` grows new realms from the towns you name.
- **Drawn mountains become high ground** (1.19.0). `import` finds the peaks drawn on a picture by their shape and raises the land under them, so heights, climate and plates follow the drawing without a box or a colour.
- **Draw mountains, hills and trees on your picture** (1.10.0). `render map.png` with `--mountains`, `--hills` or `--forest` puts drawn symbols in the colours, boxes or outlines you name. Lettering and rivers stay clear, and `--layer` gives you the symbols alone. See [Draw on your map](https://github.com/m4bwav/mapwright/wiki/Draw-On-Your-Map).
- **Edit a world and keep the rest** (1.15.0). `edit` raises a range, moves a coast, makes land or sea, or turns a river, on a generated or an imported map. Water, climate, towns and roads run again, and the report says what changed. Everything out of reach stays as it was, and any edit can be undone. Shapes can be typed as points or drawn in a GIS and given as GeoJSON. `remake` makes the regions and realm maps cut from the world follow it (1.18.0).
- **Where your continents came from** (1.42.0). `gen drift --back --parent MAP --out old` closes the seas of any map: it lays the lands together by the coasts that face each other, shows how they came apart, and gives you the old continent as a map of its own. On a map of the whole world the lands move on the globe, so each comes back in full (1.44.0). On a map of a region, lands that run off the edge are completed beyond it, drawn paler because that part is made up (1.45.0). You can say which places lay side by side (`--beside "Recife+Douala"`) and where a land comes apart (`--cut`); with ten such pairs the real Earth goes back to the Pangaea of every atlas. On a made-up map it is a guess, and `--guess 2` gives another. [See it](https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Back)
- **Worlds with a past** (1.41.0). `gen drift --seed 11 --out past` breaks up one continent, moves the plates for 50 million years and builds the world they leave: coasts that fit each other, ranges where plates met, and a text that says why each range stands. `gen drift --parent MAP` runs your own map on. A rule of thumb, not a simulation of the Earth. [See it](https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Drift)
- **Draw the plates yourself** (1.40.0). `serve WORLD --plates --out plates --open` opens a page to sketch plate boundaries. Loose ends close, volcanoes and trenches appear, and a line that no plate motion suits is flagged. [See it](https://github.com/m4bwav/mapwright/wiki/Gallery-Your-Own-Maps-Browser#plates-drawn-by-hand)
- **Plates that would explain your map** (1.14.0). `gen tectonic --parent IMPORTED` fits plate boundaries to the mountains and coasts of an imported map: where plates close, part and slide, which side goes under, and where the volcanoes stand. It is one plausible answer among many.
- **A whole map in another projection** (1.13.0). `project map.png --from equirectangular --to eqdc` moves a picture or a vector file, and back. The picture is sized so no source pixel is lost, and the error there and back is measured and printed; with `--sample nearest` it is zero. 16-bit heightmaps keep their 16 bits (1.16.0).
- **A detailed map inside one hex** (1.12.0). `gen hexcrawl --parent DIR --hex 0807` opens one hex of a hexcrawl, a world or a region into small hexes. Child maps made apart agree on the sides they share.
- **A numbered hex grid at a real scale** (1.11.0). `--hexes 10km` lays hexes over your picture or over a world, region or city, numbered like a hexcrawl, and `--hex-table` lists what each one holds.
- **Import a map made elsewhere** (1.6.0). A picture, a greyscale heightmap, GeoJSON outlines or an Azgaar `.map` save becomes a world folder, and every world command runs on it. It keeps the coast, rivers, lakes, towns and names it finds, works out the rest, and tells you which is which. `--ignore` skips a legend or title. See [Importing maps](references/importing-maps.md).
- **Lakes that stay lakes** (1.43.0). An Azgaar map keeps its lakes at their own height with their names, and its rivers keep theirs. The save, the full JSON and the cells as GeoJSON all give the same world.
- **Heights for a flat drawing** (1.9.0). They are estimated from the coast, the rivers and the mountains you point at, so relief and climate have something to stand on.
- **Climate, currents, towns and realms at the map's real size** (1.8.0). `--km` states how wide it is. How well the results agree with a known original is measured in [TESTS.md](TESTS.md).
- **Watabou dungeons, cities and villages** (1.7.0, villages 1.43.0). The JSON export of One Page Dungeon goes on to Universal VTT, Tiled or a player copy. A city or village keeps its houses, walls or palisade, fields and woods, and gets its gates and bridges.

```
python scripts/mpw.py render my-map.png --forest "#4f8a63" --mountains "#a89f98" -o with-symbols.png
python scripts/mpw.py render my-map.png --km 400 --hexes 10km -o with-hexes.png
python scripts/mpw.py import my-world.map --out my-world
python scripts/mpw.py render my-world -o my-world.png --style fantasy
```

## What's new in 1.5.0

- **Geologic maps.** `gen geology` folds, tilts and faults a stack of layers, cuts it with the land surface and draws the bedrock map in the standard period colours, with strike and dip, a fault, a pluton, alluvium, a cross-section, a stratigraphic column and a block diagram. Proof bars check superposition, the section against the map and every dip against the folded surface.
- **Plate tectonic maps.** `gen tectonic --parent WORLD` draws the plates under a generated world: convergent, divergent and transform boundaries, subduction teeth, arc volcanoes and plate motion.
- **3D with polywright.** `block.obj` carries the block as a vertex-coloured mesh; polywright turns it (or any `export -o t.obj`) into a render, a print or a game asset.

## What's new in 1.4.0

- **Metroidvania world maps.** `gen metroidvania` lays areas behind ability gates (dash, double jump, swim, grapple, bomb, key) and proves the map completable, free of softlocks, and that every gate is needed.
- **Metro labels.** `gen metro` places station labels so none overlap or leave the canvas, and checks it in a bar.
- **Seasonal rain and a Koppen look.** Climate model 2 splits each year's rain by month, so worlds now get monsoon, savanna, Mediterranean and dry-winter climates; `render --style koppen` colours land by class.
- **Sector stars kept.** `gen system --sector-seed S --hex H` keeps the star the sector rolled (class, subtype, luminosity); `--sector-size` and `--sector-density` match a non-default sector.
- **Sky labels.** `sky` tries 16 spots per label, so the sample places all 16.

## What's new in 1.3.0

- **Eight more map types:** `gen nodemap` (roguelike run maps), `gen roomgrid` (room-grid floors), `gen platformer` (side-view levels), `gen wfc` (wave function collapse tiles; `--share` gives each map a terrain mix of its own), `gen skirmish` (fair arenas), `gen metro` (metro diagrams), `gen maze`, and `gen realms` (kingdoms on a world). Each has proof bars and byte-identical regeneration. See [Generate game maps](https://github.com/m4bwav/mapwright/wiki/Generate-Game-Maps).

## What's new in 1.1.0

- **Three site sheets from one run.** `site --views all` writes the aerial, topo and aerial-with-contours sheets on one frame, named after the `-o` file. A single sheet works as before.
- **A how-to for site maps** in [references/site-maps.md](references/site-maps.md), and a sample file of invented lots.

## What's new in 1.0.0

1.0.0 is the first stable release. It adds no new commands; it marks the command line, the recipe folders and the proof bars as settled, so maps you make now keep regenerating the same way.

- **Stable from here.** Command names, flags and recipe formats will not change in a 1.x release without a note on the [Versions and upgrading](https://github.com/m4bwav/mapwright/wiki/Versions-and-Upgrading) page. Recipes from any 0.x release still read and regenerate.
- **Since 0.40.0:** Tiled draw bars (0.41.0), relief maps of real places (0.42.0), showpiece looks for every map kind (0.43.0) and `site` parcel maps over aerial photos and topo sheets (0.44.0).
- **From 0.44.0 to 1.0.0** nothing changes in any output apart from the version number.

Full history: [CHANGELOG.md](CHANGELOG.md) and the [GitHub releases](https://github.com/m4bwav/mapwright/releases).

## Everything it does

<details>
<summary>The full feature list, with the version that added each</summary>

- **Game maps** (1.3.0, 1.4.0): `gen nodemap`, `roomgrid`, `platformer`, `wfc`, `skirmish`, `metro` (station labels placed without overlap since 1.4.0), `maze`, `realms` and `gen metroidvania` (areas behind ability gates, proven completable with no softlock). `render DIR` turns any of them into PNG or PDF.
- **Seasonal climate** (1.4.0): climate model 2 splits rain by month, so Koppen gives Am, Aw, Cs, Cw and Dw; `render --style koppen` draws it.
- **Site maps** (0.44.0): `site` outlines parcels or any GeoJSON polygons over an aerial photo (Esri or USGS) or a topo sheet with contours, foot labels and an elevation key. Since 1.1.0 `--views all` writes the aerial, topo and aerial-with-contours sheets on one frame from one run.
- **Inspect** a map file: GeoJSON, GPX, KML and KMZ, shapefiles, dBASE, PNG heightmaps with world files, GeoPackage and MBTiles. Feature counts, extent, properties and the CRS when the file states one.
- **Convert** between GeoJSON, GPX and KML, and read shapefiles into GeoJSON. Ring order is fixed on the way (shapefiles clockwise, GeoJSON counter-clockwise).
- **Measure** geodesic distance and bearing on the WGS84, GRS80 or Clarke 1866 ellipsoid, polygon area on the ellipsoid, and map scale conversions.
- **Project** points forward and back: Web Mercator, equirectangular, Mollweide, Lambert azimuthal equal-area, Robinson and Equal Earth.
- **Explain** projections, symbols and methods in plain words.
- **Generate** invented worlds: plates, erosion, rivers, lakes, climate and biomes; settlements ranked city, town and village; roads by least-cost paths; place names from a sound pattern. Child maps (zoom) keep the parent's coast, rivers, settlements, roads and names. `check` runs 16 proof bars on a world.

- **Render** a recipe folder to SVG, PNG or PDF in six looks (topographic, atlas, satellite, ink-and-parchment, blueprint, star-chart) with labels that never overlap, a legend of what is on the map, a scale bar and a north arrow; serve it as a pan and zoom page on 127.0.0.1; set styles or seeds side by side on one sheet.

- **Read** a map picture (0.3.0): size, colour classes, dominant colours, text when tesseract is installed and "not sure" when it is not; a georeference only from control points you give, with residuals and a world file; a checklist for an agent's own vision whose answers the script then checks.
- **Trace** a map picture to GeoJSON: water or any colour to polygons with holes, or thin features to centre lines, simplified, in pixels or georeferenced. A rendered world traced back lands within 0.3 px (median) of its own coastline.

- **Find** maps and data for a place, a time or a subject (0.4.0): a catalogue of open sources with the licence and credit line for each, plus optional live lookups (Nominatim, Wikimedia Commons, Library of Congress, OpenTopography with your own key).
- **Fetch** one file politely: a plain mapwright User-Agent, each source's rate kept across runs, a disk cache, and `sources.json` plus `CREDITS.txt` written beside the data. The never-scrape list (Google, Bing, Mapbox, OSM tiles and the rest) and bulk sets over a size cap are refused.

- **Cities, dungeons and battle maps** (0.5.0): `gen city` (streets, blocks, lots, wall and gates, districts, optionally sited on a world's settlement), `gen dungeon` (BSP rooms or caves, doors, lights), `gen battle` (square or hex grid, pixels per square), checked by reachability, whole-pixel grid and byte-identical regeneration bars, and `export` to Universal VTT (.dd2vtt) for Foundry and other tabletops.
- **Dungeons** (0.9.0): `gen dungeon --method cyclic` builds a lock-and-key dungeon graph first (two paths from start to goal, nested cycles, one-way doors) and raises it to rooms and corridors; every dungeon gets a goal at its far end; cave parameters are flags; `check --range` measures a generator's expressive range over 500 seeds and draws the heatmap. `fetch` records the licence of each geoBoundaries file from the API answer instead of assuming CC BY 4.0.

- **Block dungeons and ports** (0.13.0): `gen dungeon --method blocks` builds exit-matched block grids, and settlements are flagged as ports only on open sea coast; since 0.14.0 only the best-sheltered quarter of them.
- **Showpiece looks** (0.43.0): a hand-drawn `fantasy` style for worlds, regions and cities; `old-school` and `vellum` dungeons with hatched rock; cave chambers, lava glow and smooth walls; a `battlemat` battle style with trees, rubble, torchlight, swamp water and roads; star systems as charts with lit planet discs, sectors with subsectors, deck plans, and lit planet globes. Relief maps gain Natural Earth rivers, lakes and coasts, a print frame and a graticule, and run in about 2 s with numpy.
- **Relief maps of real places** (0.42.0): `relief --bbox W,S,E,N` draws a tinted, hillshaded map from open elevation tiles in six looks, with lakes, labels from a CSV, a scale bar and the credit line.
- **Tiled draw bars** (0.41.0): `export -o X.tmj` and `check DIR --tmj X.tmj` fail a map whose layers Tiled would draw hidden, faded, shifted or at the wrong tile size, or whose tile type names are out of order.
- **Deck dungeons** (0.40.0): `gen dungeon --deck` lays room cards (our own set) door to door from a seeded shuffled deck, discards cards that fit nowhere, and writes a walk that marks a wander check on every re-entry and ends only back at the start room.
- **Forks, charges, hooks and surveys** (0.39.0): `lint` gains `forks` (every junction needs a smell, draft, wear or repair hint on a branch; plan `forks: true`) and `lair-charge` (a solitary melee foe's rest square within twice its speed of every door; plan `solo`). `gen world --hook archipelago|desert|arctic|forest|mountain|ocean|steppe|swamp` presets sea level, plates and latitude; `--survey-report PCT` writes a player survey with a few wrong readings marked certain plus the GM truth. `gen region --prospects` writes per-cell fuel and ore prospects, depleted near settlements.
- **Strongholds, bases, traps and anchors** (0.38.0): `grow --stronghold STYLE` rolls a footprint shape and takes rooms and storeys from the style, with day and night shifts and break values on doors and windows (`--facade-only` for outside views). `lint` gains `traps` (separate trigger and effect areas, doors on lockdown rooms, a bypass on the owner route) and `base` (shift cover per floor, break values), and a lair now asks for a home hazard and a resident-only route. `gen hexcrawl --anchors-only --risk-rings` keys one anchor per feature and tiers hexes by distance from villages.
- **Caves, signals, growth and quarters** (0.37.0): `gen dungeon --method cave --cave-type` draws seven natural cave types, and the geography flags (rock, what lies above, water table, heat, humidity, built) tag passages with clearance, ceiling, climb surface, flooding, slick floors, collapse zones and a light overlay with a shadow band. `lint` gains a `signal` family (outposts on approach routes, a line-of-sight chain to the keep, fire load and secret exits). `grow` writes a room plan grown transition-first from one map edge, a trick every N-th transition, and a lair mode that caps empty areas. City districts carry the people who name the quarter and the shop kinds it holds.
- **Hexcrawl sandboxes** (0.36.0): `gen hexcrawl` grows a seeded fantasy wilderness hex map with four-digit column+row hex IDs, terrain features lettered once and listed A-Z, about a third of hexes keyed on purpose, a hazard and a top predator per terrain, and landmark sight radii, and writes a `sandbox.json` kit (overview, geography, rumor and encounter slots, keyed hexes) beside `map.svg`. `lint` checks a `sandbox.json`. The kit format follows Points of Light (Goodman Games); every word list is our own.
- **Hostile bases, doom tracks and open questions** (0.35.0): `lint` checks a hostile plan for warning cues on lethal rooms, baffle walls behind gates and a decoy beside the prize; a doom track as a closed path of linked rooms; omens per site kind; a way back from every one-way portal; and a 0-5 threat `cue` that should rise toward the goal. Locked doors, pits, hidden doors and the goal each get an open question.
- **Period lint** (0.15.0): `check --period 1700` lists every convention on the map that did not exist yet in that year. The ink-and-parchment style carries year 1600, so `check --style ink-and-parchment` runs the lint by itself (0.16.0).
- **Drainage and battle layout** (0.12.0): zoom windows with no sea drain through the edge where the parent's rivers leave, the rain-shadow bar skips arid windward sides, battle maps put the title and legend outside the grid, treasure always sits inside its room, and `legend` works on battle maps.
- **Paths, density and branches** (0.11.0): `path` on a cyclic dungeon fetches each key before its lock (`--ignore-locks` for the old search), `path --jps` runs jump point search on square grids, `export --nav` writes walkable rectangles and portals as JSON, `gen battle --density sparse|normal|dense` with a legend of what is on the map, and `gen dungeon --method cyclic --branches N` adds dead ends with treasure and secret doors.

- **Space** (0.6.0): `gen sector` (hex subsector or sector, worlds, connected jump routes, a T5 tab-delimited file; `--real` for twelve near stars placed by parallax), `gen system` (star, planets on stable orbits, moons, schematic and to-scale diagrams), `gen planet` (rocky, ice, ocean, gas giant, cratered moon or tidally locked sphere textures with no seam and no pole pinch), `gen deck` (ship or station deck plans, every room reachable from the airlock). `check` proves the route graph connected, star distances, orbit spacing, the seam and poles, and deck reachability; `export` writes a planet as a sphere PNG with a hand-off note for three.js and Blender.
- **Per-place seeds** (0.17.0): `gen sector --systems` writes every world's system; `gen system --sector-seed S --hex 0118` regenerates one alone, byte-identical, from a stable hash of seed and hex.
- **Region chunks** (0.18.0): `gen region --chunk COL,ROW [--chunk-km 250]` makes one chunk of the parent world with its own stable seed; reruns are byte-identical.
- **Agent-size navigation** (0.19.0): `export --nav --agent N` erodes the walkable squares for a body N squares wide before merging rectangles and portals.
- **Shape compactness** (0.26.0): `measure compact` gives Polsby-Popper, convex-hull ratio and contiguity per polygon, for districts, regions and generated provinces.
- **Map furniture and play aids** (0.27.0): settlement names with site words and a gloss each, `render --currents`, `--grid` and `--gazetteer`, a dungeon player copy (`export --to player`), sector hazard zones (`gen sector --hazards N`), and OSM boundary notes in `inspect`.
- **Book rules** (0.25.0): `sky` star charts from RA/Dec with sky period rules; world climate model 2 (ocean currents, mild west coasts, continentality, snowline by latitude, Koppen); orbits, temperatures, eccentricity and companion stars in `gen system`.
- **ControlNet style hold** (0.24.0): `aistyle --control canny` draws a hint from the map geometry so a stronger style (denoise up to 0.75) keeps the coast inside the bar.
- **Wide block halls** (0.23.0): `--corridor N` also works with `--method blocks`; halls and hub squares widen, agent 2 at corridor 2 reaches every room on 97 of 100 seeds.
- **Wide cyclic corridors** (0.22.0): `--corridor N` also works with `--method cyclic`; locks and keys hold across the whole gap.
- **Wide corridors** (0.21.0): `gen dungeon --corridor 2` (bsp, 1 to 3) carves corridors two squares wide with open gaps instead of one-square doors, so `path --agent 2` and `export --nav --agent 2` reach every room (100 of 100 seeds).
- **Agent-size paths** (0.20.0): `path --agent N` routes a body N squares wide on square dungeon and battle grids, with the same erosion.

- **Export** (0.7.0) to the tools that take a map further, each file read back and checked before it is reported:
  - engine heightmaps from a world or region: Unity RAW (16 bit, 2^n + 1), Unreal 16-bit PNG at landscape sizes, R16 or 16-bit PNG for Godot, a Roblox heightmap with a colormap of material colours, and a sidecar with metres per pixel, the height range and the import settings;
  - Tiled maps (.tmj) of dungeons, square battle maps and deck plans with a generated tileset, walls and doors as object layers and an optional CSV;
  - deck plans to Universal VTT and hex battle maps to PNG;
  - a terrain mesh (OBJ) with optional vertical exaggeration and a base that makes it a watertight print tile, plus a manifest in polywright's asset format;
  - print-ready PDF and PNG at A4, A3, Letter, Tabloid or a custom size, at a chosen DPI, with bleed and crop marks, through headless Chrome or Edge.

- **AI style pass** (0.8.0, optional): `aistyle` repaints a world or region map on your own ComfyUI server in four looks (painted atlas, ink and parchment, satellite, watercolour) and keeps the geography. The model gets the map without text; lakes, rivers, roads, symbols, labels, the legend, the scale bar and the north arrow are set in code on top. Each picture is measured against the map's own coast and gets a sidecar with the model, its licence class, the prompt, the seed and the numbers. Measured on 72 pictures: every one kept the coast at denoise 0.45 or below, none at 0.65. `--dry-run` works with no server.

- **Pathfinding** (0.10.0): `path` finds the cheapest route on dungeons, battle maps (square and hex), deck plans, worlds and regions and draws it on the map; `path --field` gives every cell its cost to the nearest goal and its next step, a flow field for many units; `travel` turns a world or region into walking hours by Tobler's hiking function; `check --chokepoints` lists the cells whose loss splits a map and the smallest cut from entrance to goal; `check --fair` compares starting points by their distance to resources and the ground each reaches first. Every A* cost equals plain Dijkstra on the test maps.

</details>

## More commands

```
python scripts/mpw.py doctor
python scripts/mpw.py inspect hike.gpx
python scripts/mpw.py convert hike.gpx hike.geojson
python scripts/mpw.py measure distance -41.32 174.81 40.96 -5.50
python scripts/mpw.py project mollweide 100 45
python scripts/mpw.py project world.png --from equirectangular --to eqdc --width 2000 -o conic.png
python scripts/mpw.py explain web-mercator
python scripts/mpw.py gen world --seed 7 --style nordic --out isles.map
python scripts/mpw.py zoom isles.map --out isles-south.map
python scripts/mpw.py check isles-south.map
python scripts/mpw.py names --sample 10 --style desert
python scripts/mpw.py names --list
python scripts/mpw.py render isles.map -o isles.png --style ink-and-parchment
python scripts/mpw.py label isles.map
python scripts/mpw.py legend isles.map --style atlas
python scripts/mpw.py style --list
python scripts/mpw.py serve isles.map
python scripts/mpw.py sheet isles.map --styles atlas,blueprint,star-chart -o pick.png
python scripts/mpw.py export isles.map -o isles.raw --size 1025
python scripts/mpw.py export isles.map -o tile.obj --print-mm 100 --exaggeration 20
python scripts/mpw.py export crypt.map -o crypt.tmj --csv
python scripts/mpw.py export ship.map -o ship.dd2vtt
python scripts/mpw.py export isles.map --to print -o poster --paper A3 --bleed 3
python scripts/mpw.py aistyle isles.map --look watercolour --dry-run
python scripts/mpw.py gen dungeon --seed 4 --out crypt
python scripts/mpw.py path crypt --from 42,29 --to 24,34
python scripts/mpw.py check crypt --chokepoints --fair
python scripts/mpw.py aistyle isles.map --look painted-atlas --host http://127.0.0.1:8188
```

## Install

Google Antigravity: `agy plugin install https://github.com/m4bwav/mapwright`.

## Tests

`python -m unittest discover -s tests`. Distances match Geoscience Australia's Vincenty example and GeographicLib's documented values to a millimetre. The tests need no GPU and no network; `tests/aistyle_grid.py` is the harness that measured the style pass on a real server.

## Licence

MIT. See [LICENSE](LICENSE). Security reports: [SECURITY.md](SECURITY.md).
