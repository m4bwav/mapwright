# W14 scope: back to a supercontinent

Problem: a finished map does not say where its continents came from, and a mapmaker who wants to know has to cut the lands out and push them together by hand.

## Shape

- `gen drift --back --parent MAP --out PAST [--myr N | --speed 4] [--guess 1-5]`. MAP is any world, generated or imported, or a plate map of one (`gen tectonic`), whose plates then say what the pieces are.
- PAST is an ordinary world folder with the supercontinent as its land, so `check`, `render`, `zoom` and `edit` run on it. The map itself is not changed.
- It also holds `history.svg` (six stages from the supercontinent to today), `plates.svg` (the supercontinent with the coasts and names of today on it), `history.txt` (what broke from what and when, which coasts fit each other and how well, where each land lay) and `drift.json` (the motions).

## Method

1. Pieces. Every land is a piece. Two lands that only hang together by a narrow neck are two pieces. Small islands ride with the land beside them; islands far out at sea are taken as younger.
2. Fit. Each piece may shift and turn. Coasts that face each other across a sea are laid against each other, so that as much coast as possible touches with small gaps and small overlaps. Fitting by computer goes back to Bullard, Everett and Smith 1965, who fitted the edge of the shelf and not the coast. Coasts with mountains behind them count less: those faced the outer ocean.
3. Order. The narrowest sea opened last. Its age is its width over the speed of the plates.
4. Way. Between then and now every piece moves evenly, shift and turn together.
5. Ground. The land keeps the heights of today. The seams between the pieces are low land, since the shelf there is crust that was stretched later.

## Bars

- `check`: every piece keeps its shape and size (on average a cell lies at most 0.48 cells from where one motion of its land puts it); land lies on land by at most 5 percent at every stage; at least 90 percent of the land of the pieces is one landmass; the last stage is the map of today; the run made again gives the same files.
- A known past: worlds of `gen drift` whose history is hidden from the tool. Lands that tore apart come back to within 300 km of where they were for at least three pairs in four. Measured: 80 of 114, or 70 percent, where a straight push gives 22. The bar was not reached and the method was not tuned to it (TESTS T-20261222-30).
- The Earth: South America comes back to within 300 km of the published fit (44.0 N, 30.6 W, 57 degrees, table 1 of the 1965 paper), on average over its coast.
- Other guesses (`--guess`): each has a pair of neighbours that lies clearly otherwise, by 0.6 of the width of the smaller land or 40 degrees.
- Judged by eye: blind pairs against a placement without the fit (16 of 16 for the fit), then an askwright page (`mapwright-past-1`).

## What it will not do

- Find the true past of a made-up map. There is none; where its coasts were drawn freely they fit by chance.
- Take ranges down or part lands that met since. A range stays on its land.
- Look further back than one supercontinent.
