# r/mapmaking wishlist (2026-12-21)

This wishlist records what people requested in one r/mapmaking thread. Source: [the thread](https://sh.reddit.com/r/mapmaking/comments/1yqaisv/to_any_developers_on_this_sub_we_have_enough_map/), read on 2026-12-21 from the page text about four hours after it was posted, and checked again against the page at about five hours, which added no new requests. Every request is summarised in our own words. No user names and no quoted comments are kept.

The thread's point: map generators are plentiful. What people lack is help with a map they already have: bring it in, change it, and work out what follows from it.

Nothing here is built or scheduled. This file records what was asked and how far mapwright is from it. "Today" was checked against the commands and references at 1.5.0.

11 requests in 5 groups. Status is one of: no, partly, or generated maps only (mapwright does it, but only on a world it grew itself).

## Import and edit

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W1 | Import a map made somewhere else, with as much of its information as possible. The named pain: tools that only analyse maps they generated themselves | Partly. `read` reports size, colour classes and text and fits a georeference from control points. `trace` turns a colour class or one colour into GeoJSON polygons or lines. `inspect` reads vector files and 16-bit heightmap PNGs with a world file | None of that becomes a recipe folder. So `check`, `render`, `gen region`, `gen tectonic`, `gen realms`, `path` and `travel` cannot run on an imported map. [fantasy-maps.md](../../references/fantasy-maps.md) section 9 already lists Azgaar `.map`, GeoJSON and Watabou JSON as inputs to accept; no reader exists yet |
| W2 | Edit an imported map and keep what it holds | No. A recipe grows from a seed. `names` can rename a world, and `lint` reads a hand-edited room plan or `sandbox.json` | No command moves a coast, raises a range or reroutes a river and then reruns the steps that depend on it (rivers, climate, settlements) |

## Analysis layers on an existing map

The thread asked for tools that lay these out on the user's own map, since most people still do them by hand.

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W3 | Biomes | Generated maps only. Worlds and regions get a climate (model 2: winds, rain shadow, continentality, snowline, Koppen class) and biomes. `render --style koppen` draws the classes | Needs W1: land, sea, heights and a latitude band from the imported map |
| W4 | Ocean currents | Generated maps only. `render --currents` draws the currents climate model 2 applies: cold off west coasts and warm off east coasts at 15 to 35 degrees, warm off west coasts poleward of 30 degrees | These are rules by coast and latitude, not a circulation model with gyres. Azgaar 1.163 has one to learn from (RESEARCH.md, Azgaar 1.163). Needs W1 |
| W5 | Tectonics | Generated maps only. `gen tectonic --parent WORLD` draws plates, boundaries, subduction teeth, arc volcanoes and plate motion, because the generator knows the plates it started from | Nothing proposes plates for a coastline and mountains drawn by someone else. See the open question below |
| W6 | Topography | Generated maps only (plates, uplift, erosion, rivers, lakes). On an import, `inspect` reads a supplied heightmap and `trace --class relief` outlines relief colours | Nothing infers heights from a flat drawn map (coast, mountain marks, rivers) |
| W7 | How civilisation would lay out: where towns, roads and borders would fall given the land | Generated maps only. Settlements ranked by site, least-cost roads, `gen realms --parent`, `travel` times, `path` routes | Needs W1 |

Open question on W5, asked in the thread and not answered by the time it was read. "Lay out tectonics on my map" could mean any of four things:

1. Draw today's plate boundaries by hand, with the tool keeping the drawing tidy.
2. Have the tool fit plausible present-day boundaries to the land as drawn.
3. Run the plates forward in time.
4. Work backward to a history that could have produced the map.

Pick one before building. Option 2 is the closest to what `gen tectonic` already draws.

## Drawing help

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W8 | An accessible way to give a map texture: hills, mountains and trees. These take long practice to draw by hand, so many maps stay flat colour | Partly. `render --style fantasy` and `limned` draw peaks, hills, forests and shore ripples from a recipe, with no third-party art | The symbols cannot be laid over an imported map. That needs W1, or a lighter path: land, relief and forest outlines from `trace` as the only input |

## Projections

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W9 | Convert a map picture from one projection to another, in either direction, without the output degrading. The named pair is equidistant conic and equirectangular. A free converter people use now was called too lossy for more than tracing over. A related use: recentre a projection on a chosen continent | No. `project` converts one point at a time in six projections (Web Mercator, equirectangular, Mollweide, Lambert azimuthal equal-area, Robinson, Equal Earth) with `--lon0` and `--lat0` | No equidistant conic. No command reprojects a whole picture or a whole vector file. [formats-and-tools.md](../../references/formats-and-tools.md) points to GDAL for warps. Resampling always costs something, so the bar would be a measured round-trip error and an output sized so no source pixel is thrown away. Vector layers can move between projections exactly |

## Hex maps

| # | Request | Today (1.5.0) | Gap |
|---|---|---|---|
| W10 | Lay a hex grid over an existing map | No. `gen hexcrawl` grows its own terrain. `gen battle --grid hex` and `gen sector` draw hexes on maps they generate. `render --grid` is a letter-number index grid, not hexes | A hex overlay with numbered hexes and a stated scale on any picture or recipe |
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
