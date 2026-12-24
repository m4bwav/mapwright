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

## Second pass: whole continents

Problem: the first version laid together what lies inside the frame of the map. A continent that ran off the map came back as a corner of itself, so the old land looked cut out with scissors. A map of the past shows whole continents merged.

### Shape

- Same command. A map of the whole globe (360 degrees wide, at least 120 high) is worked on the ball; a map of a region stays as it was, and the story says how many lands end at its edge.
- `--beside "A+B"` names two places that lay side by side, `--cut "X,Y X,Y ..."` a line along which a land comes apart. Both on either kind of map.
- `import` brings a whole world in as 360 by 180 degrees without a box, and measures its invented relief on the ground.

### Method

1. Cells of one size on the globe (rows of latitude, each with as many cells as its length asks for), so that polar lands count for what they are.
2. A motion is a rotation about a pole. The best rotation for a group of lands is found by least squares (Davenport's way).
3. The main line of a coast is compared, without bays and straits under 200 km and horns under 400 km. The surest pairs are laid together first, and groups that settle are joined with others.
4. The oldest map gets its own middle meridian, where the edge cuts the least land. Views from above and as ovals keep areas true.

### Bars

- `check`, the same four bars measured on the ball: a cell lies at most 0.48 cells from where the recorded turn of its land puts it, all lands together keep their size within 1.5 percent or 1,200 over the number of land cells; land over land at most 5 percent; at least 90 percent of the land in one piece, the edge of the map aside; the last stage is the map of today and the run gives the same bytes.
- Globes with a known past, 16 of them never looked at while the method was made: at least nine tenths of the ground lies right. Measured 97 percent on those 16 and 97 on all 48.
- The Earth with what people know (pairs of places): on average the ground lies within 1,000 km of its published place 200 million years ago. Measured 429 km, against 2,976 if nothing had moved.
- Pictures: blind pairs, then the owner's page again (`mapwright-past-2`, 2026-12-23: whole continents, leave it as it is).

### What it will not do

- Find the past of the Earth from its coasts alone. Only South America comes right without hints, and the documents say so.
- Complete the lands of a region map beyond its frame. That is the next step of this row.

### Shipped in 1.44.0

The numbers are in TESTS T-20261222-32, the reasons in LEARNINGS L-088 to L-092.

The Earth of the example (names: [w14-earth-names.geojson](../notes/w14-earth-names.geojson); coasts: `fetch` of ne_110m_land.geojson):

```sh
python scripts/mpw.py import ne/ne_110m_land.geojson names.geojson --title "The Earth" --cells 40000 --out earth
python scripts/mpw.py gen drift --back --parent earth --out pangaea --myr 200 --cut "684.7,181.9 687.5,172.2 694.4,158.3 705.6,154.2 722.2,166.7 744.4,173.6 761.1,172.8 761.1,183.3 755.6,191.7; 600,148.6 611.1,144.4 625,151.4 638.9,163.9 643,168" --beside "Agadir+Halifax; Dakar+Hatteras; North Cape+Danmarkshavn; Bergen+Tasiilaq; Douala+Recife; Maputo+Neumayer; Nacala+Syowa; Albany+Casey; Colombo+Molodyozhnaya; Chittagong+Mirny"
```

The planet of the example has no ice in its outline because only the colour of the land is read:

```sh
python scripts/mpw.py gen planet --seed 14 --kind ocean --out globe
python scripts/mpw.py import globe/texture.png --lat-top 90 --lat-bottom -90 --land-colour "#877d28" --tol 97 --min-px 300 --title "The Ocean World" --out ocean
python scripts/mpw.py gen drift --back --parent ocean --out first
```

## Third pass: lands that run off a region map

Problem: a map of a region shows a part of its continents. Laid together they were sections with ruler-straight edges, where a map of the past shows whole continents merged. What lies beyond the frame is not known, so it has to be made up, and the picture must say which part that is.

### Shape

- Same command, nothing to ask for. When a land runs off a map of a region, the old map shows it in full, and so does the map of today beside it. `--no-beyond` leaves the lands at the frame. Another `--seed` completes them another way.
- What is made up is drawn paler, with a dashed line where the frame of the map runs. The story says which lands run off and how much of the land is made up.
- A map whose lands all end inside its frame runs as before. Folders of the first two versions (`back-1`, `back-2`) keep their bytes; new ones of a region are `back-3`.

### Method

1. The fit comes first and sees the real coasts only. The first plan was to enlarge the map before the fit, but then coasts that somebody made up would decide where the lands lay.
2. The merged continent is completed, not each land for itself. How far a place lies inside the coast (less than 0 at sea) is known up to the frame. Beyond it the number is carried on from the places at the rim, each weighted by the inverse square of its distance and followed along its slope close by (Shepard 1968). Along a straight rim these weights are the kernel of Poisson's integral, so a land that is cut along a line closes in about a half circle.
3. The number falls the further out, sooner in one place than in another. No land reaches the edge of the wider map or a pole. Then one outer coast is drawn around all lands: gulfs narrower than 0.28 of the longer side are closed where a land that the frame cuts can fill them, which it cannot where the map of today shows sea beside it.
4. A crack between two lands is no coast: it goes on between what was made up on either side, with the gap that the fit leaves. The sea that lies beside a land today says only that this land ends there. In the old continent it is left open near the place where the frame cuts another land (within 0.18 of the longer side), so that land goes on along its neighbour's real coast and no gulf opens between them. Only the coasts that the frame cuts pull ground to a land.
5. Every place that was made up goes to the land whose rim pulls it most and whose frame does not show it. It is carried back to today with that land. That gives a wider map of today, with cells of the same size, and all that follows (ways, stages, pictures, bars) runs on it.
6. Ground: the heights at the frame go on and come down to the coast, with hills of their own. A range that the frame cuts goes on for about 600 km.
7. An island that no land takes along is left out of the old map, as on the globe, and drawn without a colour today.
8. Noise moves the outer coast by a set distance, with bends of all lengths in one spectrum: the longest 0.3 of the longer side, each next one half as long and 0.6 times as strong, down to 2.5 cells. The factor follows the map: how far its own coasts wander near the place where they meet the frame. A bend sets in the more slowly the longer it is, so the coast leaves the frame in the direction it had. Two ways before this one lost to a calmer picture in blind pairs (10 and 9 of 13). Noise on the number itself made gulfs, hooks and ponds wherever that number was flat, and a separate band of short teeth made knobs all of one size.
   The coast is drawn where the ground crosses the sea level between two cells. Beside a made-up coast the heights therefore follow the distance to it (40 m for each cell). Before, they jumped from high to deep and the coast ran along the cells in steps. The measure that shows this is taken from the finished picture: how far the drawn coast lies from its own average line.
   An arm thinner than 0.1 of the longer side ends early, and no island is made up.
9. A strip of sea along the frame is no coast. A picture with a border has one, and so has the `heights.png` of `gen region`, whose raster leaves the pixels outside the mesh as sea. Three measures together tell a strip from lands that end near the frame: land begins one or more cells behind the frame on more than 12 percent of the rim, on more of it than at the frame itself, and not much of it begins again right behind.

### Bars

- `check`, one more bar: inside its frame the wider map is the map of today. Of the cells that touch neither a coast nor the frame, 99.9 percent are land or sea as before. Right maps give 100.00; a map that lies two cells off gives 99.85 at most, one cell off 99.77 to 99.97.
- The other four bars hold on the wider map, so land over land stays within 5 percent at every stage with the made-up parts too.
- Pictures: blind pairs against the lands cut at the frame (13 of 13 for the completed ones), then the owner's page (`mapwright-past-2`, 2026-12-23: believable, complete the lands this way). The look of the coasts went through four more rounds against the first completed version: 3, 4 and 7 of 13 for the ways that were dropped or mended, 9 of 13 for the one that ships.

### What it will not do

- Say what is really there. Measured on maps cut out of worlds that are known in full (TESTS T-20261223-1).
- Join lands beyond the frame that the map shows apart, or invent new ones there.
