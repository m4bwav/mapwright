# r/mapmaking wishlist (2026-12-21)

This wishlist records what people requested in one r/mapmaking thread. Source: [the thread](https://sh.reddit.com/r/mapmaking/comments/1yqaisv/to_any_developers_on_this_sub_we_have_enough_map/), read on 2026-12-21 from the page text about four hours after it was posted, and checked again against the page at about five hours, which added no new requests. Every request is summarised in our own words. No user names and no quoted comments are kept.

The thread's point: map generators are plentiful. What people lack is help with a map they already have: bring it in, change it, and work out what follows from it.

This file records what was asked and how far mapwright is from it. "Today" was checked against the commands and references at 1.5.0, and is updated as rows ship.

11 requests in 5 groups. Status is one of: no, partly, or generated maps only (mapwright does it, but only on a world it grew itself).

## Import and edit

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W1 | Import a map made somewhere else, with as much of its information as possible. The named pain: tools that only analyse maps they generated themselves | Shipped. 1.7.0 adds One Page Dungeon and Medieval Fantasy City Generator exports as dungeon and city folders. 1.6.0 covers pictures, greyscale heightmaps, GeoJSON and Azgaar `.map`: `import` writes a world recipe folder and every world command runs on it ([importing-maps.md](../../references/importing-maps.md)). It keeps the coast, heights, rivers, lakes, settlements and names the source holds, and says what it filled in | Watabou's village generator is untried. Borders, cultures, lettering on a picture and mountain symbols are not read. Newer Azgaar saves need their rivers exported beside them |
| W2 | Edit an imported map and keep what it holds | No. A recipe grows from a seed. `names` can rename a world, and `lint` reads a hand-edited room plan or `sandbox.json` | No command moves a coast, raises a range or reroutes a river and then reruns the steps that depend on it (rivers, climate, settlements) |

## Analysis layers on an existing map

The thread asked for tools that lay these out on the user's own map, since most people still do them by hand.

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W3 | Biomes | Shipped for imports in 1.8.0. With heights, the Koppen group agrees with the original on 88 to 91 percent of the land | Without heights 59 to 73 percent, or 71 to 81 with the mountains marked (W6) |
| W4 | Ocean currents | Shipped for imports in 1.8.0: 82 to 100 percent of the original currents come back with the same kind, from any input | Rules by coast and latitude, not a circulation model with gyres |
| W5 | Tectonics | Generated maps only. `gen tectonic --parent WORLD` draws plates, boundaries, subduction teeth, arc volcanoes and plate motion, because the generator knows the plates it started from | Nothing proposes plates for a coastline and mountains drawn by someone else. See the open question below |
| W6 | Topography | Shipped in 1.9.0: `import` estimates heights from the coast, the drawn rivers and marked mountains. Every river runs downhill. Mean error 561 to 909 m without marks, 316 to 635 m with exact marks | An estimate, not a reading. Mountain symbols are not recognised by shape; a colour, a box or GeoJSON has to point at them |
| W7 | How civilisation would lay out: where towns, roads and borders would fall given the land | Shipped for imports in 1.8.0: towns, roads, `gen realms`, `travel` and `path` run at the map's real size (`--km`). With heights, 95 to 100 percent of the original cities and towns have a new one within 35 km | Realm borders were not measured. Without heights town sites agree less |

Open question on W5, asked in the thread and not answered by the time it was read. "Lay out tectonics on my map" could mean any of four things:

1. Draw today's plate boundaries by hand, with the tool keeping the drawing tidy.
2. Have the tool fit plausible present-day boundaries to the land as drawn.
3. Run the plates forward in time.
4. Work backward to a history that could have produced the map.

Pick one before building. Option 2 is the closest to what `gen tectonic` already draws.

## Drawing help

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W8 | An accessible way to give a map texture: hills, mountains and trees. These take long practice to draw by hand, so many maps stay flat colour | Shipped in 1.10.0: `render PICTURE --mountains --hills --forest` draws the fantasy style's symbols over any map picture, in areas named by colour, box or `trace` outline, or as a clear layer. `render --style fantasy` and `limned` work on an imported map since 1.6.0 | The user names the areas. Roads in colours other than ink or blue are not avoided |

## Projections

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W9 | Convert a map picture from one projection to another, in either direction, without the output degrading. The named pair is equidistant conic and equirectangular. A free converter people use now was called too lossy for more than tracing over. A related use: recentre a projection on a chosen continent | No. `project` converts one point at a time in six projections (Web Mercator, equirectangular, Mollweide, Lambert azimuthal equal-area, Robinson, Equal Earth) with `--lon0` and `--lat0` | No equidistant conic. No command reprojects a whole picture or a whole vector file. [formats-and-tools.md](../../references/formats-and-tools.md) points to GDAL for warps. Resampling always costs something, so the bar would be a measured round-trip error and an output sized so no source pixel is thrown away. Vector layers can move between projections exactly |

## Hex maps

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W10 | Lay a hex grid over an existing map | Shipped in 1.11.0: `render MAP --hexes 10km` lays numbered hexes over a picture, world, region or city, with a stated scale and a table of what each hex holds | On a map in degrees the scale is true at the middle latitude only; the command prints the error at the edges |
| W11 | Add a more detailed sub-hex map inside any chosen hex, as wanted | No for land maps. Nearest: `gen region --chunk COL,ROW` regenerates one square chunk of a generated world with its own seed, and `gen system --sector-seed S --hex H` makes the system for one sector hex | Child hex maps keyed to a parent hex ID, at a stated ratio of small hexes to one large hex, that keep the parent hex's terrain and edges |

## What most rows share

W2 to W8 and W10 all wait on the second half of W1: a way to turn an outside map (a picture, a heightmap, traced outlines) into a recipe folder. That one step would let the existing climate, biome, tectonic, settlement, route and fantasy-style code run on a map mapwright did not grow.

## What the thread said about tools

These are not feature requests. They bear on how anything from this list should be built and described.

- Rules of thumb that are good enough for the job were welcomed. Claims of real-world physics were not believed. One commenter with a modelling background said detailed erosion and climate simulation is a research field of its own. Keep saying plainly which outputs are approximations.
- Cloning a commercial terrain tool was called wrong. Build from published methods, as the references already do.
- A tool should name the problem it solves, and be tried by the people who asked before it is called done.
- The asks were short on detail, and commenters said so. Each row above needs its scoping questions answered first.
- The mood toward AI-built map tools was hostile, and the subreddit's rules ban advertising. This fits the read-only rule for that community in [HANDOFF.md](../HANDOFF.md). Do not announce anything built from this list there.
