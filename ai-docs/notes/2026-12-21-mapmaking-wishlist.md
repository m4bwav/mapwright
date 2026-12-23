# r/mapmaking wishlist (2026-12-21)

This wishlist records what people requested in one r/mapmaking thread. Source: [the thread](https://sh.reddit.com/r/mapmaking/comments/1yqaisv/to_any_developers_on_this_sub_we_have_enough_map/), read on 2026-12-21 from the page text about four hours after it was posted, and checked again against the page at about five hours, which added no new requests. Every request is summarised in our own words. No user names and no quoted comments are kept.

The thread's point: map generators are plentiful. What people lack is help with a map they already have: bring it in, change it, and work out what follows from it.

This file records what was asked and how far mapwright is from it. "Today" was checked against the commands and references at 1.5.0, and is updated as rows ship.

11 requests in 5 groups. Status is one of: no, partly, or generated maps only (mapwright does it, but only on a world it grew itself).

## Import and edit

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W1 | Import a map made somewhere else, with as much of its information as possible. The named pain: tools that only analyse maps they generated themselves | Shipped. 1.7.0 adds One Page Dungeon and Medieval Fantasy City Generator exports as dungeon and city folders. 1.6.0 covers pictures, greyscale heightmaps, GeoJSON and Azgaar `.map`: `import` writes a world recipe folder and every world command runs on it ([importing-maps.md](../../references/importing-maps.md)). It keeps the coast, heights, rivers, lakes, settlements and names the source holds, and says what it filled in. 1.23.0: towns, realms and other names of a picture, listed in a CSV. 1.33.0: `serve PICTURE --out NEW` is a page to mark legend, towns, mountains, colours and scale on the picture and import it. 1.34.0: names, frames and margins are no longer read as land. 1.35.0: Azgaar saves keep rivers, states and biomes, and its JSON export is read. 1.36.0: `--outline` reads maps drawn in lines, where sea and land have the same colour. 1.37.0: `--river-colour` reads rivers and lakes drawn as lines. 1.39.0: `read --towns` finds the dots of towns and draws close-ups to read their names from. 1.43.0: tried on real files of three generators: lakes and names of Azgaar maps stay, its cells as GeoJSON bring heights, and Watabou's villages are read | Rivers drawn in the same ink as the roads are not told from them. The program does not read lettering itself: a person or an agent fills in the names. Towns drawn as rings, squares or houses are not found, and on maps full of drawn trees two in five finds are wrong. Cultures, provinces and routes of an Azgaar map are not kept |
| W2 | Edit an imported map and keep what it holds | Shipped in 1.15.0: `edit WORLD raise, lower, land, sea, coast or river` on a generated or imported map. Water, climate, towns and roads rerun, the report names what changed, the rest stays, and `undo` is exact. 1.32.0: `serve WORLD --edit` is a page to draw the changes on in the browser | The page shows the result after Apply, not while drawing. Erosion does not run again: tried, and it changes a raised range by 3 to 5 percent (TESTS T-20261222-14) |

## Analysis layers on an existing map

The thread asked for tools that lay these out on the user's own map, since most people still do them by hand.

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W3 | Biomes | Shipped for imports in 1.8.0. With heights, the Koppen group agrees with the original on 88 to 91 percent of the land. 1.26.0: biomes painted on a picture are read by colour (`--biome-colours`), 77 percent of the land against 46 computed. 1.27.0: `read` lists the colours of the legend for it | Colours closer than a hillshade are mixed up. On a map that paints neither heights nor biomes: 59 to 73 percent, or 71 to 81 with the mountains marked (W6). Names in a legend are read only where tesseract is installed |
| W4 | Ocean currents | Shipped for imports in 1.8.0: 82 to 100 percent of the original currents come back with the same kind, from any input. 1.24.0: `render --gyres` draws a wind-driven circulation, right on 17 of 18 named currents of the Earth | The climate still uses the rule by coast and latitude. The gyres have no depth, seasons or upwelling |
| W5 | Tectonics | Shipped in 1.14.0: `gen tectonic` on an imported map fits plates, motions and boundary kinds to the land as drawn, `--plates N` sets how many. Drawn peaks found by shape (1.19.0) lift the fit on a picture to 0.31 against 0.19 to 0.22 by chance | One plausible answer. A bare coast without peaks stays near chance: a second idea was tried on 22 worlds and did not repeat. Hand-drawn boundaries, plates over time and a history that made the map are rows W12 to W14 |
| W6 | Topography | Shipped in 1.9.0: `import` estimates heights from the coast, the drawn rivers and marked mountains. Every river runs downhill. 1.19.0 finds drawn peaks by their shape: the estimate then follows the real relief at r 0.70 to 0.82, against 0.22 to 0.52 without. 1.25.0: heights are read from a map painted in height tints (`--height-colours`). 1.29.0: mountains drawn as round humps are found too (r 0.68 against 0.20), and `render --peaks` picks the outline. 1.30.0: `--shaded-relief` estimates heights from light and shadow (r 0.64 against 0.43 on nine real regions) | On a map without height tints it stays an estimate. Overlapping humps are found in part. Smooth plateaus and ice caps come out too low from shading. Of the hills drawn as arcs about two in three are found; forests drawn as trees are not read |
| W7 | How civilisation would lay out: where towns, roads and borders would fall given the land | Shipped for imports in 1.8.0: towns, roads, `gen realms`, `travel` and `path` run at the map's real size (`--km`). With heights, 95 to 100 percent of the original cities and towns have a new one within 35 km. 1.20.0: realms start from the map's own capitals and largest towns and agree with the original on 79 to 99 percent of the land. 1.21.0: `render --realms` draws them on the map. 1.23.0: the towns and capitals of a picture can be listed in a CSV. 1.28.0: realms grow from their names on a map without borders | From a bare picture, realms are no better than chance: give its border colour (1.22.0), its capitals (1.23.0) or the names of its realms (1.28.0, 71 to 85 percent of the land). Without heights computed town sites agree less |

Open question on W5, asked in the thread and not answered by the time it was read. "Lay out tectonics on my map" could mean any of four things:

1. Draw today's plate boundaries by hand, with the tool keeping the drawing tidy.
2. Have the tool fit plausible present-day boundaries to the land as drawn.
3. Run the plates forward in time.
4. Work backward to a history that could have produced the map.

Pick one before building. Option 2 is the closest to what `gen tectonic` already draws.

## Drawing help

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W8 | An accessible way to give a map texture: hills, mountains and trees. These take long practice to draw by hand, so many maps stay flat colour | Shipped in 1.10.0: `render PICTURE --mountains --hills --forest` draws the fantasy style's symbols over any map picture, in areas named by colour, box or `trace` outline, or as a clear layer. `render --style fantasy` and `limned` work on an imported map since 1.6.0. 1.31.0: `--symbols-from` places the symbols by the imported map (82 percent of the marked ground is high, with shaded relief) | From a bare coast the user still names the areas. Roads in colours other than ink or blue are avoided when their colour is given (`--avoid`, 1.16.0) |

## Projections

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W9 | Convert a map picture from one projection to another, in either direction, without the output degrading. The named pair is equidistant conic and equirectangular. A free converter people use now was called too lossy for more than tracing over. A related use: recentre a projection on a chosen continent | Shipped in 1.13.0: `project MAP --from equirectangular --to eqdc` moves a whole picture or vector file, both ways, with `--center` and `--back`. With `--sample nearest` every pixel comes back; the error of `smooth` is measured and printed | Sphere only. Labels in a picture turn with the map |

## Hex maps

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W10 | Lay a hex grid over an existing map | Shipped in 1.11.0: `render MAP --hexes 10km` lays numbered hexes over a picture, world, region or city, with a stated scale and a table of what each hex holds | On a map in degrees the scale is true at the middle latitude only; the command prints the error at the edges |
| W11 | Add a more detailed sub-hex map inside any chosen hex, as wanted | Shipped in 1.12.0: `gen hexcrawl --parent DIR --hex 0807 --ratio 6` opens one hex of a hexcrawl, world or region into small hexes. Child maps made apart agree on every hex they share | On a hexcrawl the finer layout is invented. On a world it is no finer than the world's cells |
| W12 | Draw the plate boundaries yourself, with tidying | Shipped in 1.40.0: `gen tectonic --boundary` and `--lines`, and the page `serve WORLD --plates`. Loose ends are closed, one motion is found for each plate, and lines that do not suit it are reported | Plates shift and do not turn about a pole. Points of a line cannot be dragged on the page. Which side goes under follows from the land and cannot be set |
| W13 | Run the plates forward in time | Shipped in 1.41.0: `gen drift --seed` makes a world by moving its plates, `gen drift --parent` runs a map on. Strip of six stages, plate map with the sea floor by age, and the reason for every range | Plates shift and do not turn, and keep their motion until continents meet. The map is flat with an edge. No hotspot island chains, and no animation of the run |
| W14 | Work backward to a past supercontinent | Shipped in 1.42.0: `gen drift --back --parent MAP` lays the lands of a map together by the coasts that face each other, as a world folder of its own, with a strip of how they came apart. Known pasts: 70 percent of 114 pairs back within 300 km, against 22 for a straight push. The real Atlantic closes to 236 km. Blind judges chose it on 8 of 8 maps. 1.44.0: a map of the whole world is worked on the globe, so every continent comes back in full, also over the edge of the map and near the poles. 97 percent of the ground right on 48 globes with a known past. With ten pairs of places (`--beside`) and two lines (`--cut`) the real Earth goes back to Pangaea, 429 km from the published places on average. 1.45.0: on a map of a region every land that the edge cuts is completed beyond it, so whole continents come back there too, with the made-up parts drawn paler | A guess, since a made-up map has no past. From its coasts alone the Earth finds only South America. Lands that came from elsewhere are laid in with the rest. Mountains stay as they are. What lies beyond the edge of a region is made up: as much land as there is, but only 62 percent of it where there is land |

## What most rows share

W2 to W8 and W10 all wait on the second half of W1: a way to turn an outside map (a picture, a heightmap, traced outlines) into a recipe folder. That one step would let the existing climate, biome, tectonic, settlement, route and fantasy-style code run on a map mapwright did not grow.

## What the thread said about tools

These are not feature requests. They bear on how anything from this list should be built and described.

- Rules of thumb that are good enough for the job were welcomed. Claims of real-world physics were not believed. One commenter with a modelling background said detailed erosion and climate simulation is a research field of its own. Keep saying plainly which outputs are approximations.
- Cloning a commercial terrain tool was called wrong. Build from published methods, as the references already do.
- A tool should name the problem it solves, and be tried by the people who asked before it is called done.
- The asks were short on detail, and commenters said so. Each row above needs its scoping questions answered first.
- The mood toward AI-built map tools was hostile, and the subreddit's rules ban advertising. This fits the read-only rule for that community in [HANDOFF.md](../HANDOFF.md). Do not announce anything built from this list there.
