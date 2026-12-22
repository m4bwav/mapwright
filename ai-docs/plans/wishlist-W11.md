# W11 scope: a detailed map inside one hex

Problem: a hex of a large map could not be opened into a finer hex map that keeps its terrain and fits the hexes beside it.

## Shape

- `gen hexcrawl --parent DIR --hex CCRR --ratio N --out CHILD`. DIR is a hexcrawl, or a world or region with `--hex-size` (the grid of `render --hexes`).
- One lattice of small hexes covers the whole parent map: N times a large hex's middle is a small hex's middle. A small hex lies inside a large one, or has its middle on a side. Each has one owner: the first large hex it touches, on slanted axes.
- The owner's rule alone sets a small hex's land. It reads the owner and its six neighbours, so a child map works out its neighbours' hexes without their maps.
- `parent.json` in the child keeps what was read, so `check` rebuilds the folder without the parent.

## Bars

- A large hex owns N squared small ones, for N from 2 to 12.
- Two child maps made apart agree on every hex they share.
- Hexcrawl parent: its terrain keeps 0.80 of the hexes, to the nearest whole hex. World parent: each land share within 0.9 / sqrt(count) + 0.04 of the world's cells.

## Limits

- On a hexcrawl the finer layout is invented. On a world it is no finer than the world's cells.
- Child maps of the same hex at different ratios do not nest.
