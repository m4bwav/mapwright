# Tests: mapwright

Companions: [RESEARCH.md](RESEARCH.md), [CHANGELOG.md](CHANGELOG.md), [LEARNINGS.md](LEARNINGS.md).

Test runs for [skills/mapwright/SKILL.md](skills/mapwright/SKILL.md) and `scripts/mpw.py`. Unit tests live in `tests/`, skill cases in `evals/evals.json` (run log below). A test passes on evidence, never on a transcript's claim.

Entry shape: `### T-YYYYMMDD-n · date · harness · env · passed/total`, then one line per notable result, then `led to:`. Newest first.

## Runs

Older runs: [TESTS-ARCHIVE.md](TESTS-ARCHIVE.md).

### T-20270101-1 · 2027-01-01 · label size in print against the PDF · Windows
- World, dungeon, city, battle, sector, planet and system maps, one seed each, on A5, A4 landscape with bleed, and A4 `--fit cover`: 21 files read back with PyMuPDF. The smallest size on the page agreed within 0.01 pt in 19 of 21; in the other two `cover` cuts the smallest names off, and the command says a size smaller than what is left.

### T-20261223-1 · 2026-12-23 · unittest (tests/), one process per file, and lands completed beyond the frame · Windows · 827 run, 825 passed, 2 skipped
- Maps with a known surrounding: 48 windows, each cut out of another world of `gen drift --seed` and imported alone (16,000 cells). In 47 of them the frame cuts lands that move. All bars pass. Made up: 10 to 65 percent of all land. Land over land: 1.6 percent at most.
- What is made up against what is there, beyond the frame. The first way took the sea of today beside a land for known sea in the old continent as well. The way that ships leaves it open where the frame cuts another land close by, and draws one outer coast around all lands:

| Windows | way | made-up over real area, quartiles | all together | of what is made up, on land | of the land there, made up |
|---|---|---|---|---|---|
| 1 to 24 | first | 0.44 0.88 1.07 | 0.81 | 67% | 52% |
| 1 to 24 | as shipped | 0.61 1.13 1.55 | 1.07 | 60% | 61% |
| 25 to 48 | first | 0.42 0.63 0.95 | 0.65 | 73% | 46% |
| 25 to 48 | as shipped | 0.52 0.98 1.37 | 0.94 | 64% | 58% |
| all | as shipped | 0.58 1.00 1.42 | 0.99 | 62% | 59% |

- How far a drawn coast lies from its own average line, in cells, read off the finished folders 25 to 48 (a quarter, half, three quarters and nine tenths of all places lie nearer). The third way matched real coasts in the average of a number counted on the cells and still looked ragged; this measure shows why:

| Coast | averaged over 3 cells | over 6 cells | over 12 cells |
|---|---|---|---|
| real, on the maps | 0.06 0.12 0.21 0.31 | 0.13 0.24 0.40 0.57 | 0.26 0.47 0.78 1.16 |
| made up, as shipped | 0.05 0.11 0.19 0.28 | 0.12 0.23 0.39 0.56 | 0.27 0.50 0.83 1.17 |
| made up, first way | 0.08 0.15 0.26 0.37 | 0.15 0.28 0.45 0.63 | 0.26 0.44 0.70 1.00 |
| made up, third way | 0.09 0.17 0.28 0.39 | 0.19 0.34 0.53 0.73 | 0.35 0.61 0.97 1.33 |

- On 1 to 24, which had no part in choosing the settings: real 0.13, 0.25 and 0.49 in the middle, made up 0.10, 0.23 and 0.50.
- By eye, blind: 13 old continents (12 windows and the Atlantic) in pairs, no names, sides by lot, a fresh judge for each round. The lands completed against the lands cut at the frame: 13 of 13 for the completed ones.
- The look of the made-up coasts, each way against the first completed version, same pairs of sides: rougher in every place 3 of 13; as ragged as the coasts near by, by the average on the cells, 4 of 13; one spectrum of bends with heights that follow the distance to the coast 7 of 13; long bends that set in slowly, the direction read off a longer stretch and wider straits, as shipped, 9 of 13, three of them with high certainty. Each round showed the Atlantic and 12 of the windows 25 to 48, so a window came back after two rounds, with other coasts beyond the frame.
- What the last judge still faulted in the pictures it chose: round plain ends, open bays between two lands, and less relief in the made-up parts than beside them.
- How far a land goes on along its neighbour's coast, on all 48, overlap of made-up and real land: not at all 0.38, 0.10 of the longer side 0.40, 0.16 and more 0.40 to 0.41. Set to 0.18; from 0.2 on long strips grow.
- Hard cases, 14: land on every side, three lands off, near a pole, far south, a long narrow strip, 30,000 cells, whole worlds of which a corner is cut or nothing. All pass; 66 to 70 percent is made up where land leaves the map on every side.
- The fifth bar, land or sea as before on cells off the coasts and the frame, on 8 maps: right ones 100.00 percent; shifted by one cell 99.77 to 99.97, by two 98.32 to 99.02, by three 96.15 to 97.64, stretched by two 99.11 to 99.85, mirrored 53 to 74. The limit is 99.9. All 48 windows give 99.99 or more. A first form of the bar counted all cells and gave 96.9 on a right map of 2,600 cells, since coasts move by a part of a cell.
- The strip of sea along the frame. Land that begins one or two cells behind the frame, as a share of the rim: natural maps 7.5 percent at most (134 maps at 16,000 and 60,000 cells), regions of `gen region` through `heights.png` 15.6 to 48 (33 maps). The rule finds all 33 and none of the 134. A strip of one or two cells put on 49 maps is found on 48 and 47 of them, and 93 to 100 percent of its ground is given back right. Round lands that nearly fill the sheet would pass the share too, but there 39 percent and more begins again right behind; behind a strip it is 30 at most.
- A pair given with `--beside` that cannot be right puts 6.8 percent of the land over other land, 8.4 with `--no-beyond`: the bar fails and says so in both.
- 52 folders of the first version (`back-1`) made again by the code of now: the same bytes, all of them.
- Time: 13 s for one map of 16,000 cells, 5 with `--no-beyond`; 19 to 25 s at the most cells a wider map may have, 60,000, with other runs beside it.

### T-20261222-32 · 2026-12-22 · unittest (tests/), one process per file, and lands put together again on the globe · Windows · 798 run, 796 passed, 2 skipped
- Globes with a known past: one land over 20 to 31 percent of the globe, torn along wavy lines into 4 to 6 parts that turned away from each other group by group, with some land sunk at every coast. 48 of them, on cells of one degree. Ground that lies right means within 600 km of its place beside the best land.

| Way | ground that lies right | globes right in every land | pairs that had touched, within 300 km | median |
|---|---|---|---|---|
| `gen drift --back` | 97% | 37 of 48 | 285 of 326 | 169 km |
| every land pushed straight to the others | 35% | 0 | 1 | 2,304 km |
| left where they are | 33% | 0 | 0 | 3,301 km |

- Globes 33 to 48 were made after the method was settled: 97 percent, 11 of 16 whole. The first version of the method had given 91 percent and 9 of 16 on globes 1 to 16, the main line of the coast 96 and 11, and 82 percent on globes 17 to 32 before the surest pairs went first.
- How much of a bay is filled and of a horn left out, on globes 1 to 32 (ground right, globes whole): 100 and 200 km 98 percent, 26; 50 and 150 km 98, 26; 150 and 300 km 93, 20; no main line at all 97, 25 with a wider tolerance. A gap of 120 or 180 km between the coasts instead of 150: 93 percent.
- The Earth, 110 m coasts of Natural Earth at 40,000 cells. How far the ground lies from its published place 200 million years ago (Seton and others 2012), all lands laid over it as well as they go:

| Run | mean over all land | South America beside Africa |
|---|---|---|
| nothing moved | 2,976 km | |
| coasts alone, first guess | 2,783 km | 519 km |
| eight pairs of places, two cuts | 1,043 km | 375 km |
| ten pairs, two cuts | 429 km | 450 km |

- The run with eight pairs looked right and was not: Antarctica, Australia and India were turned by 36 to 41 degrees, because one pair says where a land lay and not how it was turned. Its worth was higher than that of the published arrangement (122,978 against 119,148), so no better search would have found the right one. A second pair for Antarctica and one for India settle it.
- Blind pairs, 8 invented planets, the fit against a straight push in the same drawing, each in both orders by a fresh judge: the fit was chosen 16 of 16 times. Both judges said of all pictures that the coasts mostly meet at points and that the round ice caps, read as land, fit nothing. Lands made of noise have no common past.
- The ice of `gen planet` leaves a bright rim that reads as land. With the colour of the land alone (`--land-colour "#877d28" --tol 97`) 24 planets come in without it, with 3 to 8 lands each; planet 14 is the example of the wiki.
- Land over land counted twice as much: 94, 97 and 97 percent of the ground right and 34 globes whole, against 97, 98 and 97 and 37. Three times: 92, 91 and 97, and 31. It stays as it was.
- Madagascar cut free with a line through its strait and two pairs lies 244 km from its published place beside Africa, but India lies over it. Without pairs it goes to East Asia: a small coast fits in many places.
- The middle of the old view: the first search put one land inside out over the whole globe on planet 1. It now lies opposite the widest sea and is at most 100 km worse than the best of all middles on 12 random sets of lands.
- Bars on ten folders of whole globes (the Earth with and without hints, a second guess, a fitted plate map as parent, invented planets, small torn globes): all pass. Shape, in cells: right maps 0.40 to 0.47; lands pushed over the flat map instead of round the ball 0.58 to 3.17. Size: right ones off by at most 900 over the number of land cells, pushed ones by 3.1 to 5.4 percent.
- Too few cells hide a fault: lands drawn 3 percent too large fail from about 3,000 land cells on.
- 52 folders of the first version (`back-1`) made again by the code of now: the same bytes, all of them.
- 80 maps of a region from the first round: 32 have a land that ends at the edge of the map; over all 80 it is 16 percent of a map's lands.
- Depth of the sea in the middle of all its cells: generated worlds 4,250 to 6,050 m, imported heights 470 to 2,650, estimated ones and Azgaar's 17 to 500. The limit for "does not know its sea floor" is 1,000.
- A run forward for 200 million years from the old Earth passes its bars.
- Time: 10 to 20 s at 16,000 cells, 20 to 45 at 40,000.

### T-20261222-31 · 2026-12-22 · unittest (tests/), one process per file, and real files of three generators · Windows · 769 run, 767 passed, 2 skipped
- Four real saves of Azgaar's generator, from its own tests, about 10,000 grid cells each. Imported at 16,000 cells by 1.42.0 and by the code of now:

| Save | land and sea as in the save, before | now | lakes kept, before | now |
|---|---|---|---|---|
| 1.112.1 | 99.30% | 99.35% | 1 of 8 | 7 of 8 |
| 1.139.4 | 98.99% | 99.51% | 3 of 11, in part | 11 of 11 |
| 1.143.1 | 99.50% | 99.53% | 0 of 1 | 1 of 1 |
| 1.154.0 | 98.74% | 99.44% | 1 of 4 | 4 of 4 |

- The lake that is lost touches a pocket of sea one cell wide. Lake names kept: 7 of 8, 10 of 11 (two lakes grew together), none stated, 4 of 4.
- Rivers that carry their own name: 88.1 percent before, 98.8 now (419 of 424). River cells of the saves with a river within 1.5 cells: 99.6 to 100 percent, and back 92.6 to 100.
- The rule for the packed cells gives the exact number of cells on all four. The cell of a town is off by 0.00, 0.00, 0.05 and 0.41 grid spacings in the median, 1.56 at worst. Towns on land and in their own realm: 690 of 697, 775 of 785, 1,184 of 1,211, 505 of 529; the others lie within about a cell. All states are kept (20, 20, 105, 97).
- One world, four formats. The world of save 1.139.4, exported by 1.163.2, against the import of the save, cell by cell in the same frame:

| Format | land and sea | realms | biomes | heights, median and 9 in 10 | lakes, before | now |
|---|---|---|---|---|---|---|
| full JSON | 99.27% | 99.28% | 99.69% | 0.0 and 1.5 m | 10 of 11, 79 cells | 11 of 11, 115 cells |
| packed cells JSON | 99.27% | 99.28% | 99.69% | 0.0 and 1.5 m | 11 of 11 | 11 of 11 |
| cells and rivers as GeoJSON | 99.27% | 99.61% | 96.46% | 0.0 and 2.2 m | none; heights and biomes made up | 11 of 11 |

- A second world as full JSON (the "Matia" map of the wiki): 1 of 3 lakes and no lake name before, 3 of 3 with their names now.
- Watabou: villages 1107 (palisade none, well), 77 (river, bridge, palisade) and 2024 (coast, piers) of version 1.6.10, cities of 0.9.2 and of today. All bars pass, with 110 to 4,553 shapes in the folder. Before, the palisade was dropped without a word and no bridge stood where a road crosses the river.
- Pictures of maps gain too. Lake area of the source that is lake in the import, on the tinted example of the wiki: 12.8 percent before, 54.3 now; shaded 76.1 and 78.0; painted biomes 68.7 and 70.5.
- 65 folders written by 1.42.0 (every import, drift and past world of seven wiki pages) pass `check` with the code of now, same bytes included. Import times are the same: 7.5 s for a full JSON of 10 MB, 6.1 s for a save, 0.3 s for a village (medians of four, turn about with 1.42.0).
- A door in the player copy of an imported dungeon could turn by a quarter, so that its ends met no wall. Found by running `check` on the copy in the test.
- The tests were checked against the old rules: with `import-2` the low lake of the sample is lost and the main river takes the name of its short side stream; without the join the lake with a neck falls in two.
- led to: none

### T-20261222-30 · 2026-12-22 · unittest (tests/), one process per file, and lands put together again · Windows · 757 run, 755 passed, 2 skipped
- The Earth, flat maps with cells of 90, 110 and 130 km about three middles: South America comes to within 400 km of its published place beside Africa on 9 of 9 (266 to 391 km, 278 in the median). South America and Africa alone on cells of 200 km: 208 km, turned 30 degrees as published. The nearest any motion on that flat map gets is 213 km. From open coast data with the commands alone, 108 km cells: 236 km, turned 30 degrees, against 210 km at best.
- Worlds with a hidden past, `gen drift` seeds 1 to 48, 114 pairs of lands that tore apart. How far each pair is from where it lay:

| Way | within 300 km | median | over 1,000 km |
|---|---|---|---|
| `gen drift --back` | 80 (70%) | 143 km | 6 |
| every land pushed straight to the others | 25 (22%) | 731 km | not counted |
| left where they are | 3 (3%) | not counted | not counted |

- The bar of the scope note asked for three pairs in four. It stays at the 70 percent measured: a setting tuned to these 48 worlds would say nothing about others.
- By eye, blind: eight maps drawn by lot from 41 (drifted worlds 1, 2, 3, 12, 17 and 23, generated worlds 5 and 15), the fit against the straight push in the same drawing, no names, both orders, a fresh judge for each picture. 16 of 16 verdicts for the fit, 14 with high and 2 with medium confidence. On three more maps drawn the push had nothing to do, since the lands already lay within the gap.
- Bars: 41 of 42 worlds and imports made and passed, and the 42nd is refused with reason, since its lands lie together already. 14 of 14 plate maps pass. Land over land is at most 1.5 percent, with a plate map 3.5.
- The shape bar, average distance of a cell from where one motion of its land puts it, in cells. A limit on the worst cell had failed 5 right worlds of 24 at 2,500 cells:

| Map | 16,000 cells | 2,500 cells | 1,000 cells |
|---|---|---|---|
| right | 0.420 to 0.442 | 0.387 to 0.462 | up to 0.468 |
| largest land bent by 7 degrees | 0.492 and more | | |
| every land bent by 7 degrees | 0.618 and more | | |
| slanted by a tenth | 0.667 and more | | |

- Size of all lands together, percent: right maps -0.09 to 0.14 at 16,000 cells, -0.65 to 0.83 at 2,500 and -1.85 to 3.55 at 1,000; lands 3 percent too large give 2.97 to 3.12 and 2.74 to 3.86. The limit is 1.5, or 900 over the number of land cells when that is more.
- Small worlds, seeds 1 to 24 at 1,000, 1,600 and 2,500 cells: all pass the new bars. World 6 at 1,000 cells fails old bar 17, as the generated world it comes from does.
- Every other command on a past world (`names`, `edit` and its undo, `remake`, `gen region`, `gen tectonic`, `gen drift`, `path`, `travel`, `export`, `render`): works, or refuses with a reason where there are no towns.
- Folders of 1.41.0: seven of other kinds, and 25 runs forward of new worlds, imports and plate maps, checked by the released code and by the code of now. All give the same bytes.
- Time: 3 to 6 s at 16,000 cells, 11 s at 60,000. Another guess takes up to 10 s.
- led to: L-084, L-083, L-082, L-081

### T-20261222-29 · 2026-12-22 · unittest (tests/), one process per file, and worlds made by moving plates · Windows · 731 run, 729 passed, 2 skipped
- New worlds, seeds 1 to 24, 16,000 cells, 50 million years: every bar passes on all 24 (34 s on 12 processes). Land goes from 34 to 40 percent of the map to 27 to 32. The highest points stand at 4,560 to 6,938 m.
- Runs from maps, 12 generated worlds each as they are, as an imported heightmap, with plates fitted by `gen tectonic`, and run on a second time: every bar passes on all 48. Five cuts of worlds with land at up to 80 percent of the frame pass too.
- Does the answer hold? Share of land and mean height of the land:

| Changed | Worlds | Land, points: mean, largest | Mean height: mean, largest |
|---|---|---|---|
| half the time step | 12 | -0.16, 1.10 | -1.5%, 6.6% |
| four times the cells | 6 | -0.21, 0.55 | -0.4%, 6.7% |
| plates taken in another order | 12 | -0.32, 1.47 | -1.2%, 10.2% |

- High ground (1,500 m and up) lies nearer to a closing boundary than land in general on 19 of 20 worlds, 689 km against 1,134 km on average. World 9 is the exception: its ranges stand where plates have since become one.
- Heights over 20 worlds: a mean of 665 m (533 to 949), with 14.9 percent of the land above 1,000 m, 5.9 above 2,000 m and 2.4 above 3,000 m. After 100 million years 568 m, 12.2, 4.4 and 1.3 percent.
- Extremes on three worlds: 0.5, 5 and 80 million years, 300 at 1 cm a year, 15 cm a year for 20 million years, 400 cells, and the whole Earth from pole to pole. All finish, and the crust balances to 2 parts in 10 million or better.
- A run of 0 million years gives the coast of the parent back on every cell and its heights within a metre. Two faults showed up here: a small inland sea was silted up, and sea a few centimetres deep became land by rounding.
- The wind of the two climate bars, old against new, on 40 generated worlds: rain shadow 40 of 40 both ways, yearly range 37 against 38. No world went from pass to fail.
- Folders of 1.40.0 (worlds, imports, plate maps and edits of seeds 2, 7, 14 and 25) pass this `check`, and this version makes the same bytes.
- Time: 3.6 to 10 s for a run at 16,000 cells.
- led to: L-080, L-079, L-078

### T-20261222-28 · 2026-12-22 · unittest (tests/), one process per file, and drawn plate boundaries on twelve worlds · Windows · 708 run, 706 passed, 2 skipped
- Worlds 1, 2, 3, 5, 7, 9, 12, 14, 16, 20, 21 and 23. The boundaries of seven fitted plates were taken as drawn lines, both ends of every line longer than 2.6 gaps plus 20 units cut off by half to a whole gap, and every point moved by 2 units at random. Share of the cells in the right plate:

| Gap, units of 1000 | mean | worst | right number of plates |
|---|---|---|---|
| 0 | 99.2% | 98.9% | 12 of 12 |
| 15 | 99.1% | 98.7% | 12 of 12 |
| 30 | 98.1% | 87.5% | 11 of 12 |
| 45 | 97.2% | 85.3% | 9 of 12 |

- Before two fixes, a gap of 30 lost a plate on five of the twelve: an end near the map edge went to the end of its neighbour, and a short line that touched another at its start counted as done at its end.
- The plates each world grew from, drawn with their true kinds (22 to 26 lines): 98 percent of the length has the kind asked for on average, 96 at worst.
- Are the reports true? Four plates with kinds drawn at random, against 1,500 sets of motions tried at random. A least squares answer alone fell behind them on 10 of 12, by up to 32 points. The search that replaced it is at most 3 points behind (World 20: 86 against 89 percent) and up to 15 ahead. So a report says that no motion was found, not that none exists. A line round one plate is the exception: it cannot be one kind on every side.
- Old folders: the fit on worlds 2, 7 and 14 has the same bytes in 1.39.0 and here.
- 25 lines around 14 plates take 2.6 s, five lines half a second.
- The page was tried in Chrome: lines drawn, a folder opened again, plates fitted as a start. Changing the kind of a line there was not tried by hand. No console errors.
- led to: L-077

### T-20261222-27 · 2026-12-22 · unittest (tests/), one process per file, and the dots of towns on worlds drawn in four styles · Windows · 702 run, 700 passed, 2 skipped
- Generated worlds drawn at 1000 pixels, legend and title boxed. A find is right within 3 pixels of a town of the world. Villages without a dot on the map, or under a label, count as missed.

| Style | cities and towns | villages | finds right | kind right |
|---|---|---|---|---|
| topographic | 122 of 122 | 154 of 213 | 99% | 86% |
| ink | 70 of 70 | 97 of 128 | 95% | 89% |
| atlas | 122 of 122 | 118 of 213 | 93% | 85% |
| fantasy | 86 of 122 | 158 of 213 | 58% | 70% |

- The fantasy style draws cities as castles and covers the land in trees and hills, so a good part of its finds are symbols. The close-ups are there to throw those out.
- Smallest radius that is trusted without a name beside the dot: 1.9, 2.1 and 2.4 px compared. 2.4 has the most right finds (89 percent at the others in atlas, topographic and ink) and loses one village.
- World 7, topographic: 63 finds, 62 towns. Names read off the close-ups by eye, four villages added: 66 rows, every name and place as in the world drawn, six without a label on the map. The import passes `check`.
- The page was tried in Chrome: legend boxed, towns found, a name typed, Enter moved the map to the next town. No console errors.
- led to: none

### T-20261222-26 · 2026-12-22 · unittest (tests/), one process per file, and drawn hills on twelve worlds · Windows · 695 passed, 2 skipped
- Worlds 1, 2, 3, 5, 7, 9, 12, 14, 16, 20, 21 and 23 in the fantasy style at 1000 pixels. Hill arcs: 1,168 drawn, 742 found (64 percent), 93 percent of the finds stand on a drawn one. The rest touch another symbol, a road or a name.
- On 22 gallery pictures in other styles and six ink maps, none of which draws hills, none were found.
- The same twelve imported with `--outline` at 6000 cells, before and after. Rank correlation of the land heights with those of the world drawn, on the finished folder:

| Seed | 1 | 2 | 3 | 5 | 7 | 9 | 12 | 14 | 16 | 20 | 21 | 23 | mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mountains only | 0.68 | 0.39 | 0.59 | 0.68 | 0.59 | 0.57 | 0.60 | 0.64 | 0.50 | 0.73 | 0.70 | 0.70 | 0.61 |
| and hills | 0.81 | 0.53 | 0.70 | 0.78 | 0.74 | 0.65 | 0.74 | 0.67 | 0.67 | 0.79 | 0.79 | 0.78 | 0.72 |

- Mean error of the estimate 560 m before, 536 m after. Biomes agree on 31 and 32 percent of the land: no real change.
- Ten pairs of slopes were compared on the same worlds; from 400 to 800 on hills and 100 to 200 off them the mean correlation stays between 0.66 and 0.70, so the values are not delicate.
- Outline fix: world 7 had 64 percent land where 42 is right; now 96.2 percent of its cells are on the right side. All twelve: 96.2 to 99.3 percent.
- led to: none
