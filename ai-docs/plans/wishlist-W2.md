# W2 scope: edit a world and rerun what depends on it

Problem: a world could only be made from a seed or an import. To move one coast, raise one range or turn one river, you had to draw the map again elsewhere and import it, and every town and name came out new.

## Shape

- `edit WORLD ACTION POINTS --out NEW` (or `--in-place`). Actions: `raise`, `lower`, `land`, `sea`, `coast`, `river`, and `undo`, `list`.
- Works on generated and imported worlds. Regions are zoomed from their world: edit the world, zoom again.

## How it is stored

- The recipe gets a list, `edits`. The world is made again from its first recipe, the list is played over its ground, and water, climate, towns, roads and names run once.
- So the same recipe gives the same bytes, undo is exact, and a recipe without the key is as before.

## What stays

- Heights outside the reach. Hollows an edit makes are filled, unless `--lakes`.
- Rivers hold their beds while the bed runs downhill. A river that ended at a coast gets a bed across new land.
- Towns keep place, rank and name unless they are under water. New towns come only on new land.
- Names: a feature keeps its name while part of it is left.

## Bars

- An empty list gives every file back byte for byte.
- `check` passes after each edit, with one more bar: no change outside the reach. Water turns only beside changed ground, temperature changes only on changed ground or in rows whose sea changed, rain only in rows with changed ground or water, and no town moves.
- Undoing all edits gives the first files back.

## Limits

- Erosion does not run again: a raised range is a smooth ridge with some roughness.
- A river cannot be led uphill. The command says so and writes nothing.
- An edit smaller than a cell does nothing.
