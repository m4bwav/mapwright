# W12: plate boundaries drawn by hand

Lines sketched on a map become closed plates with motions, trenches and volcanoes, and motions that do not go together are flagged. Shipped in 1.40.0.

## Shape

- `gen tectonic --parent WORLD --boundary "KIND:X,Y X,Y ..."` (repeatable) or `--lines FILE.geojson`. KIND is closing, parting or sliding, or left out.
- `serve WORLD --plates --out NEW`: the same on a page (`scripts/mpw_sketch.py`, `scripts/data/plates.html`). Each change writes NEW again and keeps the lines in `NEW-lines.geojson`.
- The recipe stores `lines`. A folder without that key is drawn as before.

## Method (`scripts/mpw_bounds.py`)

1. Ends: joined within 60 units, else carried straight on to a line or the edge. A tail that ran over another line is left loose.
2. Plates: two neighbouring cells part when a line passes between their middles, then flood fill. So no closed line can leak.
3. Motion: nudges from the least squares answer and from random motions, scored by the length of line that gets its kind. Least squares alone was measured and falls well behind.
4. Kinds, what goes under and volcanoes come from the same code as the fit (`mpw_plates.finish`).

## Bars

- `check`: every boundary lies on a drawn line; a line that is not the kind asked for carries a reason; sea floor is what goes under.
- Lines with gaps of 15 units give the right plates on twelve worlds. Met (TESTS.md T-20261222-28). With 30 it is 11 of 12.
- The search is within 5 points of 1,500 random sets of motions. Met: 3 at worst.

## Not done

- Plates that turn about a pole. That would suit more wishes, since a turning plate can close at one end and part at the other.
- Dragging a point of a drawn line; a line is removed and drawn again.
- Saying by hand which side goes under.
