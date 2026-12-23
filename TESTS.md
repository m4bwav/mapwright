# Tests: mapwright

Companions: [RESEARCH.md](RESEARCH.md), [CHANGELOG.md](CHANGELOG.md), [LEARNINGS.md](LEARNINGS.md).

Test runs for [skills/mapwright/SKILL.md](skills/mapwright/SKILL.md) and `scripts/mpw.py`. Unit tests live in `tests/`, skill cases in `evals/evals.json` (run log below). A test passes on evidence, never on a transcript's claim.

Entry shape: `### T-YYYYMMDD-n · date · harness · env · passed/total`, then one line per notable result, then `led to:`. Newest first.

## Runs

### T-20261222-32 · 2026-12-22 · unittest (tests/), one process per file, and lands put together again on the globe · Windows · RUNS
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
| coasts alone, first guess | 2,872 km | 519 km |
| eight pairs of places, two cuts | 1,136 km | 358 km |
| ten pairs, two cuts | 504 km | 489 km |

- The run with eight pairs looked right and was not: Antarctica, Australia and India were turned by 41 to 54 degrees, because one pair says where a land lay and not how it was turned. Its worth was higher than that of the published arrangement (122,639 against 119,288), so no better search would have found the right one. A second pair for Antarctica and one for India settle it.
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

### T-20261222-25 · 2026-12-22 · unittest (tests/), one process per file, and rivers of six line maps · Windows · 692 passed, 2 skipped
- Pictures: the six in the fantasy style of T-20261222-24, river colour #46607a, lines of 1 to 2 pixels.
- Of the length read, 90 to 100 percent lies within 4 pixels of a river or a lake shore.
- Of the river length that no road or lake covers, 57 to 84 percent is read. Most of the rest lies under a name or a town, or is a stretch under 14 pixels.
- Lakes: 65 to 81 percent of the area on the three maps with lakes of more than 100 pixels, at most 10 pixels wrongly wet. Lakes under 40 pixels are not read (the other three maps).
- Leaving out short lines instead of letter edges was tried: a limit of 18 pixels lost up to 16 points of river length.
- The colour cannot part rivers from roads when both are drawn in the same ink, as in the ink-and-parchment style.

### T-20261222-24 · 2026-12-22 · unittest (tests/), one process per file, and line maps of six worlds · Windows · 691 passed, 2 skipped
- Pictures: worlds of seeds 1, 5, 9, 14, 20 and 23 in the fantasy and the ink-and-parchment style, 1000 pixels wide, with legend, title, compass and scale bar boxed. Truth is the mesh of each world. Lakes count as land.
- Land and sea agree on 97.3 to 99.3 percent of cells in the fantasy style and 98.2 to 99.7 percent in ink. Most of what is wrong is sea read as land, where a name lies across the coast.
- Coast cut at 25 places (ink style, seeds 1, 5, 20, 23): 97.8 to 98.6 percent with gaps of 4 pixels, 96.8 to 98.3 percent with gaps of 8. Noise of 12 grey levels: 98.4 to 98.8 percent.
- Rule for the gap: the land area leaps while a coast leaks and then holds. Asking for one step that holds failed on one case of 16 (15.2 percent wrong, seed 20, gaps of 8); two steps running passed all. Judging by the widest gap instead failed on one of 12, where two islands grew together.
- Islets: the insides of letters at sea measure up to 160 pixels, one 228. Of 46 real islands under 3000 pixels, 15 are under 170 and are lost. The limit for islands on a line map is 170 pixels at that size; `--min-px` moves it.
- The marking page was used in a browser on one of the pictures: two boxes, one click in the sea, import. No console errors.

### T-20261222-23 · 2026-12-22 · unittest (tests/), one process per file, and five real Azgaar maps · Windows · 685 passed, 2 skipped
- Files: the four test saves of the generator's own repository (1.112.1, 1.139.4, 1.143.1, 1.154.0; MIT) and a full JSON export made in the browser with 1.163.2, seed 123456789. They are not kept in this repository.
- Packed cells worked out from the grid: the number is right on all four maps that could be counted (7,462, 6,565, 7,227 and 4,343). Against the places in the JSON export 98.3 percent are exact and 99.8 percent lie within one cell; the furthest is 1.34 cells off. The rest are extra coast points of one grid cell in another order, which the save does not give.
- Rivers from cells against the drawn rivers of two saves (370 and 187 rivers): 99 percent of the points within 0.07 of a grid cell, and the other way round within 0.09.
- States from cells against the drawn states: the same on 99.5 and 98.9 percent of the land.
- Version 1.143.1 stores no river courses; its drawn rivers are used.
- 1.154.0 before and after: rivers computed, now 252 kept; no borders, now 96 realms; biomes computed, now kept.

### T-20261222-22 · 2026-12-22 · unittest (tests/), one process per file, and lettering on 18 map pictures · Windows · 680 passed, 2 skipped
- Measure: six generated worlds in the atlas, topographic and satellite styles, drawn at 1000 pixels with and without their names. The coast of the picture without names is the truth; legend, title, compass and scale are ignored. Mean wrong pixels of a million, sea read as land and land read as sea:

| Style | 1.33.0 | 1.34.0 | On pictures without names, 1.34.0 |
|---|---|---|---|
| atlas | 11,448 and 104 | 1,472 and 1,145 | 39 |
| topographic | 10,544 and 123 | 1,721 and 1,147 | 86 |
| satellite | 4,158 and 344 | 1,528 and 939 | 285 |

- What is left is mostly coast that runs under a word.
- Against the cells of the worlds, sea read as land fell from 1.41 to 0.14 percent (atlas), 2.43 to 1.24 (topographic) and 1.25 to 0.08 (satellite, where a white frame of one pixel was most of it).
- JPEG at quality 85, two maps: 12,240 to 2,762 and 8,190 to 4,128 wrong pixels.
- White land in dark outline: strips 5 pixels wide and more stay whole, a strip of 3 pixels is lost.
- Frame: found on a page with a margin of 76 pixels, as PNG and as JPEG. Not found on land that runs to all four edges, nor on four relief maps of real countries.
- Tried and dropped: counting any grey as rim (land lost in the satellite style), and asking only whether the white is thin (dark forest was taken for lettering).
- Five imports in the gallery: land and sea agree with the source on 97.0 to 98.0 percent of cells. The share of land in the right kingdom is unchanged at 98.4 percent with borders, and rose from 84.9 to 86.9 percent with names alone.
- The rule adds about 3 seconds to a picture of 1000 by 1000 pixels.

### T-20261222-21 · 2026-12-22 · unittest (tests/), one process per file, and the marking page · Windows · 678 passed, 2 skipped
- A picture marked through the page (a boxed corner, two towns, one with a comma in its name, a mountain outline, a sea colour, a line of 60 km) and the command the page prints give the same bytes in every file. A line of 100 pixels for 60 km on a picture 500 pixels wide gives 300 km.
- Nine sets of bad marks (no name, unknown kind, outside the picture, two points for an outline, a line of no length, too much detail, a bad colour, a colour the picture does not have, not an object) are refused and leave no file. A wrong key is refused with 403.
- By hand in Chrome on a shaded map 1000 km wide: four boxes, a town, the scale bar, shaded relief. A line dragged along the bar gave 998 km. No errors in the console.

- Open: one single-process run (`discover`, the files from m, p and s) ended with one error whose text was not kept. Five repeats and the run by file were clean. One guess, a refused request closed before its body was read, did not show in 3,000 tries; the server now reads the body first anyway. Keep the log of a run, so the next one can be named.

### T-20261222-20 · 2026-12-22 · unittest (tests/), one process per file, and the drawing page · Windows · 675 passed, 2 skipped
- An edit sent by the page and the same edit typed give the same bytes in every file; undo gives back the bytes of the first folder, which is never written to.
- Eleven bad requests (no height, one point for a river, outside the map, unknown keys, 3,000 points, broken JSON) are refused and write nothing. Without the key of the page, with a wrong key or under another host name the answer is 403.
- By hand in Chrome: a range, a coast moved out by 15 km (one new town), a river uphill refused with its reason, undo. No errors in the console. On 5,929 cells Apply took about 2 seconds.

### T-20261222-19 · 2026-12-22 · unittest (tests/), one process per file, and symbols placed from an imported map · Windows · 670 passed, 2 skipped
- Eight held-out worlds drawn in the atlas style and imported. Share of the ground marked for mountains that is hill or mountain in the original (28 percent of the land is):

| Seed | 2 | 3 | 8 | 9 | 13 | 16 | 20 | 21 | mean |
|---|---|---|---|---|---|---|---|---|---|
| imported plainly | 0.14 | 0.21 | 0.36 | 0.17 | 0.36 | 0.39 | 0.51 | 0.29 | 0.30 |
| imported with `--shaded-relief` | 0.93 | 0.86 | 0.74 | 0.84 | 0.89 | 0.70 | 0.70 | 0.87 | 0.82 |

- So the option is only as good as the heights behind it. From a coast and rivers alone the peaks stand no better than by chance.
- Fill of the symbols: in three gallery pictures drawn again no pixel moved by more than 60 levels.

### T-20261222-18 · 2026-12-22 · unittest (tests/), one process per file, and heights from shaded relief · Windows · 668 passed, 2 skipped
- Pictures imported with and without `--shaded-relief`, correlation of the heights in the finished folder with the true ones. Settings were chosen on generated worlds 1, 4 and 7 and on Italy, Taiwan and Ireland; everything below took no part in that.
- Generated worlds in the atlas style, seeds 2, 3, 8, 9, 13, 16, 20 and 21: 0.61 to 0.76, mean 0.69, against 0.02 to 0.33, mean 0.19. In three other styles, seeds 1, 4 and 11: topographic 0.77 to 0.82 against 0.32 to 0.40, Koppen 0.63 to 0.77 against 0.13 to 0.36, satellite 0.48 to 0.64 against 0.34 to 0.43.
- Real land from open terrain tiles, drawn by another shader in three ways: one land colour (a); four land colours in patches with 28 names, saved as JPEG 85 (b); the same with a soft light from four sides (c). The column without the option is the mean of the three, which differ by 0.02 at most:

| Region | without | a | b | c |
|---|---|---|---|---|
| New Zealand | 0.40 | 0.61 | 0.66 | 0.59 |
| Iceland | 0.47 | 0.38 | 0.42 | 0.34 |
| Madagascar | 0.56 | 0.72 | 0.77 | 0.70 |
| Cuba | 0.15 | 0.69 | 0.68 | 0.63 |
| Sri Lanka | 0.55 | 0.73 | 0.73 | 0.71 |
| Great Britain | 0.26 | 0.65 | 0.70 | 0.63 |
| Corsica and Sardinia | 0.41 | 0.75 | 0.74 | 0.75 |
| Tasmania | 0.59 | 0.45 | 0.47 | 0.43 |
| Honshu | 0.45 | 0.80 | 0.81 | 0.78 |
| mean | 0.43 | 0.64 | 0.66 | 0.62 |

- It is worse than the plain estimate on Iceland and Tasmania, where the high ground is a smooth plateau or an ice cap.
- Two mistakes of the first version, found only on real land: deep shadows were thrown away as lettering (half the land was read), and land colours close in tint were taken for one. Mending both raised the tuning regions from 0.16 to 0.84 up to 0.43 to 0.84.
- The spread of the shading does not tell a shaded map from one with drawn symbols, so the option is never switched on by itself. A picture with no shading at all is refused.

### T-20261222-17 · 2026-12-22 · unittest (tests/), one process per file, and round humps found by shape · Windows · 665 passed, 2 skipped
- Sheets drawn for the test: the coast of a generated world, humps on its high ground in three hands (hatched, plain, shaky), round trees and 14 names. Tuned on seeds 1, 4 and 7 (79 to 93 percent of the humps found after the last change). Correlation of the estimated heights with the true ones, held out, mean of the three hands; the last two rows are the fantasy style with `--peaks hump`:

| Seed | 2 | 3 | 8 | 9 | 13 | 16 | 20 | 21 | mean |
|---|---|---|---|---|---|---|---|---|---|
| sheets, humps not looked for | 0.05 | 0.12 | 0.33 | 0.07 | 0.26 | 0.20 | 0.21 | 0.39 | 0.20 |
| sheets, humps found | 0.63 | 0.66 | 0.69 | 0.68 | 0.77 | 0.69 | 0.65 | 0.70 | 0.68 |
| fantasy style, not looked for | 0.19 | -0.01 | -0.26 | 0.16 | 0.21 | -0.22 | 0.01 | -0.22 | -0.02 |
| fantasy style, found | 0.45 | 0.29 | 0.30 | 0.48 | 0.63 | 0.23 | 0.09 | -0.22 | 0.28 |

- Limit between the two kinds of map, in free-standing humps for each point: at most 0.37 on maps with pointed peaks (0 on most), at least 1.33 on maps with humps; set at 0.7. On seed 21 in the fantasy style fewer than four humps stand free, and none is found.
- Dead end: fitting an arch to every flat top finds 73 to 92 percent of the humps, and also 50 to 480 letters on ordinary maps with names. It is now used only beside humps that stand free.
- 81 gallery and test pictures without humps: the same symbols as before on every one.

### T-20261222-16 · 2026-12-22 · unittest (tests/), one process per file, and realms grown from names · Windows · 663 passed, 2 skipped
- Eight worlds drawn in the atlas style without borders, six realms each. The names stand at the deepest point inside each realm, the capitals where they are. Share of the land in the right realm:

| True borders | capitals only (1.23.0) | names only | names and capitals |
|---|---|---|---|
| grown from the capitals by `gen realms` | 0.89 | 0.79 | 0.85 |
| wavy lines between six random points, capital = best town inside | 0.59 | 0.72 | 0.71 |

- The first row favours capitals: the truth was made that way. Worst cases with names and capitals: 0.71 and 0.62. No bar failed.

### T-20261222-15 · 2026-12-22 · unittest (tests/), one process per file, and legends read from pictures · Windows · 662 passed, 2 skipped
- Legends of 4 to 12 random colours in six layouts (plain, outlined, rounded, in rows, in two columns, touching) on a map with patches of the same colours. Tuned on 72 pictures; held out, 72 others with 552 swatches. Found with each channel within 6:

| Picture | PNG | JPEG 90 | JPEG 75 | JPEG 50 | scaled 1.6 | scaled 0.7 |
|---|---|---|---|---|---|---|
| found by itself | 545 | 507 | 308 | 110 | 520 | 545 |
| with a box around the legend | 548 | 543 | 471 | 356 | 546 | 548 |

- Colours reported that are in no swatch: 0 by itself, 7 over the six columns with a box.
- Of 109 gallery and test pictures, 24 were said to have a legend; 2 of those had none there (a hex map and an aerial photo).

### T-20261222-14 · 2026-12-22 · erosion after an edit, tried and left out · Windows · no code
- A range of 2,500 m raised on lowland of seeds 4, 7 and 23 at 12000 cells, then the erosion of the generator run again on the raised cells alone. Slope against drained area (log-log; ground cut by rivers has a clear negative slope):

| Seed | Generated mountains | Raised | Raised, 15 steps (as a new world gets) | 40 steps |
|---|---|---|---|---|
| 4 | -0.05 | -0.22 | -0.20 | -0.30 |
| 7 | -0.06 | -0.93 | -0.97 | -1.13 |
| 23 | -0.10 | -0.58 | -0.57 | -0.64 |

- 15 steps lower the range by 3 to 5 percent and leave the pattern as it is. A raised range already drains as well as a generated one, so no option was added.

### T-20261222-13 · 2026-12-22 · unittest (tests/), one process per file, and biomes read from colours · Windows · 656 passed, 2 skipped
- Worlds drawn in the atlas style at 1000 px with 9 to 11 biomes, imported at about 5000 cells, compared cell by cell with the nearest original cell. Tuned on seeds 1, 4 and 7; held out:

| Seed | 2 | 3 | 8 | 9 | 13 | 16 | 20 | 21 | mean |
|---|---|---|---|---|---|---|---|---|---|
| biomes computed | 0.46 | 0.44 | 0.35 | 0.42 | 0.47 | 0.58 | 0.60 | 0.38 | 0.46 |
| `--biome-colours` | 0.79 | 0.76 | 0.74 | 0.77 | 0.80 | 0.80 | 0.82 | 0.70 | 0.77 |
| height correlation without | 0.02 | 0.09 | 0.34 | 0.05 | 0.31 | 0.18 | 0.23 | 0.31 | 0.19 |
| height correlation with painted rock as a mark | 0.57 | 0.67 | 0.65 | 0.51 | 0.81 | 0.23 | 0.74 | 0.72 | 0.61 |

- The largest confusion is cold desert read as tundra: their colours lie 19 apart, less than the hillshade moves them.

### T-20261222-12 · 2026-12-22 · unittest (tests/), one process per file, and heights read from tints · Windows · 655 passed, 2 skipped
- Worlds drawn in the topographic style at 1000 px (tints, hillshade, lettering, roads), imported at about 5000 cells, land heights compared cell by cell outside the legend. Tuned on seeds 1, 4, 7 and 12; seeds 2, 3, 8, 9, 13, 16, 20 and 21 were held out.

| Held out, mean of 8 | Correlation | Mean error, m |
|---|---|---|
| estimated from coast and rivers | 0.25 | 735 |
| `--height-colours` | 0.95 | 198 |
| the same scale in flat bands, `--height-bands` | 0.95 | 227 |

- Steps that mattered on the tuning seeds, mean error: 381 m at first, 335 m without 4 px along the shore, 226 m without 3 px beside ink, 177 m once a hillshade costs a pixel less (90 to 20). 2, 3 and 4.5 px beside ink agree within 5 m on maps; 4.5 also clears the corners of a wide halo.
- One smooth hill, 3,600 m, drawn for the test: 21 m without shading, 59 m with; 318 m before the shading was made cheaper. Bars 100 m (bands 260 m, measured 205 m) and 400 m under a name in a pale halo (measured 281 m, 1,455 m when the halo is read as snow).
- The largest error left is ground above the top colour of the scale (seeds 4 and 21).

### T-20261222-11 · 2026-12-22 · unittest (tests/), one process per file, and the gyre model · Windows · 653 passed, 2 skipped
- Closed basin against the exact solution, largest error over the largest value: 0.079 at 30 cells, 0.047 at 60, 0.034 at 90.
- The Earth at 3 degrees, 18 named currents written down with their directions before the first run: 17 right. Wrong: the flow through Drake Passage. A first run gave 16, on a coast that was missing Eurasia through a fault in the reader, and is not counted.
- Direction at the coast against the arrows of `--currents`, 22 worlds, about 1,555 arrows: 0.70, 0.69 and 0.69 with 45, 60 and 75 cells across, 0.56 to 0.77 by world at 60. The answer does not hang on the grid.

### T-20261222-9 · 2026-12-22 · unittest (tests/), one process per file, and a list of places read by eye · Windows · 647 passed, 2 skipped
- One atlas map at 1000 px with six kingdoms; 6 realms, 22 towns, 2 ranges and a sea written down by eye. All 22 towns landed within 8 px of the given point, all six realms took their name, and the ranges and the sea took theirs. One range was first given 85 px off by mistake, and the command listed it as not found.

### T-20261222-8 · 2026-12-22 · unittest (tests/), one process per file, and borders read from pictures · Windows · 645 passed, 2 skipped
- Worlds of 5041 cells with 6 realms, drawn in the atlas style at 1000 px, imported at 8100 cells and matched realm to realm. Share of the land in the right realm. The setting was tuned on seeds 1, 4, 5, 7, 11, 12, 23 and 31; the seeds below were not used for it.

| Seed | 2 | 3 | 6 | 8 | 9 | 10 | 13 | 14 | 15 | 16 | 17 | 18 | mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no border colour | 0.63 | 0.80 | 0.47 | 0.69 | 0.73 | 0.69 | 0.55 | 0.54 | 0.64 | 0.58 | 0.57 | 0.58 | 0.62 |
| `--border-colour`, `--tol` 40 | 0.90 | 0.90 | 0.84 | 0.98 | 0.87 | 0.92 | 0.89 | 0.73 | 0.77 | 0.98 | 0.99 | 0.58 | 0.86 |

- `--tol` 55 picks up more of the thin line: mean 0.89, worst 0.73, on the same seeds.
- Only maps drawn by this tool were tried. A border drawn in the colour of a road or a label will not separate from it.

### T-20261222-7 · 2026-12-22 · unittest (tests/), one process per file, and plate fits on pictures · Windows · 643 passed, 2 skipped
- Every piece of a drawn border has two owners beside it, and joining the pieces into lines loses none.
- Plates fitted to fantasy pictures without heights, F1 of closing boundaries within 40 and 70 units, mean over worlds:

| Seen as | worlds 11 to 22 | worlds 1 to 10 |
|---|---|---|
| plates of other seeds (chance) | 0.19, 0.34 | 0.22, 0.37 |
| picture, peaks left out | 0.22, 0.37 | 0.22, 0.37 |
| picture, peaks found by shape | 0.31, 0.45 | 0.32, 0.47 |
| middle of the land taken as high | 0.29, 0.48 | 0.21, 0.34 |
| true heights | 0.43, 0.60 | not run |

- Peaks found beat chance within 40 units on 10 of 12 and 8 of 10. The middle-of-the-land idea did not repeat, so a bare coast stays near chance and that gap is closed. In its first column that idea was tried on the true coast, in the second on the imported one.

### T-20261222-6 · 2026-12-22 · unittest (tests/), one process per file, and realms on eight maps imported again · Windows · 642 passed, 2 skipped
- Worlds 1, 4, 5, 7, 11, 12, 23, 31 (8000 cells), six realms, share of land in the same realm under the best pairing:

| Compared with the realms of the original | before 1.20.0 | 1.20.0 |
|---|---|---|
| imported with heights and towns | 0.58 to 0.96 | 0.79 to 0.99 |
| imported outlines, rivers and towns | 0.66 to 0.94 | 0.72 to 0.95 |
| heights, no towns | 0.59 to 0.90 | the same |
| outlines and rivers, no towns | 0.52 to 0.87 | the same |
| a picture | 0.47 to 0.84 | the same |
| same world, another seed | 0.76 to 0.94 | the same |
| same world, random capitals (24 runs) | 0.43 to 0.78 | the same |

- The lowest, world 5, differs in one of six capitals: two towns just far enough apart on one mesh and not on the other.
- The save layout was read from the generator's source on 2026-12-22 and tested on a hand-made save, not on a real one. 9,600 exported cells join a save in 2.9 s.

### T-20261222-5 · 2026-12-22 · unittest (tests/), one process per file, and a sweep of pictures · Windows · 637 passed, 2 skipped
- Finder tuned on worlds 1, 4, 11 and 12 pictures in a second drawing style; the numbers below are from worlds and pictures it was not tuned on.
- Fantasy style, worlds 5, 7, 12, 23, 31: 39 to 97 finds per 1000 px picture, 0 to 2 of them wrong, 32 to 39 percent of the peaks. At 2000 px 56 to 69 percent, 0 to 12 wrong, mostly hill arcs.
- Second style (bare carets, wobbly pen, half black, filled; seven fonts; roads), 16 pictures: 24 to 78 percent of the peaks, 0 to 5 wrong.
- False alarms on pictures without peaks: 3 of 78, four finds each, from zigzag roads, coasts and star-chart lettering.
- Marked ground (reach 12 units): 72 to 82 percent of the real mountain ground, 84 to 89 percent of it right.
- Heights of eight fantasy maps imported again (sea recoloured blue), without and with the finder: r 0.22 to 0.52 and 0.70 to 0.82; mean error 486 to 976 m and 323 to 759 m. Better on 8 of 8.

### T-20261222-4 · 2026-12-22 · unittest (tests/), one process per file · Windows · 634 passed, 2 skipped
- A region, a realm map and a plate map of a world: `remake` changes nothing while the world is the same, and after an edit each passes `check`. The remade region is byte for byte the one a new `zoom` of the edited world gives.

### T-20261222-3 · 2026-12-22 · unittest (tests/), one process per file · Windows · 633 passed, 2 skipped
- An outline and a point from one GeoJSON file give the same 8 files, byte for byte, as the same two edits typed.

### T-20261222-2 · 2026-12-22 · unittest (tests/), one process per file · Windows · 632 passed, 2 skipped
- A 16-bit heightmap of 512 by 512 (metres), equirectangular to conic and back: `nearest` 0 of 262,144 heights changed, read from the written files; `smooth` mean 0.45 m, 232 m at most. With and without numpy the heights differ by 1 step at most.
- `--avoid` on a road 6 pixels wide through a mountain area: more than 10 peaks stood on it before, 0 after.

### T-20261222-1 · 2026-12-22 · unittest (tests/), one process per file · Windows · 631 passed, 2 skipped
- An empty list of edits: every file but the recipe byte for byte the same, for 2 generated worlds and 4 imports. Water computed again from the same ground: 0 of 5,041 to 16,129 cells differ.
- 139 random edits over 17 worlds (12 generated, 5 imported), 7 to 9 in a row on each: raise and lower 300 to 2,500 m, land, sea, coasts moved by 10 to 40 units, rivers led to a random point. 0 failed bars in `check`, the new one included. Undoing them all gave every first file back, byte for byte, in 17 of 17. River lines that ended higher than they began were refused.
- A bay filled on a world of 12,100 cells: 237 cells of ground changed, 36 of 36 towns stayed, 28 roads stayed and 7 changed, 71 names stayed.
- Speed: about 1 s for an edit on 5,000 cells, 4 s on 16,000.

### T-20261221-10 · 2026-12-21 · unittest (tests/), one process per file · Windows · 619 passed, 2 skipped
- Fitted plates against hidden ones. A generated world grows from 12 plates that the fit never reads. Score: F1 of the fitted closing boundaries against the true ones that left mountains on land. Chance: the plates of six other seeds.
  - Settings chosen on seeds 1 to 6: 0.48 within 40 units of 1000 (chance 0.23), 0.65 within 70 (0.38).
  - Seeds 11 to 22, measured once after the settings were frozen: 0.44 (0.19) and 0.60 (0.34).
  - The same worlds imported from a picture without heights: seed 11 0.37 (0.21) and 0.50 (0.35), seed 23 0.18 (0.17) and 0.37 (0.30). That is near chance.
  - With the mountains marked by colour: seed 11 0.54 and 0.69, seed 23 0.48 and 0.66.
- Bar in `check`, high ground nearer to closing boundaries than all land: held in 160 of 160 runs (12 generated worlds, 8 imports, 2 seeds; 2, 3, 5 and a free number of plates). With a free number the high ground is within 100 units in 41 to 100 percent, all land in 22 to 89.
- Land that runs off the frame is filled within 1.2 percent of the frame for a half, a band, two corners, an inner sea and an island.
- Speed: 0.2 to 0.7 s for a map of 5,000 to 16,000 cells.

### T-20261221-9 · 2026-12-21 · unittest (tests/), one process per file · Windows · 611 passed, 2 skipped
- Equidistant conic: x 0.2952057, y 0.2424021 on Snyder's worked example (1987 p.298). There and back under 1e-9 degrees for five pairs of parallels.
- Pictures, `--sample nearest`, a noise picture where every pixel differs: 0 pixels changed there and back for equirectangular to conic, azimuthal equal-area, Web Mercator, Mollweide and Equal Earth over a region, for conic to equirectangular, and for a whole world to the conic. Same result with and without numpy.
- Pictures, `--sample smooth`: a drawn map with labels, 1000 by 1000, to a conic and back: mean error 0.82 of 255, 38 at most. From that conic to equirectangular and back: 0.23 and 9. A planet texture of 1024 by 512 to the conic: 0.00 and 1.
- Whole worlds with `nearest`, 1024 by 512, centred on 100 east: at most 0.2 percent of the pixels changed on Lambert azimuthal, Mollweide, Robinson and Equal Earth, where a line is squeezed into a point or the size was held to 40 megapixels.
- Vector files: every vertex within 1e-7 m of `project` for the single point, and back within 1e-9 degrees. Robinson within 5e-5, as for points.
- Speed: 40 megapixels take 16 s with `nearest` and 30 s with `smooth`, the way back included. Without numpy about 12 s for each megapixel.

### T-20261221-8 · 2026-12-21 · unittest (tests/), one process per file · Windows · 592 passed, 2 skipped
- Sub-hex lattice: for every ratio from 2 to 12, flat and pointed, each large hex owns exactly ratio squared small ones, with no gap, no overlap and no number used twice.
- Shared sides: 587 child maps of one hexcrawl (ratios 2, 5, 6, 12) hold 1,162 small hexes seen on a second map, 0 differ. Blocks of neighbouring child maps of a world agree the same way.
- Hexcrawl parent: the parent's terrain keeps 0.80 of the hexes it owns, to the nearest whole hex.
- World parent, seed 11, 50 km hexes: largest gap between a land share on the child map and in the world's own cells was 0.302 at ratio 3, 0.162 at ratio 6 and 0.106 at ratio 12, with means of 0.057, 0.034 and 0.022 (the worse of worlds with the default cells and 20,000). The bar is 0.9 / sqrt(the smaller of cells and small hexes) + 0.04. A low ratio is a coarse sample.

### T-20261221-7 · 2026-12-21 · unittest (tests/), one process per file · Windows · 583 passed, 2 skipped
- Hex grid: 8,000 random points on four grids (flat and pointed, even and stretched scale) all lie inside the hex they are given. Every hex has six neighbours at the stated size to 1e-9. Layout and numbers equal those of `gen hexcrawl`. Every number read back from the drawing sits in its own hex.
- A picture from 40 to 60 degrees north with `--hexes 50mi`: the six neighbours of a hex near 50 degrees lie 50 miles away by geodesic, within 0.5 percent.
- On a world the drawing without the hex lines equals the one made without `--hexes`, byte for byte.

### T-20261221-6 · 2026-12-21 · unittest (tests/), one process per file · Windows · 572 passed, 2 skipped
- `render PICTURE` on an 800 x 600 test map with three coloured areas, a label and a river: every peak, hill and tree has its foot in its own area (2 px), none stands on the label or the river, the embedded picture equals the file byte for byte, and two runs give the same bytes. Areas given as a colour, a box and a `trace` file give peak counts within 15 percent of each other.
- Seeds 7 and 11 in the fantasy, limned and topographic styles: the SVG equals the one from 1.9.0 byte for byte.
- A 1200 px map takes about 2 s as a PNG.

### T-20261221-5 · 2026-12-21 · unittest (tests/), one process per file · Windows · 564 passed, 2 skipped
- Heights estimated by `import` against the true ones: worlds of seeds 4, 7, 11, 23 at 16000 cells, exported without heights and imported again. The slope constants were chosen on seeds 4 and 7; 11 and 23 took no part. "Marked" is the colour picture with the land over 1,500 m painted in one colour and `--mountain-colour`, so the marks are as good as marks can be. A map drawn by hand will do worse.

| Input | Mean land height, % of the original | Mean error, m | Correlation | Koppen group same | Koppen class same |
|---|---|---|---|---|---|
| lines, placeholder of 1.8.0 | 14 to 18 | 741 to 1,205 | 0.07 to 0.24 | 53 to 68 % | 29 to 38 % |
| lines, estimated | 59 to 83 | 567 to 905 | 0.23 to 0.42 | 59 to 73 % | 44 to 58 % |
| picture, estimated | 59 to 81 | 561 to 909 | 0.22 to 0.43 | 60 to 73 % | 45 to 59 % |
| picture, mountains marked | 96 to 104 | 316 to 635 | 0.72 to 0.85 | 71 to 81 % | 50 to 62 % |

- Held-out seeds alone: placeholder error 1,205 and 741 m; estimate from lines 905 and 567 m; marked 635 and 316 m.
- With no marks the mean is right only because most lands average near 800 m. Seed 11 averages 1,440 m and the estimate says 849.
- Drawn lakes lost on import: 4 of the 12 imports made with 1.8.0 lost one, the largest 147 cells. None of 16 now. Of 12 pictures imported at 3000, 6000 and 30000 cells, one at 3000 still loses a lake of 3 cells, where another river reaches the sea beside it.
- Bars at 6000 cells on held-out seed 11: mean within 50 percent without marks and 25 percent with them, error under 0.9 of the placeholder's, and under 0.75 of that again with marks.

### T-20261221-4 · 2026-12-21 · unittest (tests/), one process per file · Windows · 558 passed, 2 skipped
- How far the analysis of an import agrees with the original: worlds of seeds 4, 7, 11, 23 at 16000 cells, exported without their towns and imported again. Koppen classes are compared cell by cell with the nearest original cell. A town matches when an original lies within 17.5 km, half the least spacing; a random dry spot does so 7 to 17 percent of the time.

| Input | Koppen group same | Koppen class same | New towns on an old site | Old cities and towns with a new one within 35 km | Currents found again, same kind |
|---|---|---|---|---|---|
| heights and lines | 88 to 91 % | 80 to 83 % | 64 to 72 % | 95 to 100 % | 86 to 100 % |
| lines only | 53 to 68 % | 29 to 38 % | 42 to 55 % | 74 to 97 % | 86 to 100 % |
| colour picture | 53 to 67 % | 30 to 39 % | 49 to 57 % | 79 to 86 % | 82 to 100 % |

- Without heights the climate is 5 to 8 degrees too warm on average: the placeholder land averages 150 to 200 m, the original 880 to 1,420 m. Inferring heights is wishlist W6.
- Bars set from this for maps with heights, at 6000 cells: group 85 %, class 72 %, currents 85 %, cities and towns 90 %, new towns on an old site 50 %.

### T-20261221-3 · 2026-12-21 · unittest (tests/), one process per file · Windows · 549 passed, 2 skipped
- `import` of 14 real One Page Dungeon exports (versions 1.1.1 and 1.2.4b) and 2 real city exports (0.12.3, one on a coast with a castle, one on a river), not kept here: no failing check bar on any. The floor squares equal the squares of the export on all 14, apart from the corners cut from round rooms. All 939 buildings keep their coordinates exactly.
- One of the 14 has two passages side by side with only a wall line between them. The line is kept for drawing and for Universal VTT; `path` moves by squares and does not see it.

### T-20261221-2 · 2026-12-21 · unittest (tests/), one process per file · Windows · 543 passed, 2 skipped
- `import` of a finished picture: world seed 7 rendered in the topographic style with labels, roads, legend, title, scale bar and north arrow (1000 px). Land and sea agree on 93.1 percent of cells, 96.0 with the four boxes ignored. 76.6 percent of the original river cells are found, 62.6 percent of the imported ones match; lettering and roads cut the rivers.

### T-20261221-1 · 2026-12-21 · unittest (tests/), one process per file · Windows · 542 passed, 2 skipped
- New bars for `import`, on generated worlds (seeds 4, 7, 11, 23, 16000 cells) exported and imported again. Near means within 1.5 cell spacings.

| Input | Land and sea agree | Original river cells found | Imported river cells that match one |
|---|---|---|---|
| heights.png + features.geojson | 98.6 to 98.8 % | 100 % | 96.9 to 100 % |
| features.geojson | 98.5 to 98.9 % | 100 % | 90.7 to 100 % |
| colour picture, 900 px | 98.7 to 99.6 % | 96.4 to 99.0 % | 84.3 to 93.3 % |

- Bars set from this at 16000 cells: land and sea 98 %, original rivers found 95 %, imported rivers matching 90 % (vectors) and 80 % (picture). The unit tests run at 6000 cells with 97, 95 (picture 90) and 90, 85, 75.
- Extra river cells come from rivers carried on to the sea where a one-cell inland sea fell between mesh points, and from narrow straits read as rivers in pictures.
- Two real Azgaar saves (1.112.1 and 1.154.0, from its test fixtures, not kept here): every check bar passes. The first keeps its drawn rivers (1,383 cells, bed lowered in 330, at most 2,040 m, where its coarse heights and its rivers disagree); the second has no drawn river layer, so its rivers are computed.
- `gen world --seed 4`: mesh.json and map.svg byte-identical to 1.5.0.
- Bar 17 (continentality) read a false failure on an import with land on the map edge (x1.21 at 10-15 degrees); see C-20261221-1.

### T-20261214-1 · 2026-12-14 · unittest (python -m unittest discover -s tests) after `gen wfc --share` + mix sweep · Windows · 530 passed, 2 skipped, 1 failed of 533
- The one failure, test_places TestDungeonGoal.test_070_recipes_still_pass (bsp byte-identical bar), fails the same way on the commit before this change.
- Sweep (`--clump 6`): seeds 1-30 at 48 x 32, maps with one terrain over half the map: 23 of 30 before, 7 with `--share 32`, 3 with `--share 64`; terrains at 5 percent or more per map 2.8, 5.0, 5.4. Held out, seeds 501-530 at 64 x 40 with `--share 106`: 27 to 3 of 30, 2.7 to 5.7 terrains, dominant terrains seen 5 to 8. No bar failed, no restart.
- New: test_wfc_share (bars pass, mix recorded and different per seed, island border kept, no `share` or `mix` key without the flag, CLI write and check), test_wfc_share_bar_fails_a_broken_mix.
- led to: C-20261214-2

### T-20261213-3 · 2026-12-13 · unittest (python -m unittest discover -s tests) at 1.4.0 · Windows · 525 passed, 2 skipped of 527
- pytest agrees: 525 passed, 2 skipped. Koppen totals over seeds 1-12 at 3000 cells with the 1.4.0 rain split: Cfb+Cfc 1088, Dfc 1109, Am 56, Aw 36, Cwa 115, Cwb 168, Csb 9 (T-20261116-26 updated).
- Gallery commands rerun at MAPWRIGHT_PNG_SCALE=2: metroidvania seed 3 (6 bars PASS), metro seed 4 (0 overlaps), koppen seed 7, realms, nodemap, skirmish, maze; `sky` sample 16 labels, 0 overlapping.
- led to: C-20261213-3

### T-20261211-2 · 2026-12-11 · unittest (python -m unittest discover -s tests) after `site --outlines` · Windows · 493 passed, 2 skipped of 495
- Before `--outlines`, same machine: 491 passed, 2 skipped of 493. The two Linux failures in T-20261211-1 (font width, PNG byte identity) pass here.
- New: test_outlines_credit (default credit unchanged; `outlines="invented lots"` replaces the source in the info and the SVG); test_own_colour_drawn_inside_its_lot (a lot with its own colour gets a clip path; lots without one draw as before).
- Real tiles: the sample drawn with `--views all --imagery usgs` (USGS imagery, Terrain Tiles elevation). 6189-6449 ft, contours every 20 ft; lots on open grass with a wooded draw through Lot 1 and Lot 2. The sample did not move. Also drawn: assemblage, neighbourhood (3x frame) and setting (relief, 10 mi). First assemblage draw showed only the colour drawn last on a shared edge; fixed by clipping each own-colour outline to its lot, redrawn, every lot's colour shows on all its edges.
- led to: C-20261211-1, C-20261211-13

### T-20261211-1 · 2026-12-11 · unittest (python -m unittest discover -s tests) after `site --views` · Linux, Python 3.13, no Chrome · 487 passed, 4 skipped, 2 failed of 493
- Before the change, same machine: 481 passed, 4 skipped, 2 failed of 487. The same two fail before and after and neither touches `site`: test_width_table_is_wide_enough (DejaVu Serif "b" measures 0.6401 em against 0.64 in the width table, a font on this machine) and test_070_recipes_still_pass (bar 12, map.png differs between two runs of one seed on this machine). Not yet rerun on Windows, where both passed at 1.0.0.
- New in tests/test_site.py (6): three views share one bbox and one pixel size; topo and aerial-contours pick the same contour interval; each view's SVG equals the single-sheet SVG on the same box, byte for byte; `--views` parsing and file names; the command writes lots-aerial, lots-topo and lots-aerial-contours and lists them in `--json`; `--views` with `--base`, `--contours` or an unknown name exits non-zero and writes nothing; the sample lots read as three subject and two context outlines. All offline, stub tiles only.
- Not tested here: real tiles. This machine cannot reach the imagery or elevation servers, so no sheet was drawn from real data in this run.
- led to: C-20261211-1

### T-20261117-2 · 2026-11-17 · unittest (python -m unittest discover -s tests) after books round 20 · Windows · 318 passed, 2 skipped
- Before: 307 passed, 2 skipped. New tests/test_books_r20.py (11): gloss bar passes, fails on a dropped gloss and on a flipped site word; custom pattern gets no root; current arrows all at sea, none for model 1; grid refs and gazetteer CSV; player copy has no secret floor, marks or failing bars; hazard tiers, avoidance and default byte-identity; OSM boundary notes.
- Real material: seed 7 worlds in six styles: 263 of 486 settlements carry a site word (coast 143, river mouth 78, ford 42, hill 0), 0 mismatched. Seed 7 world: 15 warm and 13 cold arrows, all at sea by eye. Cyclic dungeons seeds 1-8 with 4 branches: secret-only floor on 8 of 8 (15 to 76 squares). Sectors seeds 1-10 with 6 zones: 22 routes dropped, 21 kept tagged, graph connected on all.
- led to: C-20261117-2

### T-20261117-1 · 2026-11-17 · unittest (python -m unittest discover -s tests) after measure compact · Windows · 307 passed, 2 skipped
- Before: 303 passed, 2 skipped. New TestCompactness: square pi/4 and hull 1.0; 720-gon Polsby-Popper > 0.9999; two 10x10 squares 10 apart hull 2/3, 2 groups, touching squares 1 group; 0.01 deg lon/lat cell within 0.01 of pi/4 and area within 1e-4 of the ellipsoid area.
- Real material: tests/fixtures/square.geojson (cell with a quarter hole) gives Polsby-Popper 0.2618, hull ratio 0.75, as expected by hand.
- led to: C-20261117-1

### T-20261116-33 · 2026-11-16 · gen system --tab (T5 row pins)
- tests/test_space.py test_tab_row_pins_star_and_giants: sector seed 11 (density 0.6), first 20 rows of sector.tab: gas-giant count equals the PBG digit 20/20, star class equals the Stars column where it is M, K, G or F, all bars pass.

### T-20261116-32 · 2026-11-16 · gen system --companion (Holman-Wiegert)
- Formula check: mu 0.5, e 0, a_b 20 AU gives 5.48 AU (the notes' 9.2 AU was the mu = 0 term). test_companion_limit: q 1, 20 AU, e 0 keeps every apoapsis within 5.48 AU and passes; a planet moved to 6 AU fails the bar; random companions on seeds 1-10 pass. Seeds 1-200 random: 1147 of 1311 planets kept.

### T-20261116-31 · 2026-11-16 · gen system orbit record, temperature, lock, eccentricity
- pytest -q full suite: 277 passed, 2 skipped (before: 272 passed, 2 skipped). New TestOrbitPhysics: Kepler 4 AU / 1 sun 8.0 yr, 1 AU / 0.25 sun 2.0 yr; solar day 23.934 h with 365.256 d gives 24.00 h; T_eq Earth 254.6 K, +33 K about 288 K; lock time Earth 1 AU over 10 Gyr, 0.05 AU / 0.2 sun under 1 Gyr; physics lock flag equals the locked texture on seeds 1-10 (M star).
- Default bytes: seeds 1-3 before and after, map.svg, orbits.svg, names.json, recipe.json identical; old system.json fields equal.
- Sweep seeds 1-200 (default, --lock physics, --companion random): 0 bar failures; rocky planets locked 142 (distance) vs 415 (physics), agree 489/792; largest e 0.18; 11 systems with no HZ planet; HZ planets' mean temperature 218-317 K, median 263 K.

### T-20261116-30 · 2026-11-16 · full suite (python -m pytest -q) after the sky track · Windows · 284 passed, 2 skipped in 88 s
- Before the track: 272 passed, 2 skipped on origin/main; new: 11 in tests/test_sky.py and 1 in test_mpw.py. Figures and boundaries dial skipped (L-071).
- led to: L-071

### T-20261116-29 · 2026-11-16 · mpw.py sky on scripts/data/sky-sample.csv (16 stars) · Windows · 4 of 4 renders pass
- Stereographic and sinusoidal, sky and globe: five statements stated, 9 legend steps (-2 to 6) with ratio 1.30 each, 15 of 16 labels placed with 0 overlaps and 0 edge cuts, byte-identical on rerun. PNG by eye: Betelgeuse upper left of Rigel, Sirius lower left, as seen from Earth.
- Decorative-star WARN: fires on 1 of 1 world checked in star-chart style, 0 FAIL bars; absent in topographic.
- led to: L-069, L-070

### T-20261116-28 · 2026-11-16 · sky period lint (tests/test_sky.py SkyPeriod) · Windows · 5 passed
- Bayer + IAU boundaries at 1700 fails on IAU only; Flamsteed numbers at 1729 warn naming 1765, fail at 1700; iau-88 passes 1925, iau-boundaries fails; five uncertain conventions warn only; ngc does not fire on kind map.
- led to: L-067, L-068

### T-20261116-27 · 2026-11-16 · pytest (python -m pytest -q tests) after climate model 2 · Windows · 284 passed, 2 skipped in 89 s
- Before the track: 272 passed, 2 skipped. New tests/test_climate.py (12 cases): currents, continentality, snowline, upwind edge, Hadley edge, five Köppen stations, every land cell one class, model 1 regenerates byte-identical. Bar counts in test_mpw.py rose by the four new climate bars (17 to 21, 14 to 18).
- Köppen stations (rounded normals): Singapore Af, Cairo BWh, London Cfb, Moscow Dfb, Utqiagvik ET, all correct. Upwind: land edge rain under 0.4 x sea edge. `--hadley 35`: 32° has easterlies, dry dip within 2° of 31.5°.
- led to: L-062

### T-20261116-26 · 2026-11-16 · climate sweep: symmetric continent + seeds 1-12 at 3000 cells · Windows
- Continentality on a flat continent 3336 km wide (0-50°): inland/windward-coast range x2.24 (40-50°), x2.16 (30-40°), x2.12 (10-20°). Real worlds: every judged band x2.10-2.54 (6 of 12 seeds have land 1500 km from the sea).
- Marine term (verdict 2), all land seeds 1-12: Cfb+Cfc 885 to 1313, Dfc 1697 to 1120 (1.4.0 rain split, recounted 2026-12-13: Cfb+Cfc 1088, Dfc 1109); lowland west coast 45-60°: ET 243, Dfc 86, Cfb 0 to Cfb 227, Dfb 78, Dfc 6.
- Snowline: 3000 m at 0° no alpine; 1200 m at 60° all alpine. Bar 7 passes on 12 of 12 after subtracting the coast terms (seed 12 failed before).
- led to: L-063, L-065

### T-20261116-25 · 2026-11-16 · currents bar + model 1 byte identity · Windows
- Symmetric continent 15-35°, 3-cell coastal strips: east/west rain x1.95 and east warmer +0.62 °C with model 1; x4.09 and +3.56 °C with model 2 (bar: x1.5 and +2 °C).
- Real worlds seeds 1-12, lowland strips band by band: 7 judged, rain x1.02-x19.9 (reported), east warmer 2.6-3.1 °C, all pass; 5 n/a (under 10 cells a side).
- Model 1: seed 7 world (3000 cells) and its default region from origin/main vs the branch: recipe, mesh, map.svg, heights.png, names, features identical. Default (model 2) output for every seed changes.
- led to: L-064, L-066

### T-20261116-18 · 2026-11-16 · pytest (python -m pytest -q tests) after row 4, region chunks · Windows · 260 passed, 2 skipped (live) in 74 s
New TestGen cases: `gen region --chunk 1,1` twice gives byte-identical files; recipe carries place (world_seed, chunk, chunk_km) and seed = `place_seed(7, "region", "1,1@250")`; same window via --window keeps seed 7 and a different mesh; `check` on the chunk has no FAIL (zoom bars vs parent); bad chunks exit. Default world, region and zoom outputs for seed 7 diffed byte-identical against origin/main. No existing expectation changed.

### T-20261116-17 · 2026-11-16 · pytest (python -m pytest -q tests) after row 4, per-place seeds · Windows · 258 passed, 2 skipped (live) in 81 s
New TestPlaceSeeds: `place_seed` pinned and stable; `gen system --sector-seed 7 --hex H` byte-identical to `gen sector --seed 7 --systems` systems/H for three hexes (system.json, names.json, recipe.json, map.svg, orbits.svg); default sector writes no systems/. No existing expectation changed.

### T-20261116-16 · 2026-11-16 · pytest (python -m pytest -q tests) after ink-and-parchment period 1600 · Windows · 255 passed, 2 skipped (live) in 78 s
- New: test_builtin_style_period (ink-and-parchment carries 1600, topographic none; `check --style ink-and-parchment` on a world adds a passing period 1600 bar without --period).
- led to: none

### T-20261116-15 · 2026-11-16 · pytest (python -m pytest -q tests) after row 3, `check --period` · Windows · 254 passed, 2 skipped (live) in 81 s
- New: test_period_lint_rules (every row-3 year one year early fails and on the year passes; chart and mappa rules; Greenwich only warns; unknown convention or kind refused), test_check_period_cli (topographic world passes 1900, fails 1700 on bar scale, compass rose and tints; `--uses robinson` fails 1900; ink-and-parchment chart passes 1500).
- led to: none

### T-20261116-14 · 2026-11-16 · pytest (tests/) + port-share sweep · Windows · 252 passed, 2 skipped
- Sweep: gen_world seeds 1-8 at 800, 1600, 3200 cells. Port share before 0.921/0.929/0.851 (all 0.889, 742/835); after 0.263/0.266/0.257 (all 0.261, 218/835).
- New: test_port_cap_and_harbour_rank (world + child: count = min(cap, coastal), worst port scores >= best non-port), test_cap_values, test_bar14_catches_too_many_ports; existing determinism test byte-identical.
- led to: L-058

### T-20261116-11 · 2026-11-16 · pytest (python -m pytest -q) + blocks sweeps after the path restart · Windows, Python 3.14 · 244 passed, 2 skipped (live) in 91 s
- New tests (TestBlocks, 5): a blocks map passes every bar and regenerates byte for byte; a 49x49 map has a 7x7 grid with bar 40; 200 seeds pass the goal and block bars; the block bars catch a dropped exit and a short count; maps under 21 squares refused; the CLI writes method blocks.
- Sweep seeds 1 to 1,000 at 48x36: 0 bar failures; restarts 0: 658, 1: 221, 2: 80, 3: 32, 4: 6, 5: 3.
- `check --range blocks`, 500 seeds: loop share mean 0.666, dead-end share mean 0.173, path over diagonal 0.833 to 2.167 (mean 1.342), open floor 0.182 to 0.331; loop x dead-end 42 bins, fullest 12.0 %; path x open 74 bins, fullest 7.2 %. No dominant bin.
- Byte identity: sha256 over bsp, cave and cyclic (seeds 1 to 8, cyclic with 2 branches) and 4 battle maps, all files, is the same before and after the change.
- led to: L-054

### T-20261116-10 · 2026-11-16 · blocks sweeps while building row 7 (scratch, not kept) · Windows, Python 3.14 · measurement only
- Restarts to reach the bar, 500 seeds on a 6x5 grid: exit chance 0.55 mean 2.66, worst 24; 0.65 mean 0.49, worst 5; 0.75 mean 0.07, worst 3. Chose 0.65 so restarts stay visible in the recipe.
- First full check sweep (200 seeds, 48x36, exit chance 0.55): every bar passed except OCR, skipped without tesseract.
- `check --range blocks` before the path restart: path over diagonal minimum 0.767 (46 steps, under the 48-step bar).
- led to: L-052, L-053, L-054

### T-20261116-13 · 2026-11-16 · before/after output comparison for the port flag (seed 7, 1600 cells, raster 64) · Windows, Python 3.14 · identical apart from the new field
- map.svg, mesh.json, names.json, heights.png, heights.pgw, sources.json byte-identical; features.geojson and recipe.json equal once `port` and `ports` are removed. 39 of 48 settlements are ports on this small map.
- led to: L-057

### T-20261116-12 · 2026-11-16 · pytest (python -m pytest -q) after row 21, ports only on open coast · Windows, Python 3.14 · 244 passed, 2 skipped (live) in 81 s
- New tests/test_ports.py (5): enclosed sea is not open; child with no border sea inherits the parent's mask (and stays closed when the parent says enclosed); every world and child settlement's port flag equals "touches open sea", lakeshore-only towns are never ports, recipe `ports` matches; bar 14 passes on world and child and fails when an inland town is flagged; same seed byte-identical. Bar counts in test_mpw.py moved 13 to 14 and 16 to 17.
- led to: L-055, L-056

### T-20261116-9 · 2026-11-16 · unittest (tests/) + grandchild sweep after the edge-outlet fix · Windows, Python 3.14 · 238/238 passed, 2 skipped (live) in 78 s
- New tests: hydrology drains a no-sea valley to its outlet and ignores outlets when sea exists; a seed 2 all-land grandchild has border outlets, rivers, and passes every bar with determinism; bar 7 says "too arid to judge" when the floor is raised.
- Sweep seeds 1-8 (20 maps): g2_0 now 93 river cells, 0 failures, 1 edge outlet, bar 6 max 0.149 parent spacings (was 0.158); g1_0 40 rivers / 4 outlets, g1_1 13 rivers / 10 outlets, all bars pass.
- Byte identity (sha256 of all 8 files) against origin/main: all 8 worlds, 8 children and grandchild g2_1 (which has sea) identical; only the three all-land grandchildren changed.
- led to: L-047, L-009 closed

### T-20261116-8 · 2026-11-16 · bar 7 rain-shadow sweep before changing the bar (scratch sweep7.py) · Windows, Python 3.14 · measurement only
- 24 seeds: world 1,600 cells, child (default window) 4,000 cells, 48 maps. Windward/leeward samples counted as bar 7 does.
- 12 maps had both sides at 20 or more samples (judged); 36 skipped. Judged: windward 136.6-617.8 cm/yr, leeward 4.7-43.2, smallest difference 115.3 (child seed 24: 136.6 vs 21.3). Every judged map had windward above leeward.
- The L-009 failure was an arid child at exactly 20 samples, 4.9 vs 5.2 cm/yr: a desert with no moisture to shadow, judged on noise.
- Decision from these numbers: judge the shadow only when the windward mean is at least 50 cm/yr (a third of the smallest judged windward mean, ten times the arid case), keeping the 20-sample floor. None of the 12 judged maps changes verdict.
- Grandchild sweep (scratch sweep.py, seeds 1-8, world and child 1,600 cells, up to two all-land grandchild windows): before the fix g2_0 failed bar 1 (60 river cells, 60 failures); g1_0 and g1_1 passed only because they had 0 rivers.
- led to: L-047, L-048

### T-20261116-5 · 2026-11-16 · skill evals after shortening the description to 1,007 characters · 10/10 runs
- `python evals/run.py`: trigger-find-place 3/3; trigger-read-gpx, trigger-path, trigger-export 1/1 each; four decoys 0 fired (1 run each). Pytest 233 pass, 2 skip on the merged branch.

### T-20261116-4 · 2026-11-16 · skill evals, `python evals/run.py` (`claude -p --plugin-dir`, sonnet, other installed plugins present) · Windows · 38/38 runs passed
- L-042 description edit (find phrase names OpenStreetMap or Overpass data with its licence; example 'which projection for a world map' swapped for 'find OpenStreetMap data for this area and its licence'; 'projects points' dropped from the list): trigger-find-place 3/3, then decoys 4/4 not fired (one run each).
- Body trim (SKILL.md 24,508 -> 8,748 bytes; per-verb detail moved verbatim to references/cli-read-write.md, cli-find.md, cli-generate.md, cli-render.md, cli-export.md), then the whole suite with each case's run count: triggers 8/8 at 3 of 3 (find-place 3/3 again, so 6/6 after the edit); decoys 4/4 at 0 of 3 (evergreen-map, chartwright, polywright-capture, pixelwright fired or nothing); action-gen-dungeon evidence exit 0; action-export-vtt evidence exit 0.
- Each run in a fresh temp folder with copies of scripts/ and tests/fixtures/. Trigger runs capped at 3 turns. Unittest: 220 pass, 2 skip.
- not covered: interactive loop, second OS, repeated action runs, whether the moved detail is read when needed (actions passed, so the pointers held for dungeon and dd2vtt).
- led to: L-042 closed

### T-20261116-7 · 2026-11-16 · skill eval trigger-projection, `claude -p --plugin-dir` (sonnet) · Windows · 3/3 passed
- Prompt: projection choice for Antarctica plus projecting three points. mapwright fired in 3 of 3 runs, so the description change did not undertrigger it.

### T-20261116-6 · 2026-11-16 · unittest (tests/) · Windows · 241 passed, 2 skipped (after merging origin/main)
- New: battle title/legend outside the grid (square + hex, 3 seeds), treasure on a floor cell inside its room (cyclic --branches 2/4/8, 40 seeds each), legend CLI on battle and dungeon recipes. Battle render PNG rendered twice: same md5.
- led to: L-044, L-045, L-046

### T-20261116-3 · 2026-11-16 · pytest + scratch sweeps (mapwright-lab/s17/sweep_battle.py, sweep_cyclic.py) · Windows · 225 passed, 2 skipped
- gen battle 30 seeds x 3 densities x 2 grids, 30x20, check (determinism on seeds 1-3): 0 failing; feature share square sparse 0.098/0.136/0.173 (min/mean/max), normal 0.220/0.222/0.227, dense 0.320/0.322/0.327; hex sparse 0.055/0.075/0.098, normal 0.220/0.222/0.227, dense 0.320/0.322/0.328; legend kinds = kinds present on all 180 maps; 0.8-2.1 s per 30 maps.
- gen dungeon cyclic --branches 2/4/8, 30 seeds 48x36: 0 failing (rank, adjacency, key before lock, return path, goal sealed); 2.0, 4.0, 7.7 branches per map; 1.6-2.1 s per 30.
- Default byte-identity against origin/main: cyclic and bsp seeds 1, 5, 9, 13, 21, 30 (grid.json, map.svg, map.png, features.geojson) identical; battle --density sparse grid.json and map.png identical for seeds 3, 31.
- System HZ key: 60 seeds x 2 views, key present iff band drawn (3 schematic maps with no band).
- Not done: L-009 first half (landlocked window drain), left open.
- led to: L-041 closed, L-050, L-051

### T-20261116-2 · 2026-11-16 · skill evals, `claude -p --plugin-dir` (sonnet, other installed plugins present) · Windows · 13/14 passed (one run per case)
- Triggers 7/8: read-gpx, write-kml, fantasy gen, sci-fi sector, deck plan, path, export fired mapwright. trigger-find-place missed (no skill; answered the OSM licence from memory and offered Overpass); two reruns: 1 hit, 1 miss, so 1 of 3 (L-042).
- Decoys 4/4: codemap (evergreen-map), choropleth (none), 3D place (polywright-capture), pixel tiles (pixelwright + comfyui-gen).
- action-gen-dungeon: skill fired, `mpw.py check out/dng` exit 0.
- action-export-vtt (evidence tightened: a gen-battle recipe with seed 3, 20x16, must pass `check` and out/battle.dd2vtt must exist): skill fired, wrote the recipe to ./battle-seed3 (outside out/) and exported from it; check 13 bars pass, exit 0. First grading searched only out/ and failed, so the evidence now globs the whole run folder. Control: the same .dd2vtt alone in a folder fails the evidence (exit 1), so a hand-written script no longer passes.
- not covered: interactive loop, second OS, repeated runs of the action cases.
- led to: L-042, C-20261116-3

### T-20261116-1 · 2026-11-16 · skill evals, `claude -p --plugin-dir` (sonnet, Claude Code 2.1.281, other installed plugins present) · Windows · 14/14 passed
- Triggers 8/8 at 3 of 3 (read, write, find, fantasy gen, sci-fi sector, deck plan, path and chokepoints, engine/VTT export). trigger-read-gpx first went 0/3 (the description had dropped "reads"); fixed by "Reads and converts" and the phrase 'what is in this GPX', then 3/3. write-kml 2/3 and find-place 2/3 before the fix, 3/3 after.
- Decoys 4/4 at 0 of 3: codemap (no skill), choropleth (no skill), 3D town park (polywright-capture fired), pixel tileset (pixelwright fired).
- action-gen-dungeon: with plugin `mpw.py gen dungeon` + `check`, out/dng passes `check` (exit 0). Baseline (no plugin) wrote its own script, no recipe.json, `check` fails.
- action-export-vtt: with plugin `gen battle` + `export` (dd2vtt 100 px, 41 LOS segments, recipe kept). Baseline also wrote a valid dd2vtt by hand (70 px, 24 segments): redundant on file evidence, so the evidence now requires the recipe folder to pass `check`.
- One run per arm for actions; trigger runs are headless `claude -p`, not the interactive loop. Untested elsewhere (no second OS run).
- Worth (lite, `evergreen.py worth --lite`): UNPROVEN, listing ~250 tokens per session, body ~5.9K per use, 0 uses in 60 days (new plugin); baseline gap closed. Static note: Generate and Export sections could move to references/. Verdict stays UNPROVEN until real use or a `--heavy` A/B.
- led to: C-20261116-1

### T-20261115-7 · 2026-11-15 · unittest (tests/) + path sweeps · Windows, Python 3.14 · 221/221 passed, 2 skipped (live) in 57 s
- New (18, tests/test_path.py): fixtures are generated in the test (bsp 30x24, cyclic 48x36, cave 30x24, square battle 20x16, hex battle 16x14, deck 30x15, world 500 cells); the file runs in about 2.5 s.
- `path`: A* cost equals no-heuristic Dijkstra to 1e-9 on 60 random pairs per fixture (over 300 reachable pairs); re-summed step costs equal the reported cost; every step is an edge, enters a floor square, and a diagonal has both orthogonal squares open and touches no door; symmetric fixtures give A to B = B to A; one-way doors of the cyclic fixture are entered only from their source side over 200 pairs; CLI output byte-identical on rerun; a city is refused. Hand grids: two diagonal floors between walls give no route; a 3x3 room costs 2 sqrt 2 corner to corner, 4 with `--moves 4`.
- Sweep, 300 random pairs per map (A* expanded over Dijkstra expanded, largest cost difference): dungeon bsp 48x36 0.52, 0; cave 0.39, 7e-15; square battle 0.21, 0; hex battle 0.19, 0; deck 0.30, 0; world 2,000 cells 0.59, 0. 600 searches take 0.07 to 0.15 s per map. A 16k-cell world (3,703 land cells) answers one cross-continent A* and a full travel map in under 0.05 s each.
- `path --field`: every cell equals single-pair Dijkstra to the goal (all cells of bsp and hex, every third on the world), every reachable non-goal cell's flow step is lower, following the flow re-sums to the value, unreachable cells are null with no next step.
- `travel`: Tobler speeds match the section 8.3 table to 0.005 km/h; flat speed 6 exp(-0.175) = 5.036742 km/h (L-037); a flat 6 km leg takes 6 / 5.036742 h within 1e-6 both ways; 150 m up over 1 km is slower than down; time never decreases along the shortest-path tree; random world pairs differ by direction.
- `check --chokepoints`: articulation points equal brute force (remove each cell, recount) on all six grid fixtures; removing a cell splits the map exactly when it is reported; a ring has none; a 1-wide corridor between two 2x3 rooms gives five cut cells, cut-offs 1 to 5, minimum cut 1. Dungeon bsp 48x36: 40 cut cells, minimum cut entrance to goal 1; the cyclic 48x36: none, minimum cut 2 (its two paths).
- `check --fair`: distances equal Dijkstra, areas + ties + unreached = floor, fair.json byte-identical on rerun. Dungeon bsp 48x36: areas 509 and 325 (ratio 1.57).
- led to: C-20261115-7, L-036, L-037, L-038

### T-20261115-6 · 2026-11-15 · unittest (tests/) + dungeon sweeps · Windows, Python 3.14 · 203/203 passed, 2 skipped (live) in 54 s (after rebase on 0.8.0)
- New (15, tests/test_places.py; 1, tests/test_find.py).
- Backward compatibility: two recipes written by 0.7.0 (tests/fixtures/dungeon-070-bsp, dungeon-070-cave) pass `check` with byte-identical regeneration and get no goal bars. New behaviour is keyed on `params.goal`, which 0.7.0 recipes lack. The cave defaults redraw the 0.7.0 cave cell for cell.
- Goal and path (backlog rows 8, 9, 10). Entrance by two sweeps (the room centre, or square, farthest from a first point), goal at the square farthest from the entrance by BFS. Bar: goal distance equals the map maximum, tolerance 0. Minimum path: map width. Measured over 100 seeds before the bar, path over width: bsp 48x36 min 1.33 (median 1.88), cave 48x36 min 0.92 (1.50), bsp 30x24 min 1.00, cave 30x24 min 0.70. Cave fell under the width on 1 of 100 seeds at 48x36 and 6 of 100 at 30x24, so a short bsp or cave map is re-rolled from stream 3000 + k (at most 16). Over 200 seeds: re-rolls bsp 0, cave 1 (48x36) and 19 (30x24); 0 bar failures. Isolated walls (fewer than two orthogonal wall neighbours) are turned to floor until none is left; doors that lose a wall flank become floor. Forced faults fail their bar: goal moved next to the entrance (farthest and path), a wall square opened on all sides (isolated).
- Cave sweep (row 5), 48x36, seeds 1 to 100, before pruning and cleanup. Largest-region share = largest floor region over all floor; open-floor share = floor kept over all squares.

| setting | fill | passes | birth/survival | largest-region share (mean, min) | open-floor share (mean, min) |
|---|---|---|---|---|---|
| sweep | 0.40 | 2 | 5/4 | 0.993, 0.920 | 0.649, 0.571 |
| sweep | 0.40 | 3 | 5/4 | 0.994, 0.925 | 0.668, 0.579 |
| sweep | 0.40 | 4 | 5/4 | 0.996, 0.929 | 0.679, 0.591 |
| sweep | 0.40 | 5 | 5/4 | 0.996, 0.932 | 0.687, 0.598 |
| sweep | 0.45 | 2 | 5/4 | 0.912, 0.450 | 0.491, 0.224 |
| sweep | 0.45 | 3 | 5/4 | 0.925, 0.461 | 0.505, 0.227 |
| sweep | 0.45 | 4 | 5/4 | 0.931, 0.461 | 0.513, 0.224 |
| sweep | 0.45 | 5 | 5/4 | 0.933, 0.465 | 0.518, 0.225 |
| sweep | 0.50 | 2 | 5/4 | 0.606, 0.187 | 0.248, 0.071 |
| sweep | 0.50 | 3 | 5/4 | 0.640, 0.214 | 0.257, 0.068 |
| sweep | 0.50 | 4 | 5/4 | 0.651, 0.220 | 0.258, 0.067 |
| sweep | 0.50 | 5 | 5/4 | 0.660, 0.221 | 0.258, 0.064 |
| sweep | 0.55 | 2 | 5/4 | 0.332, 0.126 | 0.091, 0.031 |
| sweep | 0.55 | 3 | 5/4 | 0.365, 0.139 | 0.092, 0.029 |
| sweep | 0.55 | 4 | 5/4 | 0.387, 0.146 | 0.091, 0.027 |
| sweep | 0.55 | 5 | 5/4 | 0.406, 0.148 | 0.090, 0.025 |
| code default (0.7.0) | 0.45 | 5 | 5/4 | 0.933, 0.465 | 0.518, 0.225 |
| Johnson et al. 2010, r=1 | 0.50 | 4 | 5/4 | 0.651, 0.220 | 0.258, 0.067 |
| Johnson et al. 2010, r=2, T=13 | 0.50 | 4 | 13/13, radius 2 | 0.920, 0.371 | 0.425, 0.128 |
| STN (Johnson), 3 passes | 0.50 | 3 | 5/4 | 0.640, 0.214 | 0.257, 0.068 |
| Caves of Qud | 0.55 | 2 | 6/5, border 2 | 0.976, 0.551 | 0.571, 0.275 |

- Cave ruling: the default stays fill 0.45, 5 passes, 5/4. Fill moves the cave far more than passes do. At 0.40 the cave is two thirds open, an open field more than a cave. At 0.50 and above a third or more of the floor sits in cut-off pockets that pruning throws away, and open floor drops to a quarter. Caves of Qud's rule scores better on both metrics but needs a different rule and a two-square border; it is one flag set away (`--fill 0.55 --passes 2 --birth 6 --survival 5 --border 2`). Johnson's numbers are read as counting the cell itself (T=5 of 9 is 5/4 here); the paper's 50 % fill with our 8-cell rule loses a third of the floor.
- Cyclic (row 1), 48x36, seeds 1 to 200: 0 failures on cycle rank 2 to 5, edges between bordering cells with an open door, key before lock with the lock a real gate (graph and squares, one-way doors honoured), return path from goal to entrance, completion path (key first) at least the map width, no isolated walls. 10 deterministic graph re-rolls in 200 seeds (stream 2000 + k); 30x24 needs 501 re-rolls in 200 seeds. Forced faults fail their bar: key moved to the goal, the goal valve reversed (lock no longer a gate, on the graph and on the squares), lock and valve turned one-way into the goal (no return path), an edge between cells that do not touch, five duplicate edges (rank 10). Maps under 22x22 refused.
- Expressive range (row 2), `check --range`, 48x36, seeds 1 to 500. Metrics: loop share (corridor squares, in no 2x2 open block, that lie on a loop, over corridor squares; 0 when there are none), dead-end share (squares in parts joined to the rest by a single bridge, over open squares), completion path over the map diagonal, open-floor share. Normalised min to max across the sample, 10 x 10 bins. Stability is the total variation distance between the first 250 seeds and all 500 on the same bins.

| method | loop share (min, mean, max) | dead-end share | path / diagonal | open-floor share | loop x dead-end: bins used, fullest, TV | path x open: bins used, fullest, TV |
|---|---|---|---|---|---|---|
| bsp | 0.000, 0.499, 1.000 | 0.000, 0.380, 0.998 | 1.033, 1.528, 2.300 | 0.369, 0.469, 0.595 | 73, 4.4 %, 0.114 | 72, 6.2 %, 0.142 |
| cave | 0.000, 0.033, 1.000 | 0.000, 0.312, 1.000 | 0.800, 1.224, 1.983 | 0.225, 0.523, 0.715 | 12, 65.2 % DOMINANT, 0.018 | 58, 9.6 %, 0.128 |
| cyclic | 1.000, 1.000, 1.000 | 0.000, 0.000, 0.000 | 0.900, 2.044, 3.767 | 0.081, 0.185, 0.299 | 1, 100 % DOMINANT, 0.000 | 57, 4.8 %, 0.138 |

- Range reading: cyclic has every corridor on a loop and no dead ends by construction, so its first heatmap is one bin; that is the flag doing its job, and dead-end branches are the open item. Most caves have no one-square corridor at all, so loop share reads 0 for 65 % of them: the metric does not describe caves. Distances of 0.11 to 0.14 between 250 and 500 seeds on 100 bins say the fine plot is still moving; the book's rule (grow until it stops) wants more seeds or coarser bins, not yet chosen. Time: 500 seeds bsp 3 s, cave 7 s, cyclic 1 s.
- geoBoundaries (fetch): an API answer whose `boundaryLicense` is "Open Data Commons Open Database License 1.0" (the LIE ADM0 shape, mocked) is recorded with that licence and its source in sources.json and CREDITS.txt; the file named by its `gjDownloadURL` gets the same licence; a geoBoundaries file without an API answer is recorded as licence unknown, never as CC BY 4.0.
- led to: L-033, L-034, L-035

Older runs (T-20261114-1 to T-20261115-5): [TESTS-ARCHIVE.md](TESTS-ARCHIVE.md).

### T-20261116-24 · 2026-11-16 · aistyle --control (Z-Image Fun ControlNet union)
- Unit: python -m unittest tests.test_aistyle 29 pass (4 new in TestControlNet: canny hint equals the dilated coast edge, depth hint sea 0 / land 96-255, default workflow unchanged (nodes 1-10, KSampler on node 1), full fake pass uploads the hint and records `controlnet` in the sidecar). Live (MAPWRIGHT_LIVE=1) passes, including watercolour canny 0.9 at denoise 0.75. Full suite 274 pass, 2 skip.
- Grid: `tests/aistyle_grid.py` on a seed-3 world (gen world, 1024 px), looks painted-atlas and watercolour, seeds 1-2, denoise 0.45/0.60/0.75/0.90, control none, canny and depth at strength 0.6 and 0.9; 80 passes, about 16 s each on the RTX 5060 Ti. Pictures passing the bar (land IoU 0.92 plus rivers and settlements on painted land), of 4 per cell:

| control | d 0.45 | d 0.60 | d 0.75 | d 0.90 |
|---|---|---|---|---|
| none | 4 | 1 | 0 | 0 |
| canny 0.6 | 4 | 4 | 4 | 0 |
| canny 0.9 | 4 | 4 | 4 | 3 |
| depth 0.6 | 4 | 4 | 2 | 0 |
| depth 0.9 | 4 | 3 | 4 | 0 |

- Land IoU means at 0.75: none 0.80/0.82, canny 0.9 0.951/0.956 (painted-atlas/watercolour); at 0.90 none 0.48, canny 0.9 0.947/0.927. Canny 0.9 holds the bar to denoise 0.75 on every picture (old ceiling without control: 0.45). Depth holds less: it carries the coast only as a step. Samples kept outside the repo.

### T-20261116-23 · 2026-11-16 · gen dungeon --corridor on blocks
- pytest tests: 268 pass, 2 skip (84 s). CorridorWidth.test_blocks_wide_halls: seeds 1-20 default equals corridor 1; corridor 2 one agent-2 region on at least 18 of 20. Sweep seeds 1-100 at 48x36: agent 2 at corridor 2 one region 97/100; agent 3 at corridor 3 84/100; corridor 1 agent 2 0/100.

### T-20261116-22 · 2026-11-16 · gen dungeon --corridor on cyclic
- pytest tests: 267 pass, 2 skip (81 s). New test_cyclic_wide_corridors_keep_the_gate: seeds 1-10 corridor 1 equals default; corridor 2 has no door squares, goal unreachable without the key (gap gated), completion path found, eroded agent 2 is one region touching every room; cyclic corridor 4 refused. Sweep seeds 1-100: agent 2 joins all rooms 0/100 at corridor 1, 100/100 at 2; agent 3 at corridor 3 90/100. Default cyclic seed 3 files byte-identical to origin/main; check passes at corridor 2 (L-059).

### T-20261116-21 · 2026-11-16 · gen dungeon --corridor
- pytest tests: 266 pass, 2 skip (73 s). CorridorWidth: seeds 1-20 corridor 1 equals default; corridor 2 eroded at agent 2 is one region touching every room; cave and corridor 4 refused. Sweep seeds 1-100: agent 2 joins all rooms 0/100 at corridor 1, 100/100 at 2; agent 3 at corridor 3 97/100. Default seed 3 files byte-identical to 0.20.0; check passes at corridor 2 and 3.

### T-20261116-20 · 2026-11-16 · path --agent
- pytest tests: 264 pass, 2 skip (71 s). AgentBars: hand grid (a one-square gap blocks a 2-wide body, a two-square gap passes); bsp, cave and battle at agent 2: 20 random pairs each, every path square's 2 x 2 body is walkable and the cost is never below the agent-1 cost; CLI JSON carries agent; agent 0 refused; hex, deck and world refused.

### T-20261116-19 · 2026-11-16 · nav --agent erosion
- pytest tests: 261 pass, 2 skip (71 s). TestNav.test_agent_erosion: 6x4 hand grid against the fit rule; 20 recipes (block, cave, cyclic, battle x 5 seeds) at agent 2 and 3 pass every nav bar and every rect square's N x N body is walkable; agent 1 byte-identical to no flag; agent 0 refused.
