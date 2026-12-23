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
- Pictures: blind pairs, then the owner's page again.

### What it will not do

- Find the past of the Earth from its coasts alone. Only South America comes right without hints, and the documents say so.
- Complete the lands of a region map beyond its frame. That is the next step of this row.

### To ship 1.44.0

State on 2026-12-22. The last full suite passed (797 run, 2 skipped), but BEFORE two late changes: the middle of the old view (`cap` in `scripts/mpw_pangaea.py`) and `;` between several pairs in one `--beside` or `--cut` (`said` in `scripts/mpw_back.py`). Only their own tests ran since.

1. Run the full suite (`ai-docs/tools/suite.py`) and put its count in place of `RUNS` in the heading of T-20261222-32 in TESTS.md. The 52 older folders gave the same bytes before the late changes; run them once more.
2. Texts not written yet:
   - `--help`, references/geologic-maps.md and references/cli-generate.md: several pairs in one text with `;`; a `--cut` line through a strait frees an island of 150,000 km2 or more.
   - references/geologic-maps.md, "Islands" under the whole globe: islands in the way are left out of the old map and drawn without colour on the globe of today. It says "not there yet" now.
   - The same page: the lands of an invented planet have no common past, so their coasts meet mostly at points. The coast near a pole is drawn smoother, and the invented relief there has no finer detail to the east than to the south.
   - CHANGELOG C-20261222-32: the same four things.
3. Wiki: Geologic-Maps (Put the lands back together), Gallery-Your-Own-Maps-Back, Commands, Proof-Bars, Recipe-Format, Import-Maps, Versions, picture counts. The Earth takes the place of the Atlantic, also in the README tiles and on the tile of Gallery-Your-Own-Maps. Draw it again first, since the middle of the view changed.
4. Second example: an invented planet without ice caps. Import its texture with `--land-colour "#7d7d46" --tol 110 --min-px 300 --lat-top 90 --lat-bottom -90` (ice then counts as sea). This was being tried on seeds 1 to 24 and no picture has been looked at yet.
5. Pull request, `gh pr checks --watch`, squash-merge, tag, release, remove the worktree.
6. Then region maps: complete the lands beyond the frame (same cell size, frame wider by up to 35 to 40 percent where land touches it, the invented part paler inside a dashed frame, an option for the old behaviour, a new version key so that `back-1` folders keep their bytes). On flat maps `plates.svg` also leaves far islands out of the map of today; mend it with the same key.
7. Then close the question `looks-right` of the set `mapwright-past-1` and ask again with the Earth, a planet and a region map.

The Earth of the example (names: [w14-earth-names.geojson](../notes/w14-earth-names.geojson); coasts: `fetch` of ne_110m_land.geojson):

```sh
python scripts/mpw.py import ne/ne_110m_land.geojson names.geojson --title "The Earth" --cells 40000 --out earth
python scripts/mpw.py gen drift --back --parent earth --out pangaea --myr 200 --cut "684.7,181.9 687.5,172.2 694.4,158.3 705.6,154.2 722.2,166.7 744.4,173.6 761.1,172.8 761.1,183.3 755.6,191.7; 600,148.6 611.1,144.4 625,151.4 638.9,163.9 643,168" --beside "Agadir+Halifax; Dakar+Hatteras; North Cape+Danmarkshavn; Bergen+Tasiilaq; Douala+Recife; Maputo+Neumayer; Nacala+Syowa; Albany+Casey; Colombo+Molodyozhnaya; Chittagong+Mirny"
```

The scripts that measured all this lie outside the repository in `mapwright-w14-scratch`, beside the worktree. They still name the temporary folder they ran in, so change the paths first.
