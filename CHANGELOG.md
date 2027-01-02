# Changelog: mapwright

Every change to [skills/mapwright/SKILL.md](skills/mapwright/SKILL.md) and its companions, newest first, each with the reason. Reasons cite lessons in [LEARNINGS.md](LEARNINGS.md) (`L-`) and test runs in [TESTS.md](TESTS.md) (`T-`).

Entry shape: `### C-YYYYMMDD-n · date · one-line summary`, then `because:`, `files:`, and a sentence on what changed.

## Unreleased

### C-20270101-2 · 2027-01-01 · 1.47.0: `site --base street` puts the outlines on a street map
- because: a report of land sites needed a map that shows where each site is in its area. `--base topo` is an elevation tint with no roads or names, and an aerial photo two miles across names nothing.
- files: scripts/mpw_site.py (STREET, TILES, site_svg, VIEWS, ALL_VIEWS), scripts/mpw.py (site --base), tests/test_site.py, references/site-maps.md, references/cli-render.md, skills/mapwright/SKILL.md, version files
- `site --base street` draws the outlines over USGS Topo tiles from The National Map: roads, street and place names, water and county lines, in the public domain, for the United States only. Outlines and labels are dark, as on the topo sheet. `--views` takes `street` by name; `--views all` still writes the same three sheets.
- The map stops at zoom 16 (about 2 m a pixel). Framed tighter than that it warns and says to widen `--bbox` or use the aerial base for the lot itself.

### C-20270101-1 · 2027-01-01 · 1.46.0: names too small to read on paper are named, and the repository is 200 MB smaller
- because: R-20270101-1, T-20270101-1. Rule 14 in cartography-design.md asks for 6 pt in print; nothing looked. The tile cache of `relief` and `site` had been committed with 1.2.0.
- files: scripts/mpw_export.py (page_labels, label_note), scripts/mpw.py (export prints WARN), scripts/mpw_relief.py and mpw_site.py (cache_dir), .gitignore, .mpw-tiles (removed), tests/test_export.py, tests/test_relief.py, references/cartography-design.md, references/cli-export.md, ai-docs/notes/books.md, version files
- `export --to print` measures every name at the size of the paper: how many are under 6 pt, the smallest one, and the smallest paper on which none is. It warns and does not fail; the numbers stand in the `.print.json` as `label_sizes`. In `--json` the new bar has `ok: null` when it warns.
- Ten kinds with a drawing of their own (metro, hexcrawl, maze, nodemap, skirmish, geology and others) print too. They had ended with "No such file: mesh.json", though the reference says any kind prints.
- Every install since 1.2.0 carried 198 MB of elevation tiles and Natural Earth files nobody asked for. They are out of the repository, a new cache folder keeps itself out of git, and a test holds the size. An old clone keeps them in its history.

### C-20261223-1 · 2026-12-23 · 1.45.0: old continents in full, on maps of a region
- because: a map of a region shows only parts of its continents, so the old continent made from it was a patchwork of sections with ruler-straight edges, where a map of the past shows whole lands merged (wishlist W14).
- files: scripts/mpw_beyond.py, scripts/mpw_back.py, scripts/mpw_strip.py, scripts/mpw_import.py, scripts/mpw.py, tests/test_beyond.py, tests/test_back.py, tests/test_import.py, references/geologic-maps.md, references/cli-generate.md, skills/mapwright/SKILL.md, README.md, TESTS.md, LEARNINGS.md, plugin.json, .claude-plugin/plugin.json
- `gen drift --back` completes every land that runs off a map of a region. The fit still goes by the real coasts alone. Then the old continent is completed as one, cut where its lands tore apart, and each part goes with its land to where that lies today. So the made-up parts fit each other too, ranges go on past the edge, and OLD covers more than the map did.
- The made-up coast leaves the map in the direction the real one had and is as calm or as ragged as the coasts beside it. Long bends set in slowly.
- What is made up is drawn paler, with a dashed line where your map ends, and the story says how much of the land it is. Another `--seed` completes the lands another way, `--no-beyond` ends them at the edge as before.
- On 48 maps cut out of worlds that are known in full, the made-up land is as large as the real one all together, and 62 percent of it stands where there is land. It is one way the lands may go on, not what is there.
- A strip of sea along the edge, which a picture with a border has and the `heights.png` of a region too, is no longer taken for a coast.
- Islands that ride with no land are drawn grey on the picture of today, as they are on a globe.
- `check` has a fifth bar for such a folder: inside the edge of your map the wider map is your map.
- The help of `--window` gives its unit: map units of the parent, 0 to 1000.
- Fixed: `import` of a picture whose rows come out even between two counts, such as 900 by 790 pixels at 16,000 cells, no longer fails.
- Folders written by earlier versions keep their bytes.

### C-20261222-33 · 2026-12-22 · 1.44.1: an option value may start with a minus on every Python
- because: Python before 3.14 refused `--center -98,39` and `--bounds -125,24,-66,50` with "expected one argument": argparse took anything after a minus for an option unless it was a plain number. On 3.14 the same command ran.
- files: scripts/mpw.py (`_Parser`), tests/test_mpw.py, version fields
- `--center=-98,39` still works. The references and the wiki write it that way, because it runs on every version.

### C-20261222-32 · 2026-12-22 · 1.44.0: old continents in full, on the globe
- because: the way back laid together only what lies inside the frame, so a continent that runs off the map came back as a corner of itself, and the old land looked cut out with scissors (wishlist W14).
- files: scripts/mpw_globe.py, scripts/mpw_pangaea.py, scripts/mpw_back.py, scripts/mpw_strip.py, scripts/mpw_drift.py, scripts/mpw_edit.py, scripts/mpw_import.py, scripts/mpw.py, tests/test_pangaea.py, tests/test_back.py, tests/test_azgaar.py, references/geologic-maps.md, references/cli-generate.md, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, LEARNINGS.md, plugin.json, .claude-plugin/plugin.json
- `gen drift --back` on a map of the whole world moves the lands on the globe. Every continent comes back in full, keeps its shape and size also near the poles, and can go over the edge of the map. The old lands are drawn from above their middle beside the globe of today, and the stages as ovals.
- `--beside "Recife+Douala"` names two places that lay side by side, and `--cut` draws a line along which a land comes apart, or one through a strait that sets an island free. The rest is fitted round them. Several go in one text with `;` between them. Both work on maps of a region too, where the story now says how many lands end at the edge of the map.
- With ten such pairs the real Earth goes back to the Pangaea of the atlases, 429 km from the published places on average. Without hints only South America finds its place, and the reference says so.
- On 48 globes with a known past 285 of 326 pairs of lands come back to within 300 km of where they lay. Pushing them straight together does that for one. An invented planet has no common past, so its coasts meet mostly at points; the reference says that too.
- An island that lies in the way of another land, or too far out, is left out of the old map and drawn without a colour on the globe of today.
- Coasts near a pole are drawn smooth, where a map of the world pulls them out into steps.
- A strip of a land that a plate border leaves on the next plate stays with its land. One such strip could hold two continents apart.
- A map that does not know the depths of its sea (a flat blue, or heights that were guessed) no longer turns pale in the last stage.
- `import` of a whole world in degrees is 360 degrees wide without `--bbox`, where it was 396, and its estimated relief has no spokes round the poles.
- Folders written by earlier versions keep their bytes.

### C-20261222-31 · 2026-12-22 · 1.43.0: real exports keep their lakes and names, and villages
- because: the readers for other generators had mostly been tried on small files written for the tests, and real maps lost most of their lakes (wishlist W1).
- files: scripts/mpw_azgaar.py, scripts/mpw_import.py, scripts/mpw_human.py, scripts/mpw_watabou.py, scripts/mpw_places.py, scripts/mpw.py, tests/test_azgaar.py, tests/test_watabou.py, references/importing-maps.md, references/fantasy-maps.md, references/cities-and-dungeons.md, skills/mapwright/SKILL.md, README.md, TESTS.md, LEARNINGS.md, plugin.json, .claude-plugin/plugin.json
- A lake of an Azgaar map keeps its water level and its name. Four real saves hold 24 lakes: 23 stay, where 5 stayed before, some of them in part. A lake with a narrow neck stays one lake.
- Rivers keep their own names: 419 of 424 in those saves. A short side stream no longer gives its name to the main river. A lake or river that shares its name with a town is called "Lake Driz" or "Dorg River".
- The full JSON export no longer loses the middle of a large lake to the sea. The cells exported as GeoJSON now bring heights, lakes and biomes; until now only the coast and the borders were read.
- `import` reads the JSON of Watabou's Village Generator: houses, paths, palisade, square, fields, woods, water and piers. Villages are drawn with pale paths and a fence of stakes.
- Imported cities and villages get a bridge wherever a road crosses water, and `check` walks the roads to see that none is missing.
- A file called `hervey_s_crossing.json` gives "Hervey's Crossing". Parts of an export that the reader does not know are named in the output.
- A picture of a map keeps its low lakes as well: from the tinted example of the wiki 54 percent of the lake area is read, before 13 percent.
- A player copy of an imported dungeon keeps the way each door faces, and `check` says that a handout is not made from its recipe instead of failing it.
- Folders written by earlier versions keep their bytes.

### C-20261222-30 · 2026-12-22 · 1.42.0: the old continent a map came from
- because: a finished map does not say where its continents came from, and a mapmaker who wants to know has to cut the lands out and push them together by hand (wishlist W14).
- files: scripts/mpw_back.py, scripts/mpw_drift.py, scripts/mpw_strip.py, scripts/mpw_human.py, scripts/mpw_gen.py, scripts/mpw_geology.py, scripts/mpw_find.py, scripts/mpw.py, tests/test_back.py, tests/test_find.py, references/geologic-maps.md, references/cli-generate.md, references/cli-find.md, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, LEARNINGS.md, plugin.json, .claude-plugin/plugin.json
- `gen drift --back --parent MAP --out OLD` lays the lands of a map together by the coasts that face each other. OLD is a world folder with the old continent on it, a strip of six stages up to the map, a picture with the lands of today laid side by side, and the story in words. Nobody lives there, so it has no towns or roads.
- The land breaks up again in order, the widest sea first. The time follows from the width of the seas at 4 cm a year (`--speed`), or `--myr` sets it. `--guess 2` to `--guess 5` give other arrangements.
- It runs on generated, imported and drifted worlds. On a plate map the plates say what the pieces are, so a land can come apart along a line drawn by hand.
- Four new bars check that every land keeps its shape and size, that hardly any land goes over other land on the way, that the lands form one piece, and that the run ends with the map of today.
- It is a guess and says so. On open data of the real coasts South America comes to lie 236 km from its published place beside Africa, turned as published.
- Fixed: `fetch` took the first source on a host for the owner of every file there. A file from GitHub could get the credit and the licence of another project, and heights of Mars those of the Moon. The address now decides, and an unknown repository needs `--licence` and `--credit`.

### C-20261222-29 · 2026-12-22 · 1.41.0: worlds with a past, and maps some million years on
- because: the plates of a world were a still picture, so its ranges and seas had no past, and nobody could see what the plates of a map would do next (wishlist W13).
- files: scripts/mpw_drift.py, scripts/mpw_strip.py, scripts/mpw_plates.py, scripts/mpw_geology.py, scripts/mpw_import.py, scripts/mpw_edit.py, scripts/mpw_gen.py, scripts/mpw.py, tests/test_drift.py, references/geologic-maps.md, references/realistic-land.md, references/cli-generate.md, skills/mapwright/SKILL.md, README.md, TESTS.md, LEARNINGS.md, plugin.json, .claude-plugin/plugin.json
- `gen drift --seed N` starts from one large continent, moves the plates for 50 million years (`--myr`) and builds the world they leave. Seas open between coasts that fit each other, ranges rise where plates close, and volcanoes stand behind the trenches.
- `gen drift --parent MAP` runs a map on: a generated or imported world, plates fitted or drawn by hand, or a drifted world from where it stopped. Lands and ranges that can still be recognised keep their names. The parent is not changed.
- The folder also holds a strip of six stages, the plates with the sea floor by age, and the story: what tore apart, what met, what went under, and why each range stands. Four new bars check the run.
- `gen tectonic` on a drifted world shows the plates of its run. `edit` and `names` keep the run and tell the story again.
- It is a rule of thumb with published numbers, not a simulation of the Earth. Plates shift and do not turn, and the map has an edge.
- Fixed: the bars on rain shadow and yearly range took the wind from each cell's own latitude, while the climate has one wind for a row of cells, so a right world near the edge of a wind belt could fail. They now use the same wind. No map changes.
- The skill text had the `render` and `relief` lines twice; each stands once now.

### C-20261222-28 · 2026-12-22 · 1.40.0: draw the plate boundaries yourself
- because: `gen tectonic` could draw a world's own plates or fit some to the land, but nobody could say where a boundary runs, so a mapmaker with plates in mind had no way to put them on the map (wishlist W12).
- files: scripts/mpw_bounds.py, scripts/mpw_sketch.py, scripts/data/plates.html, scripts/mpw_plates.py, scripts/mpw_geology.py, scripts/mpw_draw.py, scripts/mpw.py, tests/test_bounds.py, references/geologic-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `gen tectonic --boundary "closing:X,Y X,Y"` (repeatable) or `--lines FILE.geojson` draws plates from lines. Loose ends are joined or carried on until they meet something, and each one is reported.
- `serve WORLD --plates --out NEW` is a page to draw them on. The plates change with every line. It can start from the plates that fit the land.
- One motion is searched for each plate, and the kind of every boundary follows from it. A line that is not the kind asked for along 70 percent of its length is reported with the reason.
- The fit is unchanged: folders of 1.39.0 have the same bytes.

### C-20261222-27 · 2026-12-22 · 1.39.0: finds the towns on a picture
- because: a picture's towns came in only when somebody measured the pixel of each dot by hand, so on a map with dozens of towns most imports got made-up ones instead (a gap in wishlist W1).
- files: scripts/mpw_towns.py, scripts/mpw.py, scripts/mpw_import.py, scripts/mpw_marks.py, scripts/data/marks.html, tests/test_towns.py, tests/test_marks.py, tests/test_realms.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `read PICTURE --towns FILE.csv` finds the round dots, writes the list `import` takes with the names left empty, and draws numbered close-ups to read the names from. The lettering itself is still read by a person or an agent.
- The marking page has a "Find the towns" button. Each name field moves the map to its town, and Enter goes on to the next.
- A town in the list may have no name: it gets a new one, and the import says how many did. Other kinds still need a name.

### C-20261222-26 · 2026-12-22 · 1.38.1: the description fits every agent
- because: Copilot CLI drops a skill whose description is over 1,024 characters (the limit of the Agent Skills format) and Codex cuts it there, so the skill was missing in one agent and lost its last triggers in the other (https://docs.nvidia.com/skills/skillevaluator/harness-check)
- files: skills/mapwright/SKILL.md (description), tests/test_skill_header.py, plugin.json, .claude-plugin/plugin.json
- The description went from 1117 to 1019 characters and keeps its triggers. It also names projections now, which it never did.

### C-20261222-25 · 2026-12-22 · 1.38.0: `import` reads drawn hills
- because: a map with drawn mountains usually shows hills too, as small arcs, and `import` passed over them, so the land between the ranges came out flat or high by guess (a gap in wishlist W6).
- files: scripts/mpw_symbols.py, scripts/mpw_import.py, scripts/mpw_outline.py, tests/test_symbols.py, tests/test_outline.py, references/importing-maps.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `import` finds hill arcs by their shape and gives that ground a middle slope between plain and mountains. `--no-find-mountains` leaves both kinds out. Pictures without hill arcs import as before.
- Fixed: with `--outline`, two boxes on the edge of the picture (a legend and a compass) could cut the sea in two, and one half came in as land.

### C-20261222-24 · 2026-12-22 · 1.37.0: `import --river-colour` reads rivers and lakes drawn as lines
- because: `import` took thin blue areas as rivers, so rivers drawn as fine lines on paper were lost, and lakes on a line map had to be named by hand (a gap in wishlist W1).
- files: scripts/mpw_lines.py (new), scripts/mpw_import.py, scripts/mpw.py, scripts/mpw_marks.py, scripts/data/marks.html, tests/test_outline.py, tests/test_marks.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `--river-colour #rrggbb` follows lines of that colour on the land, also where a thin line has blended with the paper. Works with and without `--outline`.
- A closed line of that colour is the shore of a lake.
- Coloured edges of letters are left out: they lie against darker ink, and rivers do not.
- The marking page has a Rivers tool that picks the colour off the picture.

### C-20261222-23 · 2026-12-22 · 1.36.0: `import --outline` reads maps drawn in lines
- because: an ink map on paper has the same colour at sea and on land, and `import` finds the sea by its colour, so such a map was refused or came in wrong (a gap in wishlist W1).
- files: scripts/mpw_outline.py (new), scripts/mpw_import.py, scripts/mpw.py, scripts/mpw_marks.py, scripts/data/marks.html, tests/test_outline.py (new), tests/test_marks.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `--outline` takes as sea what can be reached from the edge of the picture without crossing a line. Gaps in the coast are closed; how wide they are is found from the picture, and `--gap PX` sets it.
- `--sea-at X,Y`, repeatable, names the seas and lakes when the land runs off the picture or a lake should count.
- The marking page (`serve PICTURE --out NEW`) has a tick box for such maps and a Water tool.
- Lakes that are not named are land, and rivers drawn as lines are not read. The output says so.

### C-20261222-22 · 2026-12-22 · 1.35.0: Azgaar maps keep their rivers, realms and biomes
- because: newer saves of Azgaar's Fantasy Map Generator hold no drawn rivers or states, so an import lost them unless both were exported by hand, and its JSON export could not be read (gaps in wishlist W1).
- files: scripts/mpw_azgaar.py, scripts/mpw_import.py, scripts/mpw.py, tests/test_azgaar.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- A `.map` save stores rivers, states and biomes by packed cell, but not where those cells lie. `import` now works their places out from the grid of the save, by the generator's own rule.
- `import` reads the JSON export with all data ("Full"), which holds the cells themselves, and the one with packed cells.
- Biomes of the save are kept. A wetland has no counterpart here, so the ground beside it goes on.
- A river or cell file given after the save still wins over what the save says.
- Tried on real files: four saves from versions 1.112 to 1.154, and a JSON export of 1.163.2.

### C-20261222-21 · 2026-12-22 · 1.34.0: lettering and page margins are no longer land
- because: on a map with names across its coasts, `import` read the white rims of the letters as islets, and a white frame or page margin as land around the sea (a trap listed since 1.6.0; gap in wishlist W1).
- files: scripts/mpw_import.py, tests/test_import.py, references/importing-maps.md, ai-docs/tools/gallery_run.py, AGENTS.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json, scripts/mpw.py, skills/mapwright/SKILL.md
- The white rim of a letter, and whatever lies between the letter and its rim, now takes the side of the ground around it, as the letter itself did. White land, such as snow, stays land.
- A band of one colour along all four sides that ends sharply is a frame or margin and is left out. The command says how wide it was.
- Importing a picture again can give a cleaner coast than before. Folders imported earlier do not change and still pass `check`.
- `ai-docs/tools/gallery_run.py` runs the commands of a wiki gallery page and lists those that fail.

### C-20261222-20 · 2026-12-22 · 1.33.0: a page to mark a picture before its import
- because: a good import needed pixel boxes for the legend, a list of towns with their pixels, a border colour and the width in km, all typed (gap in wishlist W1).
- files: scripts/mpw_marks.py, scripts/data/marks.html, scripts/data/page.css, scripts/data/draw.html, scripts/mpw_draw.py, scripts/mpw_import.py, scripts/mpw.py, tests/test_marks.py, references/importing-maps.md, references/cli-render.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `serve PICTURE --out NEW` opens a page over the picture: box what is not map, click and name towns and realms, outline mountains, pick the sea and border colours, draw along the scale bar, tick shaded relief. Import shows the result. Marks can be changed and imported again.
- The page runs the `import` command itself and shows it. The marks are kept in `NEW-marks.csv` and `NEW-marks.geojson`.
- `import PICTURE marks.geojson` places a GeoJSON file by pixels when its header says so (`"mapwright": {"coordinates": "pixel", "width": W, "height": H}`).

### C-20261222-19 · 2026-12-22 · 1.32.0: a page to draw changes on
- because: an edit had to be typed as numbers or drawn in a GIS, which most people who draw maps do not use (gap in wishlist W2).
- files: scripts/mpw_draw.py, scripts/data/draw.html, scripts/mpw.py, scripts/mpw_edit.py, tests/test_draw.py, references/editing-worlds.md, references/cli-render.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `serve WORLD --edit --out NEW` opens a page on this computer: draw a range, a coast, land, sea or a river over the map and press Apply. It runs the same `edit` as the command, shows the report and draws the map again. Undo takes off what was done in this sitting. `--in-place` works on the folder itself, `--open` opens the browser.
- The page loads nothing from the internet. The server answers on 127.0.0.1 only, and only to its own page.
- A river refused for running uphill now says when the line met other water on the way.

### C-20261222-18 · 2026-12-22 · 1.31.0: drawn symbols placed from an imported map
- because: `render PICTURE` drew mountains, hills and trees only where someone pointed, although `import` had worked out where they are (gap in wishlist W8). And a peak whose foot met a road, a river or a letter was filled with that colour.
- files: scripts/mpw_texture.py, scripts/mpw.py, tests/test_texture.py, references/cli-render.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `render PICTURE --symbols-from DIR` takes the mountains, hills and forests from the world folder `import` made of the same picture. An area named with `--mountains`, `--hills` or `--forest` beats it.
- Symbols over a picture are filled with the usual colour of the ground around the foot. Pictures rendered before can differ in a few fills.

### C-20261222-17 · 2026-12-22 · 1.30.0: heights from shaded relief
- because: a map that shows its mountains only by light and shadow gave no heights on import (gap in wishlist W6).
- files: scripts/mpw_shading.py, scripts/mpw_import.py, scripts/mpw_tints.py, scripts/mpw.py, tests/test_shading.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `import PICTURE --shaded-relief` estimates the heights from the light and shadow of the picture. `--shaded-relief se` names another corner for the light. `--high-m` sets the metres of the highest ground.
- The order of the land from low to high comes from the picture, the metres do not. Smooth high plateaus and ice caps come out too low.
- Without the option nothing changes.

### C-20261222-16 · 2026-12-22 · 1.29.0: mountains drawn as round humps
- because: many hand-drawn maps show mountains as round humps, and `import` read no height from them (gap in wishlist W6).
- files: scripts/mpw_symbols.py, scripts/mpw_render.py, scripts/mpw_texture.py, scripts/mpw.py, tests/test_symbols.py, references/importing-maps.md, references/cli-render.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `import PICTURE` finds round humps by their shape when they are the mountains of the map. Pictures with pointed peaks, or with none, give what they gave before.
- `render --peaks hump` draws mountains that way, in the fantasy styles and over a picture; `--peaks` also picks among the five outlines there were. Without the option every map keeps its bytes.

### C-20261222-15 · 2026-12-22 · 1.28.0: realms grown from their names on a map
- because: many maps write the names of their realms and draw no borders, and `import` refused a `realm` row without `--border-colour` (gap in wishlist W7).
- files: scripts/mpw_import.py, scripts/mpw_more.py, tests/test_realms.py, references/importing-maps.md, references/more-map-types.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `realm` rows in the list of places are kept as `seats` in import.json, and `gen realms` grows each realm from its name and its capital (recipe `params.by` = `seats`). Folders without seats keep every byte.

### C-20261222-14 · 2026-12-22 · 1.27.0: the colours of a legend, read off the picture
- because: `import --height-colours` and `--biome-colours` want the exact colours of the legend, and `read` gave only the commonest colours of the whole picture: 2 or 3 of the 7 to 10 biomes on twelve test maps.
- files: scripts/mpw_legend.py, scripts/mpw_read.py, scripts/mpw.py, tests/test_legend.py, references/importing-maps.md, references/reading-map-pictures.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `read PICTURE` finds the swatches of the legend and lists their colours, their places and a line to paste into `import`. `--legend x0,y0,x1,y1` looks closer inside a box.
- Erosion after an edit was tried and left out: it changes a raised range by 3 to 5 percent (TESTS T-20261222-14).

### C-20261222-13 · 2026-12-22 · 1.26.0: biomes read from the colours of a picture
- because: a map that paints its forests and deserts lost them on import, and computed ones took their place (gap in wishlist W3).
- files: scripts/mpw_tints.py, scripts/mpw_import.py, scripts/mpw_gen.py, scripts/mpw_edit.py, scripts/mpw.py, tests/test_tints.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `import PICTURE --biome-colours "#rrggbb=desert,..."` keeps the painted biomes, in regions and through edits too (recipe key `params.biomes`). Painted rock marks high ground. A folder without the key keeps every byte.

### C-20261222-12 · 2026-12-22 · 1.25.0: heights read from the tints of a picture
- because: a map painted in height tints states its heights, and the import threw them away and guessed (gap in wishlist W6).
- files: scripts/mpw_tints.py, scripts/mpw_import.py, scripts/mpw.py, tests/test_tints.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `import PICTURE --height-colours "#rrggbb=metres,..."` reads heights by colour, smooth or in flat bands (`--height-bands`), through a hillshade and past lettering. Without the option an import keeps every byte.

### C-20261222-11 · 2026-12-22 · 1.24.0: ocean gyres
- because: currents were a rule by coast and latitude, so a map showed arrows at the coasts and no circulation (gap in wishlist W4).
- files: scripts/mpw_gyres.py, scripts/mpw_render.py, scripts/mpw.py, tests/test_gyres.py, references/cli-render.md, references/realistic-land.md, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `render WORLD --gyres` solves the wind-driven circulation of the sea around the map's coast and draws it as streamlines, warm, cold or along. The climate keeps its rule, and a map without the option keeps every byte.

### C-20261222-10 · 2026-12-22 · the style pass waits for a busy ComfyUI
- because: one poll that a loading server left unanswered ended `aistyle` while its picture was still being made, and time behind other jobs used up the 15 minutes; found when sibling plugins had the same loop.
- files: scripts/mpw_aistyle.py (`Comfy.wait`, `Comfy.fetch`), tests/test_aistyle.py
- An unanswered poll or download is asked again. The time limit counts from the start of the job. Five refused connections in a row end the wait: the server is gone, and its queue with it.

### C-20261222-9 · 2026-12-22 · 1.23.0: names and towns of a picture, given as a list
- because: a map imported as a picture lost its towns and names; the import computed new ones, and a GeoJSON of the old ones needed a georeference (gap in wishlist W1 and W7).
- files: scripts/mpw_import.py, scripts/mpw_human.py, scripts/mpw.py, tests/test_realms.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `import map.png places.csv` takes towns, capitals, realms, rivers, lakes, seas, land and ranges by pixel. Names go to the nearest feature of their kind, and names without one are listed. The import summary now prints how borders were found. Without a list an import keeps every byte.

### C-20261222-8 · 2026-12-22 · 1.22.0: realm borders read from a picture
- because: a political map imported as a picture lost its borders, and `gen realms` grew others in their place (gap in wishlist W1).
- files: scripts/mpw_regions.py, scripts/mpw_import.py, scripts/mpw.py, tests/test_realms.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `import PICTURE --border-colour #rrggbb` turns the areas enclosed by lines of that colour into realms. Names on the picture are not read, so the realms are numbered. Without the option an import keeps every byte.

### C-20261222-7 · 2026-12-22 · 1.21.0: realm borders on the main map
- because: realms could only be seen as a flat diagram of their own; the drawn map of a world showed no borders (gap in wishlist W7).
- files: scripts/mpw_borders.py, scripts/mpw_render.py, scripts/mpw.py, tests/test_realms.py, references/cli-render.md, references/geologic-maps.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `render WORLD --realms DIR` draws the borders and names of a `gen realms` folder in every map style, on the world and on regions cut from it. Without the option a map keeps every byte.
- `gen tectonic` no longer asks for marked mountains on a map whose mountains were marked or found.

### C-20261222-6 · 2026-12-22 · 1.20.0: realms follow the imported map
- because: `gen realms` on an imported map ranked its towns by a computed score, so a village could become a capital while the map's own capital did not; and borders that came with a map were dropped (gaps left in wishlist W1 and W7).
- files: scripts/mpw_import.py, scripts/mpw_more.py, scripts/mpw.py, tests/test_realms.py, references/importing-maps.md, references/more-map-types.md, references/cli-generate.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
- `import` keeps country polygons of a GeoJSON file and the states of an Azgaar save (its drawn states layer, or its cells exported as GeoJSON). `gen realms` draws them with their names and capitals.
- Without borders, realms start from the marked capitals of the map, then its largest towns. `--capitals "First;Second"` names them.
- Polygons tagged `sea` or `ocean` no longer count as land.
- New recipe keys `by` and `capitals`. A realms recipe without them grows as before.

### C-20261222-5 · 2026-12-22 · 1.19.0: drawn mountains found by their shape
- because: a picture without heights gave good ground only when someone boxed its mountains by hand or named their colour; the peaks drawn on it were ignored (gap left in wishlist W6).
- files: scripts/mpw_symbols.py, scripts/mpw_import.py, scripts/mpw.py, tests/test_symbols.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`import PICTURE` looks for peaks (two steep sides that meet in a point, four or more in a group, not in a line of lettering) and marks the ground under them as mountains. Marks given by box, colour or GeoJSON replace the ones found. `--no-find-mountains` turns it off. Folders imported before keep their heights.

### C-20261222-4 · 2026-12-22 · 1.18.0: maps made from a world follow its edits
- because: after `edit`, regions, realm maps and plate maps still showed the old world, and each had to be made again with its first options (gap left in wishlist W2).
- files: scripts/mpw.py, tests/test_edit.py, references/editing-worlds.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`remake DIR` makes a folder again from its recipe and says which files changed. `--parent` makes it from another folder.

### C-20261222-3 · 2026-12-22 · 1.17.0: draw the shapes of an edit
- because: the shape of a new coast or island had to be typed point by point (gap left in wishlist W2).
- files: scripts/mpw_edit.py, scripts/mpw.py, tests/test_edit.py, references/editing-worlds.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`edit WORLD ACTION plan.geojson` takes points, lines and outlines drawn over the world's `features.geojson`, one edit for each. A file in degrees or pixels is refused.

### C-20261222-2 · 2026-12-22 · 1.16.0: heightmaps in another projection; symbols keep clear of coloured roads
- because: `project` refused 16-bit heightmaps, and symbols drawn over a picture covered roads in any colour but ink or blue (gaps left in wishlist W9 and W8).
- files: scripts/mpw_project.py, scripts/mpw_texture.py, scripts/mpw.py, tests/test_project_files.py, tests/test_texture.py, references/cli-read-write.md, references/cli-render.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`project` moves a 16-bit grey PNG and writes 16 bits, with the error in height steps. `render PICTURE --avoid "#8a5a3a"` keeps areas of a colour free of symbols. Runs without the option and with 8-bit pictures give the same bytes as before.

### C-20261222-1 · 2026-12-22 · 1.15.0: edit a world and keep the rest
- because: one coast, range or river could not be changed without making the whole map again, with new towns and names (wishlist W2).
- files: scripts/mpw_edit.py, scripts/mpw_gen.py, scripts/mpw_import.py, scripts/mpw_human.py, scripts/mpw.py, tests/test_edit.py, references/editing-worlds.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`edit WORLD raise|lower|land|sea|coast|river POINTS` changes a generated or imported world, reruns water, climate, towns, roads and names, and reports each layer. The recipe keeps the edits in a list, `edits`, which `check` plays back and `edit WORLD undo` shortens. `check` has one more bar on an edited folder: nothing changes outside the reach of the edits. Folders without the list are made as before. Also fixed: `check` failed on worlds made with `gen world --hook`, because the second run left out the sea level of the preset.

### C-20261221-10 · 2026-12-21 · 1.14.0: plates fitted to the land of an imported map
- because: an imported map has no plates of its own, and the ones drawn for it came from the seed and ignored its mountains and coasts (wishlist W5).
- files: scripts/mpw_plates.py, scripts/mpw_geology.py, scripts/mpw.py, tests/test_plates.py, references/geologic-maps.md, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`gen tectonic --parent IMPORTED` finds plates, motions and boundary kinds that explain the land as drawn, with `--plates N` to set how many. This is the default on an imported map; `--no-fit` draws the seed's plates as before, and `--fit` works on a generated world. Folders made by an earlier release have no `fit` key and still check. A generated world without `--fit` gives the same bytes as before.

### C-20261221-9 · 2026-12-21 · 1.13.0: a whole map in another projection
- because: only single points could be moved between projections, and a converter that blurs a map picture leaves it good for tracing only (wishlist W9).
- files: scripts/mpw_project.py, scripts/mpw.py, tests/test_project_files.py, references/cli-read-write.md, references/projections.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`project MAP -o OUT --from A --to B` moves a picture or a vector file, with `--center` to recentre and `--back` to undo. New projection: equidistant conic (`eqdc`). A picture is sized from the largest step any output pixel makes in the source, and the error there and back is measured on every run. `project NAME X Y` is unchanged.

### C-20261221-8 · 2026-12-21 · 1.12.0: a detailed map inside one hex
- because: a hex of a large map could not be opened into a finer hex map that keeps its terrain and still fits the hexes beside it (wishlist W11).
- files: scripts/mpw_subhex.py, scripts/mpw_space.py, scripts/mpw.py, tests/test_subhex.py, references/cities-and-dungeons.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`gen hexcrawl --parent DIR --hex CCRR --ratio N` makes a child map of one hex of a hexcrawl, a world or a region. Small hexes on a side have one owner and one rule, so neighbouring child maps agree without knowing of each other. `gen hexcrawl` without `--parent` does not change.

### C-20261221-7 · 2026-12-21 · 1.11.0: a numbered hex grid over any map
- because: hexes only came with land that mapwright made itself, so a finished map could not be used for a hexcrawl without drawing the grid by hand (wishlist W10).
- files: scripts/mpw_hexes.py, scripts/mpw_texture.py, scripts/mpw.py, tests/test_hexes.py, references/cli-render.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`render MAP --hexes 10km` lays hexes of a stated size over a picture, a world, a region or a city, numbered like `gen hexcrawl`. The scale of a picture comes from `--km`, a world file or `--gcp`. `--hex-point`, `--hex-origin` and `--hex-table` turn the hexes, move the grid and list what each hex holds. Maps drawn without `--hexes` do not change.

### C-20261221-30 · 2026-12-21 · A reused folder keeps nothing of the last map; lessons moved to where they are read
- because: L-051 (hex map in a used folder), consolidation of 50 active lessons (limit 25).
- files: scripts/mpw_places.py (`write_place`), tests/test_places.py, AGENTS.md (When you change a generator), references/cli-render.md, LEARNINGS.md, LEARNINGS-ARCHIVE.md
A hex battle map generated into a folder that held a square one left the square map's `map.png` beside it, and `check` failed on it; a city left `grid.json`. `write_place` now clears both when the folder holds a recipe, and leaves a picture in a folder without one alone. LEARNINGS.md held every entry twice from an old merge. All 50 distinct lessons are in the archive, each with the place that now holds its rule. The rules for changing a generator were written nowhere else, so AGENTS.md has them.

### C-20261221-6 · 2026-12-21 · 1.10.0: mountains, hills and trees on your own map picture
- because: the drawn symbols of the fantasy style could only be had by redrawing the whole map, so a finished flat-coloured map stayed flat (wishlist W8).
- files: scripts/mpw_texture.py, scripts/mpw_render.py, scripts/mpw.py, tests/test_texture.py, references/cli-render.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`render PICTURE` draws peaks, hills and trees over a map picture, in areas named by colour, by pixel box or by outlines from `trace`. Lettering, lines and water stay clear. `--layer` writes the symbols alone on a clear ground. World and region maps drawn from a recipe do not change.

### C-20261221-5 · 2026-12-21 · 1.9.0: heights from a flat drawing, estimated
- because: a map imported without heights got flat, low land, so its climate came out 5 to 8 degrees too warm, and some drawn lakes were lost (wishlist W6).
- files: scripts/mpw_import.py, scripts/mpw.py, tests/test_import_heights.py, tests/test_import.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`import` now estimates heights when the input holds none: every land cell drains to a drawn river or the coast and the ground climbs upstream along a river profile. `--mountain-colour`, `--mountain-box` and GeoJSON features tagged as mountains, ranges, ridges or peaks make the ground steeper there. The report and the recipe say "estimated". A drawn lake with a second river along its shore, or one cell from the sea, is now kept; on a very coarse mesh a tiny one can still go missing. Folders imported by an earlier release still check and keep their old heights. Measured agreement is in TESTS.md T-20261221-5.

### C-20261221-4 · 2026-12-21 · 1.8.0: climate, currents and towns on an imported map, at its real size
- because: an imported map was always taken to be 1000 km across, so travel times, town spacing and rain shadows were wrong for any other size, and nothing showed whether the analysis of an import could be trusted (wishlist W3, W4, W7).
- files: scripts/mpw_import.py, scripts/mpw_gen.py, scripts/mpw_human.py, scripts/mpw_path.py, scripts/mpw_render.py, scripts/mpw_export.py, scripts/mpw_more.py, scripts/mpw.py, tests/test_import_analysis.py, tests/test_import.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`import --km WIDTH` states the real width. A georeference in degrees, `--units m` or an Azgaar save gives it without asking. Travel times, town count and spacing, climate distances, the scale bar and the ground size of heightmap exports follow it, and child maps inherit it. Without a latitude the band follows from the size. Picked towns stop at `--max-places`. `gen realms` draws the true coast, lakes and borders instead of squares; a folder made by an earlier release still checks. Measured bars now hold climate classes, currents and town sites of a reimported world to the original.

### C-20261221-3 · 2026-12-21 · 1.7.0: import Watabou dungeons and cities
- because: a dungeon or city made in One Page Dungeon or Medieval Fantasy City Generator could not be checked, restyled or exported to a virtual tabletop (wishlist W1, second part).
- files: scripts/mpw_watabou.py, scripts/mpw_places.py, scripts/mpw_tactical.py, scripts/mpw.py, tests/test_watabou.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`import` reads the JSON export of either generator. A dungeon keeps its rooms, round rooms, door kinds, secret doors, notes, columns and water. A city keeps its buildings, roads, walls, river, sea, piers, fields, greens and named districts; gates are worked out where a road meets the wall, and the wall is left open along the shore. The renderers draw water, columns, walls between touching squares, fields, piers and shorelines when a recipe holds them. The player copy also drops note text and hidden notes. Generated cities and dungeons are byte-identical to 1.6.1.

### C-20261221-2 · 2026-12-21 · 1.6.1: skip the legend when importing a picture
- because: a legend, title, scale bar or compass on a finished map came in as land.
- files: scripts/mpw_import.py, scripts/mpw.py, tests/test_import.py, references/importing-maps.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`import --ignore x0,y0,x1,y1` (repeatable) gives a box in the picture the side of whatever surrounds it. On a fully lettered render of world seed 7, land and sea agreement goes from 93.1 to 96.0 percent with the four boxes ignored.

### C-20261221-1 · 2026-12-21 · 1.6.0: import a map made elsewhere
- because: the world commands only ran on worlds mapwright grew itself, so someone with a finished map could not check, restyle, zoom or measure it (wishlist W1).
- files: scripts/mpw_import.py, scripts/mpw.py, scripts/mpw_gen.py, scripts/mpw_human.py, scripts/mpw_read.py, scripts/mpw_render.py, tests/test_import.py, references/importing-maps.md, references/fantasy-maps.md, references/cli-read-write.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
New `import`: a picture, a greyscale heightmap, GeoJSON outlines or an Azgaar `.map` becomes a `world` recipe plus import.json, from which `check` rebuilds it byte for byte. Drawn rivers and lakes are fitted to the heights; names and settlements are kept. The recipe records each layer as imported, computed or filled in. Land may touch the map edge and a map need not be square. `skeleton_lines` no longer splits a slanting line at every stair corner (`trace --mode lines` gets longer, fewer lines). The continentality bar leaves out land with no sea upwind on the map, where the climate model assumes one beyond the edge; generated worlds are ringed by sea and score as before. Generated worlds are byte-identical to 1.5.0.

### C-20261218-planetphys · 2026-12-18 · physical rules for whole-planet relief
because: terrain harvest 2026-12-18 (100 sources plus Hesiod) built procwright planet.py; mapwright's planet section lacked the gravity, atmosphere and tectonic rules. files: references/scifi-maps.md. Added six rules to section 7 and a pointer to procwright planet.py for full heightmaps.

### C-20261218-1 · 2026-12-18 · GeoParquet 2.0 in the formats reference
- because: R-20261218-1
- files: references/formats-and-tools.md (GeoParquet; sources)
GeoParquet now describes 2.0's native Parquet geometry types and CRS-on-column, with 1.1 kept as the common older form.

### C-20261215-1 · 2026-12-15 · 3D map types reference with examples and recipes
- because: the request was to add the five 3D map types (photorealistic tiles, stylized architectural, shaded relief and raytraced terrain, extruded data, voxel and low-poly) with examples and recipes.
- files: references/3d-map-types.md, skills/mapwright/SKILL.md, scripts/mpw.py, tests/test_export.py, CHANGELOG.md
New reference with a pick-one table, examples and a recipe per type built on relief, gen and export plus the polywright, chartwright and minewright hand-offs. SKILL.md links it from Hand-offs; `explain 3d-map` (aliases voxel, low-poly, hexbin, raytraced and more) points to it.

### C-20261214-2 · 2026-12-14 · 1.6.0: gen wfc --share: a per-map terrain mix
- because: a mix of terrain drawn once per map gives each map its own character (idea: https://www.reddit.com/r/proceduralgeneration/comments/1yhf9c0/). With `--clump 6`, 23 of 30 maps had one terrain over half the map (T-20261214-1)
- files: scripts/mpw_more.py, scripts/mpw.py, tests/test_more.py, references/more-map-types.md, references/cli-generate.md, TESTS.md
`gen wfc --share N` draws a terrain mix per map, pre-collapses N cells by it and scales the solver's weights by it. On held-out seeds, maps with one terrain over half went from 27 of 30 to 3 of 30. Off by default.

### C-20261214-1 · 2026-12-14 · 1.5.0: geologic map types and the polywright hand-off
- because: the request was for geologic map types and for mapwright to point at polywright for 3D maps.
- files: scripts/mpw_geology.py, scripts/mpw.py, tests/test_geology.py, references/geologic-maps.md, skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json, CHANGELOG.md
New `gen geology` (bedrock map, cross-section, stratigraphic column, block diagram, block.obj) and `gen tectonic --parent WORLD` (plates, boundaries, subduction, volcanoes), each with proof bars and byte-identical regeneration. SKILL.md hands 3D maps to polywright.

### C-20261213-3 · 2026-12-13 · 1.4.0: release of C-20261213-2, README and gallery
- because: the request was to ship the metro labels, gen metroidvania, seasonal rain with `render --style koppen`, the sector star fix and sky labels, and to bring README and wiki up to date with 1.3.0 and 1.4.0.
- files: plugin.json, .claude-plugin/plugin.json, scripts/mpw.py, skills/mapwright/SKILL.md, README.md, TESTS.md, CHANGELOG.md
Version 1.4.0. README gains a game-maps and Koppen row in the gallery strip (seven maps), a game-map line in the table, and what's new for 1.3.0 and 1.4.0. TESTS.md recounts the model 2 Koppen totals with the 1.4.0 rain split.

### C-20261213-2 · 2026-12-13 · metro labels, metroidvania, sector stars, seasonal rain, sky labels
- because: the open items of 1.3.0 and of HANDOFF: metro labels overlapped near interchanges; metro, maze and realms sources were from memory; Metroidvania maps were a listed candidate; gen system ignored the sector's star (M8 V for G8 V); climate model 2 could not make s, w, Am or Aw; sky-sample placed 15 of 16 labels.
- files: scripts/mpw_more.py, scripts/mpw_space.py, scripts/mpw_gen.py, scripts/mpw_render.py, scripts/mpw_sky.py, scripts/mpw.py, tests/test_more.py, tests/test_space.py, tests/test_climate.py, tests/test_sky.py, references/more-map-types.md, references/cli-generate.md, references/cli-render.md, skills/mapwright/SKILL.md
`gen metro` places labels greedily (0 overlaps over 9837 stations) and checks them in a new bar. Sources for metro, maze and realms checked on the web: Beck's date made precise (drawn 1931, issued 1933), the realms note corrected to what FMG does. New `gen metroidvania`: areas behind ability gates with bars for completable, no softlock and every gate needed (450 seeds). `gen system --sector-seed --hex` and `--tab` keep the sector's full star (class, subtype, luminosity). Climate model 2 splits each year's rain by month (rain belt following the sun, subtropical high, east-coast monsoon) so Koppen gives Am, Aw, Cs, Cw and Dw; new `render --style koppen`. `sky` tries 16 label spots and places all 16 sample labels. `render` on the more-types folders converts map.svg.

### C-20261213-1 · 2026-12-13 · 1.3.0: eight more map types
- because: the request was for 5 to 10 more map types. Five were researched in game-map-generation.md but never built; metro, maze and realms filled gaps no file covered.
- files: scripts/mpw_more.py, scripts/mpw.py, tests/test_more.py, references/more-map-types.md, references/cli-generate.md, skills/mapwright/SKILL.md, plugin.json, .claude-plugin/plugin.json
`gen nodemap|roomgrid|platformer|wfc|skirmish|metro|maze|realms`, each with check bars and byte-identical regeneration; 11 tests over 300+ seeds. Fixed in build: an A* that compared heuristic to path cost, and plain WFC noise (now `--clump`) and a drowned `--island` (now a pre-filled core).

### C-20261212-1 · 2026-12-12 · fantasy-maps tools table gains Urbograph
- because: technique harvest rd-urbograph (r/cartography 1xytj8d): a free generator for 17th-18th century town plans that the tools table did not list. Closed tool, so a pointer only.
- files: references/fantasy-maps.md
One row in section 4: what it makes, its export, and its terms as its author states them.

### C-20261211-13 · 2026-12-11 · 1.2.1: site lots with their own colour keep it on every edge
- because: on the wiki's assemblage picture, where two coloured lots shared an edge only the lot drawn last showed its colour (the fix was picked on an askwright page).
- files: scripts/mpw_site.py, tests/test_site.py, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json, scripts/mpw.py, skills/mapwright/SKILL.md
A lot with its own `color` now draws its outline at twice the width, clipped to the lot, so lots that share an edge each show their colour side by side. Lots without a `color` draw byte for byte as before. The README gallery strip gains a row of site maps (40 maps).

### C-20261211-12 · 2026-12-11 · fantasy roads leave towns between poplar avenues
- because: harvest gap left by tree-species (#120): the lord-of-the-maps idea of context trees included poplars lining roads, which was not built. Idea only, written fresh.
- files: scripts/mpw_render.py, tests/test_mpw.py
Roads leaving a town or city get a narrow poplar on each side every 5.5 px for 34 px (before symbol scale). A poplar is kept only on open land below the hill line, clear of the dot, fields, rivers and other poplars. Counts at 3000 cells: seed 31 171, seed 7 518. Other styles draw none.
### C-20261211-11 · 2026-12-11 · fantasy fields keep clear of roads and rivers
- because: harvest gap left by furrowed-fields (#123): fields were placed without looking at roads, so some crossed them.
- files: scripts/mpw_render.py, tests/test_mpw.py
A field is now kept only when no road or river line passes within its corner reach plus 1.5 px. A blocked field tries up to 4 spots on its ring. Fields crossing a road or river at 3000 cells, before and after: seed 31 8 of 29 to 0 of 43, seed 7 33 of 108 to 0 of 125, held-out seed 44 9 of 53 to 0 of 86.
### C-20261211-10 · 2026-12-11 · fantasy trees stay on their forest ground
- because: harvest gap left by tree-species (#120): tree glyphs jitter up to 0.6 cell spacing off their source cell, so some landed on hills or in water.
- files: scripts/mpw_render.py, tests/test_mpw.py
A tree is now dropped when the mesh cell nearest its drawn spot is sea, lake or hill. The shared `cell_finder` also serves farm fields. Dropped at 3000 cells: seed 31 31 of 209, seed 7 32 of 350, held-out seed 44 32 of 353. `info["symbols"]["strays"]` reports the count.
### C-20261211-8 · 2026-12-11 · antique relief gets engraved hatching
- because: technique harvest leftover from blog 2026-12 (lord-of-the-maps, idea only): engraved maps hatch steep ground one way, cross the hatch on the steepest, and lay a wash over it. Written fresh.
- files: scripts/mpw_relief.py, tests/test_relief.py, skills/mapwright/SKILL.md
`relief --look antique` darkens 1 px lines every 6 px toward the look's ink where the (lightly smoothed) slope is in the top quarter of land, and adds the crossing direction in the top 8%, with floors of slope 0.20 and 0.45 so plains stay bare. Sea depth is clamped before the slope pass, so shores get no false rim. The shaded wash stays underneath. Sea and lakes are never hatched. Share of land on lines at 600 px: Rainier 5.1%, central Kansas 0.3%. Other looks are unchanged.
### C-20261211-9 · 2026-12-11 · fantasy maps get furrowed fields around settlements
- because: technique harvest leftover from blog 2026-12 (lord-of-the-maps, idea only): atlas farmland is a patchwork of small fields, each ploughed in its own direction. Written fresh.
- files: scripts/mpw_render.py, tests/test_mpw.py, skills/mapwright/SKILL.md
Fantasy styles draw 7, 5 or 3 small seeded parallelogram fields around each city, town or village, 7 to 18 px out, with 3 to 5 furrows each in its own direction. A field is kept only on open lowland (land, not forest, below the hill line) and clear of other fields, and is drawn under the relief symbols. `info["symbols"]["fields"]` counts them; held-out seed 4242 draws 77. Fields may cross a road; they do not avoid roads yet.

### C-20261211-6 · 2026-12-11 · fantasy trees pick their species from context
- because: technique harvest leftover from blog 2026-12 (lord-of-the-maps, idea only): pines toward the peaks, willows on river banks. Written fresh.
- files: scripts/mpw_render.py, tests/test_mpw.py, skills/mapwright/SKILL.md
Forest trees above 0.8 of the hill line draw as pines; trees within 1.2 cell spacings of a drawn river line draw as willows (forest on river cells is no longer skipped); the rest stay broadleaf. `info["symbols"]` counts each. Held-out seed 4242: 12 pines, 44 willows, 810 broadleaf. Poplar avenues along roads are not built: roads are drawn after the symbols and have no tree slots yet.
### C-20261211-7 · 2026-12-11 · fantasy region names bow on an arc
- because: technique harvest leftover from blog 2026-12 (lord-of-the-maps, idea only): atlas region names are spaced capitals set on a gentle arc, tilted when needed. Written fresh.
- files: scripts/mpw_render.py, tests/test_mpw.py, skills/mapwright/SKILL.md
In fantasy styles, land and range names bend onto a circular arc (sweep 3 degrees per em of width, at most 60) through the per-letter dy and rotate the inked lettering already writes, and may tilt by 15, 30 or 45 degrees before the placer tries other spots. Their collision box grows by the arc's sagitta. Held-out seed 4242: 52 labels placed against 53 before. Fitting the arc to a river or ridge and choosing the tilt by fewest crossings are not built.

### C-20261211-5 · 2026-12-11 · fantasy peaks: five outlines and solid east faces
- because: technique harvest leftover from blog 2026-12 (lord-of-the-maps, idea only): atlas mountains vary their outline and darken the east face of the highest summits. Written fresh.
- files: scripts/mpw_render.py, tests/test_mpw.py, skills/mapwright/SKILL.md
Main peaks pick one of five seeded outlines (pointed, notched, twin, rounded, spire); foothills stay pointed. Peaks in the top 1.5% of land height get a solid east face (opacity 0.5 instead of 0.13); the hatching is unchanged.

### C-20261211-4 · 2026-12-11 · fantasy water and roads get a hand tremor
- because: technique harvest leftover from blog 2026-12 (lord-of-the-maps, idea only): an SVG displacement filter makes ruler-straight strokes look freehand. Written fresh.
- files: scripts/mpw_render.py, tests/test_mpw.py, skills/mapwright/SKILL.md
Fantasy-family styles put lakes, rivers and roads under one `feTurbulence` plus `feDisplacementMap` filter (frequency 0.045, at most 1.6 px each way, seeded by the world seed, so the SVG stays byte-identical per seed). Labels, symbols and the coast are not filtered. 1.6 px is under the smallest settlement dot radius (2 px), so roads still end on their towns.

### C-20261211-3 · 2026-12-11 · fantasy titles get a red illuminated initial
- because: technique harvest leftover from blog 2026-12 (lord-of-the-maps, idea only): printed atlases set the first letter of the title large in red. Written fresh.
- files: scripts/mpw_render.py, tests/test_mpw.py, skills/mapwright/SKILL.md
Fantasy-family styles draw the title's first letter at 1.55 times the title size in vermilion; the cartouche box widens and rises to hold it. A title that starts with a digit or symbol is drawn as before. Other styles are unchanged. (Entry and provenance line restored here; both were lost in a rebase of PR #117.)

### C-20261211-2 · 2026-12-11 · 1.2.0: `limned` style: limned colour
- because: technique harvest leftover from blog 2026-12 (lord-of-the-maps, idea only): old printed atlases were hand-coloured only in a band along coasts and borders. Written fresh.
- files: scripts/mpw_render.py, tests/test_mpw.py, skills/mapwright/SKILL.md, plugin.json, .claude-plugin/plugin.json, scripts/mpw.py
`--style limned` is `fantasy` plus a green wash laid only within 14 px (at 768 px raster) of the coast, fading inland by a power curve. `coast_distance` gives the chessboard distance to sea. On held-out seed 4242: every land pixel in the band changed, 0 of 126,860 inland pixels changed. Region borders are not drawn by mapwright yet, so only coasts are limned.

### C-20261211-1 · 2026-12-11 · 1.1.0: `site --views` writes the three site sheets in one run
- because: the request was for the three site maps (aerial, topo, aerial with contours) to be built by mapwright itself, with a gallery section on real estate maps and a how-to. Until now a caller ran `site` three times and named the files itself.
- files: scripts/mpw_site.py, scripts/mpw.py, scripts/data/site-sample.geojson (new), tests/test_site.py, references/site-maps.md (new), references/cli-render.md, skills/mapwright/SKILL.md, README.md, TESTS.md, plugin.json, .claude-plugin/plugin.json
`site --views all` (or a comma list of `aerial`, `topo`, `aerial-contours`) draws every sheet on one shared frame and writes `NAME-aerial`, `NAME-topo` and `NAME-aerial-contours` beside the `-o` name; with a title, each subtitle ends in the sheet's name. A single sheet draws byte for byte as before (T-20261211-1). `--views` with `--base` or `--contours` is refused before any download. `--outlines TEXT` names the source of the outlines in the credit line (default "county parcel GIS"), so invented or hand-drawn lots are not credited to a county. New reference file on site maps for land and real estate, and a sample file of invented lots. `metadata.version` in SKILL.md had stayed at 0.44.0 through 1.0.0; it now matches. Six site map pictures are on the wiki Gallery and a new Site-Maps wiki page; the README strip has a third row.

### C-20261207-1 · 2026-12-07 · 1.0.0: first stable release
- because: the request was for a 1.0 release with release notes in the README and wiki, and a README that is easier to follow.
- files: plugin.json, .claude-plugin/plugin.json, scripts/mpw.py, README.md, CHANGELOG.md
No command or output changes beyond the version. The README opens with a plain description, a what-you-can-make table, a quick start and the 1.0.0 notes; the per-version feature list moved into a folded section.

### C-20261206-3 · 2026-12-06 · 0.44.0: `site` maps parcels over aerial photos and topo sheets
- because: the request was for parcel maps outlined on aerial photos with a topographic or elevation map, for parcelwright's picks.
- files: scripts/mpw_site.py (new), scripts/mpw.py, skills/mapwright/SKILL.md, tests/test_site.py
`site` reads GeoJSON polygons and draws an aerial base (Esri or USGS tiles) or a topo sheet (tint, hillshade, marching-squares contours with foot labels, elevation key), with outlines, labels, a feet scale bar and credits. Tests use stub tiles only.

### C-20261206-2 · 2026-12-06 · 0.43.0: showpiece looks for every map kind
- because: the request was to make the Reddit and wiki showcase "as nice as possible". The first gallery showed plain dungeons, caves, battle maps, system charts and sectors.
- files: scripts/mpw_render.py, scripts/mpw_places.py, scripts/mpw_tactical.py, scripts/mpw_caves.py, scripts/mpw_space.py, scripts/mpw_spaceviz.py, scripts/mpw_sphere.py, scripts/mpw_relief.py, scripts/mpw.py, tests (test_tactical, test_spaceviz, test_relief, test_mpw), references/cli-render.md, references/cli-generate.md, skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json
- PRs #105 (fantasy style for worlds, regions, cities), #106 (old-school, vellum, battlemat looks; cave chambers, lava glow, swamp water, `--road`), #107 (relief: Natural Earth water, new tints, frame, graticule, numpy path, width 2000), #108 (system schematic, scale and log charts, belts, sector and deck redesign, planet clouds and globe). Old styles render byte for byte as before. `gen ... --style fantasy` now accepted. Tests: 483 pass, 2 skip.

### C-20261206-1 · 2026-12-06 · 0.42.0: relief maps of real places, PNG scale
- because: the request was for 10 to 20 showcase maps for Reddit, the wiki and the README, half real places. mapwright could find and fetch real data but had no way to draw a real place.
- files: scripts/mpw_relief.py, scripts/mpw.py, scripts/mpw_render.py, scripts/mpw_find.py, tests/test_relief.py, skills/mapwright/SKILL.md, references/cli-render.md, plugin.json, .claude-plugin/plugin.json
- New `relief` command: Terrain Tiles to a tinted, multi-light hillshaded map in six looks, lakes found as flat areas, labels from a CSV, scale bar, north arrow and credit. `MAPWRIGHT_PNG_SCALE` sets the PNG pixel scale. `find` lists terrain-tiles. Showcase: 13 real and 13 fictional maps on the wiki Gallery page. Tests: 5 new (offline, synthetic tiles).

### C-20261202-1 · 2026-12-02 · 0.41.0: Tiled draw and tile-name bars
- because: technique harvest asf-map-export (agent-sprite-forge, https://github.com/0x0funky/agent-sprite-forge, MIT, idea only: its exporter re-renders its own Tiled output and refuses it unless it equals the reference). Written fresh, stdlib, at tile granularity.
- files: scripts/mpw_export.py, scripts/mpw.py, tests/test_export.py, skills/mapwright/SKILL.md, references/cli-export.md, README.md, plugin.json, .claude-plugin/plugin.json
- Two new Tiled bars: what Tiled draws equals the recipe (hidden, opacity, offsets, parallax, tint, map vs tileset tile size), and tile type names follow TILE_NAMES order. `check DIR --tmj X.tmj` reruns all Tiled bars. Before, 0 of 4 display or label mutations failed a bar; after, 4 of 4 (dungeon seed 7 and held-out deck seed 11). LDtk, wangsets and TSX collision stay out. Tests: 2 new.

### C-20261128-2 · 2026-11-28 · 0.40.0: deck dungeons
- because: RPG book harvest verdict, Cardmaster Adventure Design Deck (TSR 1090, p. 15 laid-out mode: cards placed door to door form a map, re-entry draws a wander check, the run ends only on return to the start). Idea only; the card set, layout and walk are written fresh.
- files: scripts/mpw_places.py, scripts/mpw.py, tests/test_deck_dungeon.py, skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json
- `gen dungeon --deck` (method `deck`): 20 room cards shuffled by seed, each laid on the first open door its opposite side can meet with two-thick walls; `grid.json` `deck`, `wander check` features, and a check bar that the walk enters every room and ends at the start. Tests: 4 new.

### C-20261128-1 · 2026-11-28 · 0.39.0: fork and lair-charge lints, world hooks, survey reports, region prospects
- because: RPG book harvest verdicts. Dungeonscape (p. 93 a junction with two or more unexplored exits needs a sensory hint on a branch; p. 95 a solitary melee foe rests within charge distance, twice its speed, of every entrance). World Builder's Guidebook (pp. 8-12 a one-word hook sets the world's character before generation). World Tamer's Handbook (pp. 14, 22-24 a partial survey with wrong readings reported as certain; pp. 22-23 resource prospects and depletion by earlier settlers). Ideas only, code and numbers written fresh; unverified against play.
- files: scripts/mpw_lint.py, scripts/mpw_survey.py, scripts/mpw_gen.py, scripts/mpw.py, tests/test_r2s12.py, skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json
- New `forks` lint (plan `forks: true`; hint keys on links or neighbour rooms) and `lair-charge` lint (plan `solo` list, room `doors`). `gen world --hook PRESET` and `--survey-report PCT`; `gen region --prospects`. Worlds without `--hook` regenerate byte for byte. Tests: 5 new.

### C-20261127-2 · 2026-11-27 · 0.38.0: stronghold plans, home-base shifts, trap and lair-home lints, hexcrawl anchors and risk rings
- because: RPG book harvest verdicts. Book of Lairs (pp. 4-5, 8 hazards gated by weight or size that residents pass, secret routes only residents use). 20 New Traps (pp. 2-8 a trap has a trigger area and a separate effect area; lockdown rooms need doors; owners pass with a bypass). Engineering Castles (pp. 19, 26 footprint shape from a roll, rooms and storeys from the style). Adventurers Guild (pp. 3, 41 floors staffed by shift; doors and windows carry break values). Borderland Provinces (pp. 7, 15-16 large hexes keyed with anchors only, detail on arrival; risk rising in rings away from towns and roads). Ideas only, code and word lists written fresh; unverified against play. Already built in 0.37.0 and not redone: Tome of Adventure Design transition-first growth (pp. 135, 149-150), Stronghold Builder's Guidebook outposts, fire load, secret exits and rooms under rooms (pp. 93, 96, 102), and JG Guidebook to the City interiors by district (p. 2, district `shops`).
- files: scripts/mpw_grow.py, scripts/mpw_lint.py, scripts/mpw_hexcrawl.py, scripts/mpw.py, tests/test_r2s11.py, tests/test_lint.py, skills/mapwright/SKILL.md, references/cities-and-dungeons.md, plugin.json, .claude-plugin/plugin.json
- `grow --stronghold STYLE [--facade-only]`; new `traps` and `base` lint families; a lair block now also asks for a home hazard and a resident-only link; `gen hexcrawl --anchors-only --risk-rings`. Hexcrawl recipes without the new flags regenerate byte for byte. Tests: 7 new.

### C-20261127-1 · 2026-11-27 · 0.37.0: typed and geographic caves, signal lint, transition-first growth, city quarters
- because: RPG book harvest verdicts. Dungeoneer's Survival Guide (TSR; pp. 70-73, 114-121 rock, what lies above, water table, heat and humidity shape a cave; clearance and climbing surfaces) and Castle Keeper's Guide (Troll Lord Games; pp. 128-130 cave types each with a shape, light radius with a shadow band), merged into one cave feature. Stronghold Builder's Guidebook (Wizards of the Coast; pp. 93, 96, 102 outposts on approaches, signal lines, fire and secret exits, rooms under rooms). Points of Light and Book of Lairs era note (p. 135, 149-150 transition first, a trick every N-th transition, lairs with little empty space). Living Fantasy (pp. 10, 87, 95 quarters by people) and the Judges Guild Guidebook to the City (p. 6 quarter types) and Guidebook to Shops (p. 2 shops by district first, spots later). Ideas only, code and word lists written fresh; unverified against play.
- files: scripts/mpw_caves.py, scripts/mpw_grow.py, scripts/mpw_places.py, scripts/mpw_lint.py, scripts/mpw.py, tests/test_r2s9.py, skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json
- `gen dungeon --method cave --cave-type` (solution, lava, sea, canyon, crevice, talus, glacial) with geography flags writes `grid.json` `cave` (sections with clearance band, ceiling, climb surface, flooded, slick, collapse; cell and light overlays). New `signal` lint family. New `grow` command writes a plan for `lint`. City district features gain `people`, `quarter` and `shops`. Districts already had quarter-type labels (`type`), so only people and shops were added. Recipes written before 0.37.0 regenerate byte for byte. Tests: 19 new.

### C-20261126-8 · 2026-11-26 · 0.36.0: gen hexcrawl, a fantasy wilderness hex sandbox with a sandbox.json kit and its lint
- because: RPG book harvest verdict, Points of Light (Robert Conley and Dwayne Gillingham, Goodman Games; pp. 1-2 four-digit column+row hex IDs and multi-hex features listed A-Z, p. 2 partial keying on purpose and the five-part kit, p. 5 per-hex region hazards, p. 19 landmark sight in hexes, p. 41 apex creatures as a soft level gate). Format idea only; terrain, hazard, predator and site word lists are our own, no setting names. Unverified against play.
- files: scripts/mpw_hexcrawl.py, scripts/mpw_space.py, scripts/mpw_lint.py, scripts/mpw.py, tests/test_hexcrawl.py, skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json
- New `gen hexcrawl` kind (region-grown terrain, A-Z features, `--keyed` share, rumor and encounter slots) with check bars (kit lints clean, connected features, each lettered once, keyed share within one hex, byte-identical regen); `lint` now checks a `sandbox.json`. Tests: 407 pass, 2 skip (8 new).

### C-20261126-7 · 2026-11-26 · 0.35.0: lint checks hostile bases, doom tracks, open questions, omens, one-way portals and threat cues
- because: RPG book harvest verdicts, CORE 1-2 (p. 19-21 a lethal zone with a warning cue, a baffle wall behind gates, a decoy room beside the prize), CORE 1-3 (p. 7, 19 a doom track drawn as a circle on the map), Dungeon Delves (p. 3, 6, 14 open questions tied to locked doors, pits, hidden doors and the centre), Booklet of Infinite Horrors (p. 4 omens per site type), Devils in the Details (p. 5, 8, 26 a one-way shift needs a stated way back) and For Whom the Bell Tolls (p. 8, 22, 30 a 0-5 threat cue that rises toward the goal). Ideas only, code written fresh; unverified against play.
- files: scripts/mpw_lint.py, tests/test_lint_r2s3.py, skills/mapwright/SKILL.md, README.md, scripts/mpw.py, plugin.json, .claude-plugin/plugin.json
- New `hostile`, `doom`, `questions`, `omens`, `portals` and `cue` lint families. Questions are report lines, not warnings. The doom track is checked and reported as a path; rendering it on the map is left for later. Tests: 397 pass, 2 skip (14 new).

### C-20261126-6 · 2026-11-26 · 0.34.0: lint checks locks and keys (softlock, one key room, toll, wandering keys, decoys)
- because: RPG book harvest verdict, Deep Carbon Observatory (Patrick Stuart; p. 21, 31 gate keys dropped by roaming guardians, p. 34-35 a decoy door beside a disguised real one, p. 46-47 password levels and a toll passage). Ideas only, code written fresh; unverified against play.
- files: scripts/mpw_lint.py, tests/test_lint.py, skills/mapwright/SKILL.md, scripts/mpw.py, plugin.json, .claude-plugin/plugin.json
- New `locks` lint family, opt-in through plan `locks`; links may carry an `id` for a lock to sit on, rooms `decoy` and `secret`. Softlock is a reachability search from the entrances with that lock closed. Tests: 383 pass, 2 skip (5 new).

### C-20261126-5 · 2026-11-26 · 0.33.0: lint checks plane layers, special terrain trade-offs and lairs
- because: RPG book harvest verdicts, Manual of the Planes (p. 9 arrival on the outer layer with guarded or portal links deeper; p. 21-22 special terrain should both cost and pay) and Draconomicon: The Book of Chromatic Dragons (p. 93 an owner wants two ways out plus a gap too small for itself; p. 61 a hoard has a footprint in squares). Ideas only, code written fresh; unverified against play.
- files: scripts/mpw_lint.py, tests/test_lint.py, skills/mapwright/SKILL.md, scripts/mpw.py, plugin.json, .claude-plugin/plugin.json
- New `layers`, `terrain` and `lair` lint families, all opt-in through plan fields (`layers`, special terrain entries, `lair`). The lair check rides on `mpw lint`, since `check` runs no design warnings. Tests: 380 pass, 2 skip (9 new).

### C-20261126-4 · 2026-11-26 · 0.32.0: lint traces supply lines over weighted hexes, nested hex scales
- because: RPG book harvest verdict, Domains at War: Campaigns (Autarch; p. 55 a small daily-march hex inside a weekly hex about four times as wide, p. 58 supply lines traced over road, settled, wild, desert and river hexes). Ideas only, code written fresh; the weights are the user's input, no book numbers ship; unverified against play.
- files: scripts/mpw_lint.py, tests/test_lint.py, skills/mapwright/SKILL.md, scripts/mpw.py, plugin.json, .claude-plugin/plugin.json
- New `supply` lint family and `hex_scale()` helper. Plan rooms act as hexes with `ground` and `army`; the opt-in `supply` block holds weights, bases, max, daily_hex and ratio. Tests: 5 new.

### C-20261126-3 · 2026-11-26 · 0.31.0: lint warns on routes with no trade-off, hub links with no cue, district neighbours
- because: RPG book harvest verdict, ICRPG Worlds (Runehammer Games; p. 110 route choices need a trade-off, hub exits need a visible cue) and Kobold Guide: Campaign Builder, Cities and Towns (Kobold Press; p. 44 nuisance trades away from homes, markets on a gate, dock or main road). Ideas only, rules written fresh; unverified against play.
- files: scripts/mpw_lint.py, tests/test_lint.py, skills/mapwright/SKILL.md, scripts/mpw.py, plugin.json, .claude-plugin/plugin.json
- New `routes` and `districts` lint families. Links may carry `hazard` and `cue`; the hub cue check runs only when some link has a cue. District plans reuse rooms (`kind`, `tags`) and links as borders, so no new plan kind. Tests: 5 new.

### C-20261126-2 · 2026-11-26 · 0.30.0: lint warns on dead-end climax, flat levels, hookless empty rooms, faction ecology
- because: RPG book harvest verdict, Kobold Guide to Dungeons (Kobold Press; p. 29-30 no empty rooms, p. 85-88 retreat routes, p. 91 vertical design); faction eats and tolerates from the DMG ecology advice (5e and 3.5). Ideas only, rules written fresh; unverified against play.
- files: scripts/mpw_lint.py, tests/test_lint.py, skills/mapwright/SKILL.md, scripts/mpw.py, plugin.json, .claude-plugin/plugin.json
- `mpw lint` warns when a climax room has fewer than 2 links, when a level has no room with `vertical`, `stairs` or vertical terrain (ledge, balcony, pit, shaft and the like), when an `empty: true` room has no `hook`, and when a `plan.factions` entry lacks `eats` or `tolerates`.

### C-20261126-1 · 2026-11-26 · 0.29.0: lint command for room plans (layout, five-room roles, tavern, landmarks, escape)
- because: RPG book harvest verdicts (Fast Combats; Be Awesome at Dungeon Design; 5 Room Dungeons; an inns and taverns design guide, p. 50-65; a Campaign Creation Guide; Book of Dirty Tricks, p. 74). Ideas only, rules written fresh in our own words; thresholds are book advice, unverified against play.
- files: scripts/mpw_lint.py (new), scripts/mpw.py, tests/test_lint.py (new), skills/mapwright/SKILL.md, plugin.json, .claude-plugin/plugin.json
- New `mpw lint DIR`: an optional `plan` object in recipe.json (rooms, links, goal, landmarks; every field optional, old recipes lint clean) gets design warnings: single entrance, danger against distance, routes between levels, empty-room share, combat rooms without terrain, five-room role order, tavern layout and missing landmarks, plus treasure-to-exit distance. `--strict` exits 1 on any warning. Tests: 24 new.

### C-20261121-1 · 2026-11-21 · 0.28.0: battle biomes with noise-band ground and scatter rules
- because: harvest: RimWorld local harvest 2026-11-21 (technique observed in RimWorld's shipped defs, 2026-11-21; describe-only notes, code written fresh, nothing copied)
- files: scripts/mpw_biome.py (new), scripts/mpw_places.py, scripts/mpw.py, tests/test_biome.py (new), references/game-map-generation.md (section 12), references/cli-generate.md, RESEARCH.md, plugin.json, .claude-plugin/plugin.json, skills/mapwright/SKILL.md
- `gen battle --biome` and `--rules`: seeded value noise cut into terrain bands, then per-feature scatter rules (count per 10k cells, min spacing, edge margin, avoided terrain, blocking or marker). Blockers only where their ring is open, so the map stays one region. Before: 0.27.2 rejected `--biome` and had one global density share. Tests: 332 pass, 2 skip (9 new).

### C-20261118-2 · 2026-11-18 · 0.27.2: sphere geometry helpers, far-side markers, range circles
- because: technique harvest rows 4-6 (Ai/technique-harvest/ai-docs/posts); technique idea from robinduckett/boo-mas (no licence there, so own code, nothing copied)
- files: scripts/mpw_sphere.py (new), tests/test_sphere.py (new), references/projections.md (3.11, 3.13), references/formats-and-tools.md, scripts/mpw.py (VERSION), plugin.json, .claude-plugin/plugin.json, skills/mapwright/SKILL.md
- New stdlib module: unit vectors from lon/lat, gnomonic projection with hemisphere clip, point in a spherical polygon, great-circle arc crossing, rim angle and small-circle radius. Notes on far-side markers and range circles. Not wired into the CLI. Tests: 323 pass, 2 skip.

### C-20261118-1 · 2026-11-18 · 0.27.1: sky-from-a-place rules in scifi-maps
- because: books round 21 (Hockey, How We See the Sky, 2011, ch. 2-4 and 8; notes in Ai/technique-harvest/ai-docs/books); the circumpolar inequalities were checked against culmination altitudes on six latitude and declination cases
- files: references/scifi-maps.md (section 2), scripts/mpw.py (VERSION), plugin.json, .claude-plugin/plugin.json
- Adds pole altitude equals latitude, the circumpolar and never-rises tests, precession moving the pole star, and where a moon of each phase can stand relative to the sun.

### C-20261117-2 · 2026-11-17 · 0.27.0: site-word names, current arrows, index grid, player dungeon, sector hazards
- because: books round 20 (Rosenfelder Lexipedia, Fonstad Forgotten Realms and Dragonlance atlases, Star Trek Maps, Infinity Suite Maps, Dodecahedron 2014 and 2015, Leuenberger The Politics of Maps, Akerman Decolonizing the Map; notes in Ai/technique-harvest/ai-docs/books); T-20261117-2. Methods only, own words. Hazard tiers and the gazetteer are book rules, unverified against play; currents follow the climate model already checked by world bar 16.
- files: scripts/mpw.py, mpw_names.py, mpw_human.py, mpw_gen.py, mpw_render.py, mpw_places.py, mpw_export.py, mpw_space.py, tests/test_books_r20.py (new), tests/test_mpw.py, references/cli-generate.md, cli-render.md, cli-export.md, cli-read-write.md, README.md, RESEARCH.md
- Settlement names gain per-style site roots (river mouth, ford, coast, hill) with a gloss on every names.json entry; world bar 15 fails on a missing gloss or a mismatched site word. `render --currents`, `--grid N`, `--gazetteer FILE.csv`. Dungeon check reports secret-only floor; `export --to player` writes a handout copy without it. `gen sector --hazards N` (warning, danger, prohibited; routes avoid the last two while the graph stays connected). `inspect` reports OSM boundary tags (disputed, name languages, legend and credit lines). New world and region recipes get new names; sectors without `--hazards` are byte-identical. Tests: 318 pass, 2 skip.

### C-20261117-1 · 2026-11-17 · 0.26.0: measure compact, WFC failure notes, tactile selection rules
- because: books Making Democracy Count (Volic), Tactile Mapping (van Altena and Wabinski), Procedural Content Generation via Machine Learning (notes in Ai/technique-harvest/ai-docs/books); T-20261117-1. Compactness formulas are standard; the tactile and WFC lines are book rules, unverified on our tools.
- files: scripts/mpw.py, tests/test_mpw.py, references/cli-read-write.md, game-map-generation.md, cartography-design.md, games-film-print.md, ai-docs/notes/book-build-backlog.md, skills/mapwright/SKILL.md, README.md
- New `measure compact FILE [--planar]`: Polsby-Popper, convex-hull ratio, parts and contiguous groups per polygon (Reock skipped). WFC section gains gap growth, restart count, negative examples and pre-fill. Tactile: density, connectivity and texture-area checks as design rules (R3-2), ask for obstacles and non-visual landmarks, hybrid print, clustering over thresholds. Tests: 307 pass, 2 skip.

### C-20261116-18 · 2026-11-16 · 0.25.0: four books built in (climate, sky, star systems)
- because: books Geosystems 10th ed., The Planet Construction Kit, Kanas Star Maps, Traveller World Builder's Handbook (notes in Ai/technique-harvest/ai-docs/books); PRs #70-#72; T-20261116-25..33, L-062..L-076
- files: scripts/mpw_gen.py, scripts/mpw_sky.py (new), scripts/mpw_render.py, scripts/mpw_space.py, scripts/mpw.py, tests, references/realistic-land.md, fantasy-maps.md, scifi-maps.md, cli-*.md, skills/mapwright/SKILL.md, README.md
- New `sky` command (stereographic or sinusoidal, sky or globe orientation, magnitude legend, five-statement bars) and `check --period-kind sky`. New worlds use climate model 2: currents (east coast warmer, wetter at 15-35 deg), Cfb on west coasts at 45-60 deg instead of ET/Dfc, continentality, snowline by latitude, `--upwind`, `--hadley/--ferrel`, Peel Koppen classes; old recipes and `--climate-model 1` are byte-identical. `gen system` writes year, days, tilt, lock, temperatures and eccentricity, with `--lock physics`, `--companion` (Holman-Wiegert limit; 0.274 a_b for equal masses, not the notes' 9.2 AU) and `--tab` pinning from a sector row. Tests: 301 pass, 2 skip.

### C-20261116-17 · 2026-11-16 · 0.24.0: ControlNet hold for aistyle
- because: HANDOFF next item "ControlNet aistyle", T-20261116-24, L-061
- files: scripts/mpw_aistyle.py, scripts/mpw.py, scripts/data/aistyle-zimage-cnet.json, tests, references/ai-image-models.md, skills/mapwright/SKILL.md, README.md
- `aistyle --control canny|depth --strength S` (Z-Image Fun ControlNet Union, hint drawn from the recipe's geometry). Canny at 0.9 holds the land bar up to denoise 0.75 (was 0.45 without control). Default none is byte-identical. Tests: 274 pass, 2 skip.

### C-20261116-16 · 2026-11-16 · 0.23.0: wide halls for block dungeons
- because: HANDOFF backlog "corridor for blocks", T-20261116-23, L-060
- files: scripts/mpw_places.py, scripts/mpw.py, tests, references/cli-generate.md, README.md
- `gen dungeon --method blocks --corridor N` (1 to 3): halls and the block hub widen to N squares. Agent 2 reaches every room on 97/100 seeds at corridor 2, agent 3 on 84/100 at corridor 3. Default byte-identical (corridor 1 draws the same squares). Tests: 268 pass, 2 skip.

### C-20261116-15 · 2026-11-16 · 0.22.0: wide corridors for cyclic dungeons
- because: HANDOFF backlog "corridor widening for cyclic", T-20261116-22, L-059
- files: scripts/mpw_places.py, scripts/mpw.py, tests, references/cli-generate.md, README.md
- `gen dungeon --method cyclic --corridor N` (1 to 3): edges carved N wide as open gaps; locks and one-way flags kept and applied to every gap square. Agent 2 reaches every room 100/100 seeds at corridor 2; agent 3 at corridor 3 90/100. Default byte-identical. Tests: 267 pass, 2 skip.

### C-20261116-14 · 2026-11-16 · 0.21.0: wide corridors for wide bodies
- because: HANDOFF backlog "nav/path door widening", T-20261116-21
- files: scripts/mpw_places.py, scripts/mpw.py, tests/test_path.py, references/cli-generate.md, README.md
- `gen dungeon --corridor N` (bsp, 1 to 3) carves N-wide corridors; above 1 the room openings stay open gaps rather than doors. Recorded in the recipe so `check` regenerates it. Default byte-identical. Tests: 266 pass, 2 skip.

### C-20261116-13 · 2026-11-16 · 0.20.0: agent-aware path
- because: HANDOFF backlog item "an agent-aware `path`", T-20261116-20
- files: scripts/mpw_path.py, scripts/mpw_export.py, scripts/mpw.py, tests/test_path.py, references/cli-generate.md, README.md
- `path --agent N` searches the same top-left anchored N x N erosion as `export --nav --agent N` (one shared function, mpw_path.erode); `--from`/`--to` name the body's top-left square; the JSON carries `agent`. Square dungeon and battle grids only; hex, decks and worlds are refused. `--agent 1` (default) is unchanged. Tests: 264 pass, 2 skip.

### C-20261116-12 · 2026-11-16 · 0.19.0: nav export agent-size erosion
- because: HANDOFF backlog item "nav export agent-size erosion", T-20261116-19
- files: scripts/mpw_export.py, scripts/mpw.py, tests/test_export.py, references/cli-export.md, README.md
- `export --nav --agent N` keeps only squares where an N x N body fits with its top-left square there, then merges rectangles and portals as before; the nav bars run on the eroded grid; JSON gains `agent`. `--agent 1` (default) is byte-identical; 0 is refused. Tests: 261 pass, 2 skip.

### C-20261116-11 · 2026-11-16 · 0.18.0: per-place seeds for region chunks
- because: book-build backlog row 4 (rest), T-20261116-18
- files: scripts/mpw_gen.py, scripts/mpw.py, tests/test_mpw.py, README.md
- `gen region --chunk COL,ROW [--chunk-km 250]` windows one chunk of the parent; its detail seed is `place_seed(world_seed, "region", "col,row@km")`, recorded under `place` so `check` regenerates it. Coast and rivers still come from the parent. Default outputs byte-identical. Tests: 260 pass, 2 skip.

### C-20261116-10 · 2026-11-16 · 0.17.0: per-place seeds for sector systems
- because: book-build backlog row 4 (SA ch. 26), T-20261116-17
- files: scripts/mpw_space.py, scripts/mpw.py, tests/test_space.py
- `gen sector --systems` writes systems/<hex>/ for each world, each from `place_seed(seed, "system", hex)` (blake2b, 8 bytes); `gen system --sector-seed S --hex H` makes the same system alone, byte-identical. Tests: 258 pass, 2 skip.

### C-20261116-9 · 2026-11-16 · 0.16.0: ink-and-parchment carries period 1600
- because: HANDOFF next item 1 (built-in styles with a period year), T-20261116-16
- files: scripts/mpw_render.py, tests/test_mpw.py, README.md
- The ink-and-parchment style now has `period=1600` (early-modern look), so `check --style ink-and-parchment` adds the period bar without `--period`; a Mollweide or Robinson recipe in that style now fails it. The modern styles carry no year. Tests: 255 pass, 2 skip.

### C-20261116-8 · 2026-11-16 · 0.15.0: check --period
- because: build backlog row 3 (period lint), T-20261116-15
- files: scripts/mpw_render.py, scripts/mpw.py, tests/, TESTS.md
- `check --period YEAR` (with `--period-kind map|chart|mappa` and `--uses`) fails every convention on the map younger than YEAR (bar scale 1275, contours 1791, Mercator 1569, Robinson 1963 and the rest of the book table); a style may carry a `period` year. Tests: 254 pass, 2 skip.

### C-20261116-7 · 2026-11-16 · 0.14.0: harbour ranking caps ports
- because: L-058 (port share 0.889 on 24 worlds), T-20261116-14
- files: scripts/mpw_gen.py, tests/, LEARNINGS.md, TESTS.md
- Open-coast settlements are port candidates ranked by harbour score (shelter, depth, river mouth, rank); the best ceil(settlements/4) become ports; bar 14 also fails over the cap. Share 0.889 -> 0.261.
- Tests: 252 pass, 2 skip.

### C-20261116-6 · 2026-11-16 · 0.13.0: block dungeons, ports on open coast
- because: build backlog rows 7 and 21 (L-052..L-057)
- files: scripts/mpw_places.py, scripts/mpw_gen.py, scripts/mpw_human.py, tests/, references/cli-generate.md, LEARNINGS.md, TESTS.md
- `gen dungeon --method blocks`: exit-matched 7x7-square blocks, block-count bar scaled to the grid, up to 32 restarts recorded as `blocks.rerolls`; two new `check` bars. bsp, cave and cyclic output unchanged.
- Ports: open sea flooded in from the map border (zoom windows inherit the parent's); a settlement is a port only when it touches open sea; new `check` bar. Other files byte-identical on seed 7.
- Tests: 249 pass, 2 skip.

### C-20261116-5 · 2026-11-16 · 0.12.0: landlocked drainage, rain-shadow margin, battle layout, treasure placement, battle legend
- because: L-009 closed (L-047, L-048); battle render defects from session 17 (L-044..L-046); wiki run found `legend` crashing on battle maps
- files: scripts/mpw.py, scripts/mpw_gen.py, scripts/mpw_places.py, tests/, evals/evals.json, LEARNINGS.md, TESTS.md
- Zoom windows with no sea seed Priority-Flood from border cells where the parent's flow leaves; bar 1 accepts rivers ending there. Worlds and windows with sea are byte-identical on seeds 1-8; all-land grandchildren change (they now have rivers).
- Bar 7 skips the rain-shadow judgement when windward rain is under 50 cm/yr (24-seed sweep, T-20261116-8).
- Battle maps: title in a band above the grid, legend in a band below; no square hidden. Note: since 0.11.0 old battle seeds need `--density sparse` to match.
- Cyclic `--branches` treasure always on a floor cell inside its room (old code: 49 of 120 outside).
- `legend` lists battle-map legends; city and dungeon recipes get a clean "no legend" message.
- Eval case trigger-projection added, 3/3. Tests: 241 pass, 2 skip.

### C-20261116-4 · 2026-11-16 · 0.11.0: lock-aware paths, jump point search, nav export, battle density and legend, dungeon branches
- because: backlog items from Step D and the Step E review; L-041; source pass 4
- files: scripts/mpw.py, scripts/mpw_path.py, scripts/mpw_export.py, scripts/mpw_places.py, scripts/mpw_space.py, scripts/mpw_render.py, tests/, references/, LEARNINGS.md
- `path` on a cyclic dungeon fetches each key before its lock, honours one-way doors and reports the pickups; `--ignore-locks` keeps the old search (30 seeds: every path exists, none crosses a lock early).
- `path --jps`: jump point search on square dungeon and battle grids, same cost as A* on 1,200 pairs with 37,932 expansions against 130,239; slower than A* in pure Python (L-043), and it refuses hex maps, decks, worlds and 4-way moves.
- `export --nav`: walkable squares merged into rectangles with a portal list, as JSON for an engine.
- `gen battle --density sparse|normal|dense` (default normal, 0.22 of cells hold a feature; sparse is the old map) and a legend that lists only what is on the map (L-050, L-051).
- `gen dungeon --method cyclic --branches N` (0 to 8): dead-end side rooms with treasure and secret doors, never keys; without the flag old seeds are byte-identical.
- Fixed: the system diagram's habitable-zone legend entry appears exactly when the zone is drawn (L-041 closed).
- References: source pass 4 cleared 36 marks and corrected 10 (spin-gravity limit 1 rpm, Dungeon Alchemist licence, TouchTerrain tile width, package sizes); note in ai-docs/notes/2026-11-16-source-pass-4.md.
- Description names OpenStreetMap and Overpass data with its licence and is back under 1,024 characters (1,007); L-042 closed: find trigger 1/3 before, 3/3 after in T-20261116-4 and 3/3 again on the shortened text (T-20261116-5).
- SKILL.md body trimmed from 24.5 KB to 8.7 KB; per-verb detail moved word for word to references/cli-read-write.md, cli-find.md, cli-generate.md, cli-render.md and cli-export.md, read on demand. evals/run.py is the kept eval runner (standard library).
- Tests: 233 pass, 2 skip. Evals 38/38 runs (T-20261116-4).

### C-20261116-3 · 2026-11-16 · Evals rerun, learnings consolidated, test runs archived
- The dd2vtt action case now needs a gen-battle recipe (seed 3, 20x16) that passes `mpw.py check`; a lone .dd2vtt fails it. Rerun: 13/14 (T-20261116-2), find-place undertriggers (L-042).
- LEARNINGS consolidated (41 to 17 active): merged L-022 into L-021, L-031 into L-010, L-033 into L-020; archived L-001..L-008, L-011, L-013..L-019, L-023, L-025, L-027, L-036, L-037, L-040 to LEARNINGS-ARCHIVE.md as enforced by tests or code; code names added to L-009, L-010, L-012, L-020.
- TESTS.md runs T-20261114-1 to T-20261115-5 moved to TESTS-ARCHIVE.md.
- because: T-20261116-2

### C-20261116-2 · 2026-11-16 · 0.10.3: VERSION constant, README bar count, Hill spacing note
- because: wiki run for 0.10.2 found mpw.py VERSION stuck at 0.10.0, README "(0.2.0, unreleased)" and 13 bars, CHANGELOG 0.6.0 Hill spacing vs the check bar's 10
- files: scripts/mpw.py, plugin.json, .claude-plugin/plugin.json, README.md, CHANGELOG.md
- Version strings agree; README and the 0.6.0 entry match what the code does.
### C-20261116-1 · 2026-11-16 · 0.10.2: Step F description triggers, eval suite in evergreen format
- because: Step F; T-20261116-1 (trigger-read-gpx 0/3 before the fix)
- files: skills/mapwright/SKILL.md, evals/evals.json, TESTS.md, evergreen.json, plugin.json, .claude-plugin/plugin.json, ai-docs/log.md
- Description names export (engine heightmaps, Tiled, Universal VTT), paths, travel and chokepoints, game map kinds and sci-fi sector, system, planet and deck, keeps the boundaries (evergreen-map, chartwright, polywright-capture, pixelwright), 1,024 chars or less. Step 1 lists which request goes to which verb. evals.json is now an `evals` list: 8 triggers, 4 decoys, 2 action cases with command evidence and baselines.
### C-20261115-9 · 2026-11-15 · 0.10.1: Step E example maps; render --title on grid maps; space determinism bar ignores extra files
- because: Step E (one keepable map per kind), L-039, L-040, L-041
- files: scripts/mpw.py, scripts/mpw_places.py, scripts/mpw_space.py, tests/test_places.py, tests/test_space.py, LEARNINGS.md, plugin.json, .claude-plugin/plugin.json, ask/mapwright-step-e-1, ai-docs/notes/2026-11-15-step-e-maps.md
- `render --title` now names city, dungeon and battle maps (space maps warn that it is unused). The sector/system/planet/deck byte-identical bar compares only the files the gen writes, so a render saved in the folder no longer fails it.
### C-20261115-8 · 2026-11-15 · Converted to an evergreen unit
because: the plugin had companions but no schedule or research log.
files: evergreen.json, RESEARCH.md, MAINTENANCE.md, skills/mapwright/SKILL.md
Added evergreen.json (pointer mode, tier moderate, next due 2026-12-14), RESEARCH.md summarising references/, MAINTENANCE.md, and pointed the skill's Maintenance section at them.

### C-20261115-7 · 2026-11-15 · 0.10.0: pathfinding commands (path, path --field, travel, check --chokepoints and --fair)
- because: user request (references/pathfinding.md section 11), T-20261115-7, L-036, L-037, L-038
- files: scripts/mpw_path.py (new), scripts/mpw.py, tests/test_path.py (new), skills/mapwright/SKILL.md, README.md, TESTS.md, LEARNINGS.md, references/pathfinding.md, plugin.json, .claude-plugin/plugin.json
- `path DIR --from --to` finds the cheapest route on dungeon, battle (square and hex), deck, world and region recipes and writes path.json, path.geojson and path.svg. `path --field` writes a Dijkstra field with a flow step per cell. `travel` gives walking, off-path or riding hours by Tobler's hiking function on worlds and regions. `check --chokepoints` lists cut cells, what each cuts off and the minimum entrance-to-goal cut; `check --fair` gives per-start distances to resources and first-reach areas.
- Rulings:
  - Square grids move 8 ways by default (diagonal sqrt 2), never past a wall corner and never diagonally into or out of a door; `--moves 4` for plain 4-way.
  - Cyclic dungeons keep their one-way doors (L-034) and treat locks as open; path.json says how many locks it opened.
  - World and region paths reuse the road router's step cost unchanged, which charges terrain and bridges on the cell entered, so world costs are directed and A to B can differ from B to A.
  - A deck lift step costs 3 m; deck squares are 1.5 m.
  - `path --jps` and `export --nav` are not built in this release.
### C-20261115-6 · 2026-11-15 · 0.9.0: dungeons (goal, cave flags, cyclic, expressive range) and geoBoundaries licences
- because: user request (book build backlog rows 1, 2, 5, 8, 9, 10), T-20261115-6, L-033, L-034, L-035
- files: scripts/mpw_places.py, scripts/mpw.py, scripts/mpw_find.py, tests/test_places.py, tests/test_find.py, tests/fixtures/dungeon-070-bsp (new), tests/fixtures/dungeon-070-cave (new), skills/mapwright/SKILL.md, README.md, references/sources-and-terms.md, ai-docs/notes/book-build-backlog.md, plugin.json, .claude-plugin/plugin.json
- Every new dungeon has an entrance and a goal, both drawn on map.svg and written to grid.json and features.geojson. bsp and cave place the goal at the square farthest from the entrance. `check` adds bars for that, for an entrance-to-goal path at least the map width, and for no isolated wall squares. Cave rules are flags (`--fill --passes --birth --survival --radius --border`) kept in the recipe. `gen dungeon --method cyclic` builds a lock-and-key graph on a grid of 7-square cells and raises it to the same grid.json BSP writes, so render, export and check work on it; check adds cycle rank, adjacency, key before lock, the lock as a gate on the squares, and a return path. `check --range METHOD` writes range.json and range.svg. `fetch` reads `boundaryLicense` from a geoBoundaries API answer and records it for the answer and its download links.
- Rulings:
  - Recipes without `params.goal` (0.7.0 and older) are rebuilt the old way, so they still regenerate byte for byte.
  - Minimum path is the map width, as the notes suggest; a bsp or cave map under it is re-rolled from a new stream (at most 16), a cyclic graph that cannot be placed from stream 2000 + k (at most 64); the count is stored in grid.json.
  - Cyclic pattern: path a short and locked at the goal, the key at the far end of b next to the goal, a one-way valve from the goal down to the key. b is enterable from the start (the book's "not enterable there" is not built). Nested cycles are two-cell bumps that keep the edge they sit on, half of them with a one-way middle door (hidden shortcut).
  - The cave default stays 0.45, 5 passes, 5/4 (TESTS.md table).
  - Expressive range metrics are mapwright's own; dead-end share counts the parts joined by one bridge, loop share counts corridor squares on a loop.
  - Version 0.9.0, skipping 0.8.0, which another branch takes.
### C-20261115-5 · 2026-11-15 · 0.8.0: aistyle, an optional AI style pass that keeps the coast
- because: user request (Step D.10), T-20261115-5, L-028, L-029, L-030, L-031, L-032
- files: scripts/mpw_aistyle.py (new), scripts/data/aistyle-zimage-turbo.json (new), scripts/mpw.py, scripts/mpw_render.py, tests/test_aistyle.py (new), tests/aistyle_grid.py (new), skills/mapwright/SKILL.md, README.md, TESTS.md, LEARNINGS.md, references/ai-image-models.md, ai-docs/notes/2026-11-15-aistyle-measurements.md (new), plugin.json, .claude-plugin/plugin.json
- `aistyle RECIPE --look painted-atlas|ink-and-parchment|satellite|watercolour` renders a world or region without roads, symbols or text, sends that picture to a ComfyUI server as the init image of an img2img pass (standard library urllib: upload, queue, poll, download), then sets lakes, rivers, roads, symbols, labels, legend, scale bar and north arrow in code on top of the result and writes PNG, SVG or PDF. The workflow is a JSON template in scripts/data with the model files as slots (Z-Image Turbo, Apache 2.0, by default; `--workflow`, `--model`, `--clip`, `--vae` swap it). The server comes from `--host` or `MAPWRIGHT_COMFYUI`; there is no default address and none is stored. `--dry-run` writes the control PNG and the workflow JSON and contacts nothing. `doctor` reports whether a server answers and holds the model files.
- Every pass is measured against the recipe's own geometry: land IoU by a colour table trained on the picture away from the coast (bar 0.92), code-set rivers on painted land (0.98), settlements on painted land (0.94). Lakes and river lines the model kept are reported without a bar, because both are redrawn in code (L-028). Default and ceiling denoise 0.45, from 72 measured pictures. A sidecar `NAME.aistyle.json` records model, licence class, look, prompt, seed, denoise typed and as run, steps, workflow hash, tool version and the numbers. `check` adds one optional bar per sidecar in the recipe folder (`--no-aistyle` skips them).
- `mpw_render.render_parts` returns the map's SVG lines in named parts (head, ground, water, coast, over); `render_svg` joins them and is byte-identical to before. Label boxes are read in viewBox units, so a composite drawn at another pixel size is measured correctly.

### C-20261115-4 · 2026-11-15 · 0.7.0: export to engines, Tiled, tabletop, mesh and print
- because: user request (Step D.9), T-20261115-4, L-024, L-025, L-026, L-027
- files: scripts/mpw_export.py (new), scripts/mpw.py, scripts/mpw_places.py, tests/test_export.py (new), skills/mapwright/SKILL.md, README.md, ai-docs/plans/design.md, plugin.json, .claude-plugin/plugin.json
- `export` takes `--to` (or reads the target from the extension) and now writes: engine heightmaps from a world or region (`unity` RAW, `unreal` 16-bit PNG, `godot` R16 or 16-bit PNG, `roblox` heightmap plus a colormap) with an `.import.json` sidecar; Tiled maps (`.tmj`) of dungeons, square battle maps and deck plans; deck plans as Universal VTT, one file per deck; hex battle maps as PNG; a terrain mesh (`.obj`) with a polywright manifest; and print-ready PDF and PNG at a paper size with bleed and crop marks. Every writer reads its own file back and prints proof bars. The Universal VTT bars gain one: colours alpha first (AARRGGBB), every portal closed, no wall under a door (checked against the importer facts in references/cities-and-dungeons.md; the 0.5.0 dungeon and battle export already met all three). `doctor` lists the export targets and says when print is skipped for want of a browser; `explain` knows heightmap, bleed, crop-marks, tmj and uvtt.
- Rulings:
  - Heightmaps stretch the lowest to the highest height over the full range; the sidecar carries the scale.
  - Unity, Unreal and the mesh take vertex samples from edge to edge; Godot and Roblox take pixel centres, the identity at the recipe's raster size.
  - A region that is not square still gives a square Unity or Unreal heightmap, with different metres per pixel east and north (the engines set width and length apart); Roblox and Godot keep the shape.
  - Default size is the smallest the engine takes at or above the recipe raster: 513 for Unity and 1009 for Unreal from a 512 px raster.
  - Unity rows are written north first; `--flip` writes south first. Which one Unity expects is not verified.
  - Godot gets `.r16` by preference: Terrain3D reads PNG as 8 bit. A 16-bit PNG is still offered.
  - Roblox is 8 bit unless `--bits 16`; sea and lake beds are Mud and water is added with the Sea Level tool; the colour table is from the reference, not checked in Studio.
  - Tiled gids are 1 wall, 2 floor, 3 door, 4 tree, 5 lift, 6 airlock, 0 empty; the decks of a ship are tile layers of one map; `--csv` writes Tiled's own CSV shape (local ids, -1 empty); `--encoding base64` is zlib.
  - Deck plans to Universal VTT: space counts as wall, a lift is floor, the airlock's outer door is a portal, at least 50 px per square.
  - The mesh is OBJ with x east, y north, z up, in real metres; `--print-mm` gives millimetres and a 2 mm base; the bottom is a fan from the centre; the manifest uses polywright's contract fields with status `model`, and `-o FOLDER` writes polywright's asset layout.
  - Print: the page is the paper plus the bleed; crop marks sit inside the bleed on the trim lines and stop 1 mm short of the corner; `contain` with a 10 mm margin is the default and `cover` crops; PNG pixels are round(mm / 25.4 x dpi); a name with no extension writes both files.
  - Hex battle maps get no Universal VTT (L-026) and no Tiled export yet.

### C-20261115-3 · 2026-11-15 · 0.6.0: gen sector, gen system, gen planet, gen deck
- because: user request (Step D.8), T-20261115-3, L-021, L-022, L-023
- files: scripts/mpw_space.py (new), scripts/data/near-stars.csv (new), scripts/mpw.py, tests/test_space.py (new), skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json
- `gen sector` places one world per occupied hex of a subsector (8x10) or sector (32x40), joins them by the relative neighbourhood graph plus the minimum spanning tree so the graph is always connected, marks routes beyond the jump range as long, and writes a T5 tab-delimited file; `--real` places twelve near stars from a small bundled table by parallax. `gen system` builds a star, planets placed 12 mutual Hill radii apart (the check bar accepts 10 or more), moons inside the Hill sphere, and draws a schematic and a to-scale diagram. `gen planet` samples 3D noise on the sphere for six kinds of world, so the texture has no seam and no pole pinch. `gen deck` lays out ship or station decks with a spine corridor, doors, an airlock and lifts. `check` runs the space bars; `export` writes a planet as a sphere PNG plus a hand-off note, or a sector as a T5 file; `render --view scale` draws a system to scale.

### C-20261115-2 · 2026-11-15 · 0.5.0: gen city, gen dungeon, gen battle, export to Universal VTT
- because: user request (Step D.7), T-20261115-2, L-018, L-019, L-020
- files: scripts/mpw_places.py (new), scripts/mpw.py, tests/test_places.py (new), skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json
- `gen city` grows rings and gate roads from a market (the Watabou ward plan reimplemented, not copied), cuts blocks into lots that each keep street frontage, puts buildings on them, a wall with gates and named districts, and can sit on a parent world's settlement (name, language, coast and river). `gen dungeon` makes BSP rooms with loops or cellular caves with doors and lights; `gen battle` makes square or hex battle maps at a whole number of pixels per square. `check` runs place bars (reachability of streets, blocks, rooms, doors and floor; lots and walls; whole-pixel grid; Universal VTT round trip; byte-identical regeneration; label bars). `export` writes a Universal VTT file. `render` draws place recipes in ink-and-parchment or blueprint.

### C-20261115-1 · 2026-11-15 · 0.4.0: find and fetch
- because: user request (Step D.6), T-20261115-1, L-016, L-017
- files: scripts/mpw_find.py (new), scripts/mpw.py, tests/test_find.py (new), skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json
- `find` matches a place, time or subject against a 25-source catalogue built from references/sources-and-terms.md, each with licence, credit and rate; `--online` adds Nominatim, Wikimedia Commons (per-file licence and author), Library of Congress and a built OpenTopography request. `fetch` downloads one file with a generic `mapwright/<version>` User-Agent, a per-source rate limiter kept on disk across runs, a disk cache, a 200 MB cap, refusals for the never-scrape list and whole-planet or global sets, and writes sources.json and CREDITS.txt beside the file. API keys come from the environment and never reach the cache name or the credit files. SKILL.md documents the private-address guard.

### C-20261114-5 · 2026-11-14 · 0.3.0: read and trace
- because: user request (Step D.5), T-20261114-4, L-013, L-014, L-015
- files: scripts/mpw_read.py (new), scripts/mpw.py, tests/test_read.py (new), tests/roundtrip_trace.py (new), skills/mapwright/SKILL.md, README.md, plugin.json, .claude-plugin/plugin.json
- `read` reports a picture's size, colour class shares and dominant colours, runs tesseract when present (else every text field is "not sure" with the reason), fits an affine georeference from 3 or more `--gcp` points with residuals and metres per pixel, and writes a world file. `read --prompt` gives an agent a checklist for its own vision; `read --answers` checks those answers (boxes, swatch colours, scale bar against the GCP fit). `trace` turns a colour class or colour into polygons with holes or centre lines, simplified by Douglas-Peucker, in pixels or georeferenced. PNG is decoded with zlib; Pillow is optional for other formats. `doctor` probes Pillow and tesseract. Plugin version files caught up from 0.1.0 to 0.3.0.

### C-20261114-4 · 2026-11-14 · 0.2.0 (unreleased): render, label, legend, style, serve, sheet; label bars in check
- because: user request (Step D.4), T-20261114-3, L-010, L-011, L-012
- files: scripts/mpw_render.py (new), scripts/mpw.py, tests/test_mpw.py, skills/mapwright/SKILL.md, README.md
- `render DIR -o out.svg|png|pdf` draws a recipe folder from its files alone: land raster per style with Horn hillshade, depth-tinted sea, lakes, rivers widened by flow, roads by rank, settlements, labels, a legend of only the symbols drawn, a scale bar and a north arrow. PNG and PDF come from headless Chrome or Edge, with a clear error when neither is found. `label` places point, area and river labels greedily in priority order with collision boxes against labels, settlement dots and the map furniture, and reports what it dropped. Text width comes from a shipped wide table (checked to be at least as wide as Georgia, Arial, Palatino and Times) or a TTF's hmtx with `--font`. `style` lists six looks (topographic, atlas, satellite, ink-and-parchment, blueprint, star-chart; star-chart is a palette plus star field). `serve` wraps the SVG in a pan and zoom page bound to 127.0.0.1 only. `sheet` sets several styles or seeds side by side. `check` adds three label bars: no overlaps, none cut by the edge, OCR read-back (skipped with a reason when tesseract is absent, never a pass).

### C-20261114-3 · 2026-11-14 · 0.2.0 (unreleased): names, settlements, roads; relative parent path; 13 bars
- because: user request (Step D.3), L-007, L-008, L-009
- files: scripts/mpw_names.py (new), scripts/mpw_human.py (new), scripts/mpw_gen.py, scripts/mpw.py, tests/test_mpw.py, skills/mapwright/SKILL.md, README.md
- `names` samples a sound pattern (six styles or a custom C/V/F/S/N pattern), lists styles and renames a world. `gen world` stores the language in recipe.json and names.json and places scored, spaced and ranked settlements, A* roads over a relative neighbourhood graph, and names for settlements, rivers (one per main stem), lakes, seas and oceans, mountain ranges and landmasses. Children keep parent settlements, roads and names, lift parent settlement and road cells out of new sea or lake cells, and add villages and tracks. The child recipe stores its parent path relative to itself; absolute paths still read. `check` gains bars 8 to 13.

### C-20261114-2 · 2026-11-14 · 0.2.0 (unreleased): gen world, gen region / zoom, check; Robinson as PROJ
- because: user request (Step D.2 of ai-docs/plans/design.md), T-20261114-2, L-003, L-004, L-005, L-006
- files: scripts/mpw_gen.py (new), scripts/mpw.py, tests/test_mpw.py, skills/mapwright/SKILL.md
- `gen world` builds the recipe folder and map.svg from plates with distance-to-boundary uplift, domain-warped fBm, 15 steps of implicit stream-power erosion, Priority-Flood with epsilon, single receivers, one-outlet lakes, climate and biomes. `gen region` and `zoom` make a child map by IDW of 3 parent cells plus detail noise, with the parent's coast as a sign constraint and parent rivers burnt in. `check` runs seven numbered proof bars. Robinson now uses PROJ's cubic-spline coefficients (float32, as PROJ stores them) and matches PROJ's builtins.gie rows to 0.1 mm.

### C-20261114-1 · 2026-11-14 · 0.1.0 scaffold: mpw.py doctor, explain, inspect, convert, measure, project
- because: user request (Step D.1 of ai-docs/plans/design.md), T-20261114-1
- files: plugin.json, .claude-plugin/, skills/mapwright/SKILL.md, scripts/mpw.py, tests/, evals/evals.json, AGENTS.md, CLAUDE.md, README.md
- First hub skill draft and a standard-library CLI: file inspection for seven formats, GeoJSON/GPX/KML conversion with shapefile reading, Vincenty geodesics with fallbacks, ellipsoid area, scale, and six projections with inverses.
