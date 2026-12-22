# W13 scope: plates run forward in time

Shipped in 1.41.0 (2026-12-22). Measurements: [TESTS.md](../../TESTS.md) T-20261222-29. Method and sources for readers: [geologic-maps.md](../../references/geologic-maps.md).

Problem: mapwright's plates are a still picture, so a world's ranges and seas have no past, and nobody can see what a map's plates would do next.

## Shape

- `gen drift --seed N --out NEW [--myr 50]`: a new world whose land was made by its plates moving.
- `gen drift --parent DIR --out NEW [--myr 50]`: the same from a map. DIR is a world, or a plate map from `gen tectonic` (fitted or drawn by hand).
- NEW is an ordinary world folder, so `check`, `render`, `zoom`, `edit`, `gen realms`, `path` and `export` run on it. It also holds `drift.json` (the run), `plates.svg` (the plates at the end, sea floor by age), `history.svg` (a strip of the stages) and `history.txt` (the story).
- The command prints what happened: which continents met and when, where sea floor went under, which seas opened, and why each named range stands.

## Method

1. The crust lies on the cells of the world. A plate moves as a rigid block by whole cells, so land keeps its shape and nothing blurs.
2. Every cell holds a thickness of continental crust, and sea floor has an age. Height follows from both: crust floats (Airy), and sea floor sinks as it ages (Parsons and Sclater 1977).
3. Where plates part, new sea floor of age 0 fills the gap. Where sea floor meets another plate it goes under, and an arc of volcanoes adds crust behind the trench.
4. Where continents meet, half of the crust that overlaps sinks for good and half is stacked up beside the front. The first version stacked all of it, which made plateaus over whole continents (mean land up to 1,711 m). About half is also what is missing between India and Asia (Ingalls and others 2016). Above 70 km of thickness the belt grows wider, not higher. The two plates slow down and join.
5. High ground wears down over time.
6. The last stage gets noise, valleys, rivers, climate and towns from the code that builds every world.

## Bars

All met on 2026-12-22.

- `check`: the crust balances at every step (start, added by arcs, come in, worn off, moved off the map); land that met nothing has kept its shape; sea floor is younger beside a parting boundary than away from it; the run made again gives the same files.
- A run of 0 million years gives back the land and sea of the map it came from.
- Half the time step, and half the cell size, change the share of land by less than 2 points and the mean height of the land by less than 10 percent. Measured: 1.1 points and 6.7 percent at most.
- Over 20 seeds the high ground lies nearer to where plates closed than land in general does. Measured: on 19 of 20, 689 km against 1,134 km.

## What was learned on the way

- Whole cells and rigid plates keep the land sharp. No resampling, no blur.
- Plates fitted to a drawn map need a least size here (6 percent of the map). Smaller ones slide out from under a range and leave round holes in the land.
- Land that comes in over the frame needs a coast that wanders and must be smoothed along the edge, or it comes in as straight bars and streaks.
- The story was the hardest part: which event a range is credited to (LEARNINGS L-079), and saying little. It lists the six largest of each kind and every one that a range speaks of.

## Not built

- Hotspot island chains, an animation of the run, plates that turn, plates that break up by themselves.

## Limits

- A rule of thumb, not a simulation of the Earth. The land changes, so a finished map comes out as another map.
- The map is flat and has an edge. What drifts over the edge is gone, and what comes in is sea.
- Plates shift and do not turn. They keep their motion until continents collide. No plate breaks up by itself: draw the break with `serve WORLD --plates`.
- It is meant for maps of a continent or more.

## Sources

- Moving plates as rigid grids: Viitanen 2012. Uplift by distance and speed, 2 million years per step: Cortial, Peytavie, Galin and Guérin 2019, constants checked in the paper's appendix. No code taken from either.
- Depth by age: Parsons and Sclater 1977. Crust that floats: Airy. Speeds: Zahirovic and others 2015, a median of about 4 cm a year. Slowing after a collision: Copley, Avouac and Royer 2010, 15 to 4 cm a year in 15 million years.
