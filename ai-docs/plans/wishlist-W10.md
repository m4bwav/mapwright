# W10 scope: a numbered hex grid over any map

Problem: `gen hexcrawl` makes its own land. Someone with a finished map had no way to lay hexes of a known size over it.

## Shape

- `render MAP -o OUT --hexes 10km`, where MAP is a picture or a world, region or city folder. The size is the distance between the middles of two neighbouring hexes, in km, mi, m or px.
- Numbers are those of `gen hexcrawl`: column then row, four digits, 0101 at the top left, flat-topped, odd columns lower. `--hex-point` turns the hexes on their points.
- On a picture the scale comes from `--km` (real width), a world file or `--gcp`. Without any of these only `px` works, and the grid says nothing about distance.
- `--hex-table FILE.csv` lists every hex: its middle, and on a world its land, height and places.
- It joins with `--mountains`, `--hills`, `--forest` and `--layer`.

## Bars

- Every point of the map belongs to one hex, and its number read back from the drawing is the number of that hex.
- Neighbouring middles lie the stated size apart: exact on a flat scale, and within 0.5 percent by geodesic at the middle latitude of a map in degrees.
- A map rendered without `--hexes` does not change.

## Limits

- On a map in degrees the scale is true at its middle latitude only. The command says how far off the edges are.
- Dungeon and battle maps have their own grid, so they are refused.
