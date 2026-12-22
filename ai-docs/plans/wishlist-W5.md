# W5 scope: plates fitted to the land of an imported map

Problem: `gen tectonic` draws the plates a generated world grew from. An imported map has none, so the plates came from the seed and had nothing to do with its mountains and coasts.

## Shape

- `gen tectonic --parent WORLD` on an imported map fits plates to the land. `--fit` does the same on a generated world, `--no-fit` keeps the seed's plates, `--plates N` sets how many.
- The recipe stores `fit`. A folder without that key is drawn as before.

## Method

1. Evidence: each cell gets a score for lying on a plate boundary. Mountain belts, trenches off a mountainous coast and off curved island chains, and the middle line of open seas score high.
2. Plates: a watershed over the evidence, then plates with weak boundaries between them are merged, then the edges are smoothed.
3. Motion: one velocity for each plate, by least squares, so that boundaries at mountains close and boundaries in mid-sea open.
4. Kind: closing, opening or sliding is read from the motion, never set by hand. So no plate moves in two ways at once. Sea floor goes under land; two continents collide.
5. Volcanoes stand inland of a trench.

## Bars

- `check`: sea floor is what goes under, volcanoes lie by a trench, and the high ground lies nearer to closing boundaries than land in general does.
- Against the truth: a generated world has plates the fit never sees. The fitted closing boundaries must match them better than the plates of other seeds do.

## Limits

- Many sets of plates explain the same land. This draws one.
- The map is taken as flat. Plates do not turn; each only shifts.
- Without heights or marked mountains there is little to go on, and the match is near chance.
- It shows today's plates only. No history, and the land does not change.
