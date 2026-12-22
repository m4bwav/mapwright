# Tests archive: mapwright

Runs moved out of [TESTS.md](TESTS.md) on 2026-11-16 (150-line budget). Newest first.

### T-20261222-25 · 2026-12-22 · unittest (tests/), one process per file, and rivers of six line maps · Windows · 692 passed, 2 skipped
- Pictures: the six in the fantasy style of T-20261222-24, river colour #46607a, lines of 1 to 2 pixels.
- Of the length read, 90 to 100 percent lies within 4 pixels of a river or a lake shore.
- Of the river length that no road or lake covers, 57 to 84 percent is read. Most of the rest lies under a name or a town, or is a stretch under 14 pixels.
- Lakes: 65 to 81 percent of the area on the three maps with lakes of more than 100 pixels, at most 10 pixels wrongly wet. Lakes under 40 pixels are not read (the other three maps).
- Leaving out short lines instead of letter edges was tried: a limit of 18 pixels lost up to 16 points of river length.
- The colour cannot part rivers from roads when both are drawn in the same ink, as in the ink-and-parchment style.
- led to: none

### T-20261222-24 · 2026-12-22 · unittest (tests/), one process per file, and line maps of six worlds · Windows · 691 passed, 2 skipped
- Pictures: worlds of seeds 1, 5, 9, 14, 20 and 23 in the fantasy and the ink-and-parchment style, 1000 pixels wide, with legend, title, compass and scale bar boxed. Truth is the mesh of each world. Lakes count as land.
- Land and sea agree on 97.3 to 99.3 percent of cells in the fantasy style and 98.2 to 99.7 percent in ink. Most of what is wrong is sea read as land, where a name lies across the coast.
- Coast cut at 25 places (ink style, seeds 1, 5, 20, 23): 97.8 to 98.6 percent with gaps of 4 pixels, 96.8 to 98.3 percent with gaps of 8. Noise of 12 grey levels: 98.4 to 98.8 percent.
- Rule for the gap: the land area leaps while a coast leaks and then holds. Asking for one step that holds failed on one case of 16 (15.2 percent wrong, seed 20, gaps of 8); two steps running passed all. Judging by the widest gap instead failed on one of 12, where two islands grew together.
- Islets: the insides of letters at sea measure up to 160 pixels, one 228. Of 46 real islands under 3000 pixels, 15 are under 170 and are lost. The limit for islands on a line map is 170 pixels at that size; `--min-px` moves it.
- The marking page was used in a browser on one of the pictures: two boxes, one click in the sea, import. No console errors.
- led to: none

### T-20261222-23 · 2026-12-22 · unittest (tests/), one process per file, and five real Azgaar maps · Windows · 685 passed, 2 skipped
- Files: the four test saves of the generator's own repository (1.112.1, 1.139.4, 1.143.1, 1.154.0; MIT) and a full JSON export made in the browser with 1.163.2, seed 123456789. They are not kept in this repository.
- Packed cells worked out from the grid: the number is right on all four maps that could be counted (7,462, 6,565, 7,227 and 4,343). Against the places in the JSON export 98.3 percent are exact and 99.8 percent lie within one cell; the furthest is 1.34 cells off. The rest are extra coast points of one grid cell in another order, which the save does not give.
- Rivers from cells against the drawn rivers of two saves (370 and 187 rivers): 99 percent of the points within 0.07 of a grid cell, and the other way round within 0.09.
- States from cells against the drawn states: the same on 99.5 and 98.9 percent of the land.
- Version 1.143.1 stores no river courses; its drawn rivers are used.
- 1.154.0 before and after: rivers computed, now 252 kept; no borders, now 96 realms; biomes computed, now kept.
- led to: none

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
- led to: none

### T-20261222-21 · 2026-12-22 · unittest (tests/), one process per file, and the marking page · Windows · 678 passed, 2 skipped
- A picture marked through the page (a boxed corner, two towns, one with a comma in its name, a mountain outline, a sea colour, a line of 60 km) and the command the page prints give the same bytes in every file. A line of 100 pixels for 60 km on a picture 500 pixels wide gives 300 km.
- Nine sets of bad marks (no name, unknown kind, outside the picture, two points for an outline, a line of no length, too much detail, a bad colour, a colour the picture does not have, not an object) are refused and leave no file. A wrong key is refused with 403.
- By hand in Chrome on a shaded map 1000 km wide: four boxes, a town, the scale bar, shaded relief. A line dragged along the bar gave 998 km. No errors in the console.

- Open: one single-process run (`discover`, the files from m, p and s) ended with one error whose text was not kept. Five repeats and the run by file were clean. One guess, a refused request closed before its body was read, did not show in 3,000 tries; the server now reads the body first anyway. Keep the log of a run, so the next one can be named.
- led to: none

### T-20261222-20 · 2026-12-22 · unittest (tests/), one process per file, and the drawing page · Windows · 675 passed, 2 skipped
- An edit sent by the page and the same edit typed give the same bytes in every file; undo gives back the bytes of the first folder, which is never written to.
- Eleven bad requests (no height, one point for a river, outside the map, unknown keys, 3,000 points, broken JSON) are refused and write nothing. Without the key of the page, with a wrong key or under another host name the answer is 403.
- By hand in Chrome: a range, a coast moved out by 15 km (one new town), a river uphill refused with its reason, undo. No errors in the console. On 5,929 cells Apply took about 2 seconds.
- led to: none

### T-20261222-19 · 2026-12-22 · unittest (tests/), one process per file, and symbols placed from an imported map · Windows · 670 passed, 2 skipped
- Eight held-out worlds drawn in the atlas style and imported. Share of the ground marked for mountains that is hill or mountain in the original (28 percent of the land is):

| Seed | 2 | 3 | 8 | 9 | 13 | 16 | 20 | 21 | mean |
|---|---|---|---|---|---|---|---|---|---|
| imported plainly | 0.14 | 0.21 | 0.36 | 0.17 | 0.36 | 0.39 | 0.51 | 0.29 | 0.30 |
| imported with `--shaded-relief` | 0.93 | 0.86 | 0.74 | 0.84 | 0.89 | 0.70 | 0.70 | 0.87 | 0.82 |

- So the option is only as good as the heights behind it. From a coast and rivers alone the peaks stand no better than by chance.
- Fill of the symbols: in three gallery pictures drawn again no pixel moved by more than 60 levels.
- led to: none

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
- led to: none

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
- led to: none

### T-20261222-16 · 2026-12-22 · unittest (tests/), one process per file, and realms grown from names · Windows · 663 passed, 2 skipped
- Eight worlds drawn in the atlas style without borders, six realms each. The names stand at the deepest point inside each realm, the capitals where they are. Share of the land in the right realm:

| True borders | capitals only (1.23.0) | names only | names and capitals |
|---|---|---|---|
| grown from the capitals by `gen realms` | 0.89 | 0.79 | 0.85 |
| wavy lines between six random points, capital = best town inside | 0.59 | 0.72 | 0.71 |

- The first row favours capitals: the truth was made that way. Worst cases with names and capitals: 0.71 and 0.62. No bar failed.
- led to: none

### T-20261222-15 · 2026-12-22 · unittest (tests/), one process per file, and legends read from pictures · Windows · 662 passed, 2 skipped
- Legends of 4 to 12 random colours in six layouts (plain, outlined, rounded, in rows, in two columns, touching) on a map with patches of the same colours. Tuned on 72 pictures; held out, 72 others with 552 swatches. Found with each channel within 6:

| Picture | PNG | JPEG 90 | JPEG 75 | JPEG 50 | scaled 1.6 | scaled 0.7 |
|---|---|---|---|---|---|---|
| found by itself | 545 | 507 | 308 | 110 | 520 | 545 |
| with a box around the legend | 548 | 543 | 471 | 356 | 546 | 548 |

- Colours reported that are in no swatch: 0 by itself, 7 over the six columns with a box.
- Of 109 gallery and test pictures, 24 were said to have a legend; 2 of those had none there (a hex map and an aerial photo).
- led to: none

### T-20261222-14 · 2026-12-22 · erosion after an edit, tried and left out · Windows · no code
- A range of 2,500 m raised on lowland of seeds 4, 7 and 23 at 12000 cells, then the erosion of the generator run again on the raised cells alone. Slope against drained area (log-log; ground cut by rivers has a clear negative slope):

| Seed | Generated mountains | Raised | Raised, 15 steps (as a new world gets) | 40 steps |
|---|---|---|---|---|
| 4 | -0.05 | -0.22 | -0.20 | -0.30 |
| 7 | -0.06 | -0.93 | -0.97 | -1.13 |
| 23 | -0.10 | -0.58 | -0.57 | -0.64 |

- 15 steps lower the range by 3 to 5 percent and leave the pattern as it is. A raised range already drains as well as a generated one, so no option was added.
- led to: C-20261222-14

### T-20261222-13 · 2026-12-22 · unittest (tests/), one process per file, and biomes read from colours · Windows · 656 passed, 2 skipped
- Worlds drawn in the atlas style at 1000 px with 9 to 11 biomes, imported at about 5000 cells, compared cell by cell with the nearest original cell. Tuned on seeds 1, 4 and 7; held out:

| Seed | 2 | 3 | 8 | 9 | 13 | 16 | 20 | 21 | mean |
|---|---|---|---|---|---|---|---|---|---|
| biomes computed | 0.46 | 0.44 | 0.35 | 0.42 | 0.47 | 0.58 | 0.60 | 0.38 | 0.46 |
| `--biome-colours` | 0.79 | 0.76 | 0.74 | 0.77 | 0.80 | 0.80 | 0.82 | 0.70 | 0.77 |
| height correlation without | 0.02 | 0.09 | 0.34 | 0.05 | 0.31 | 0.18 | 0.23 | 0.31 | 0.19 |
| height correlation with painted rock as a mark | 0.57 | 0.67 | 0.65 | 0.51 | 0.81 | 0.23 | 0.74 | 0.72 | 0.61 |

- The largest confusion is cold desert read as tundra: their colours lie 19 apart, less than the hillshade moves them.
- led to: none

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
- led to: none

### T-20261222-11 · 2026-12-22 · unittest (tests/), one process per file, and the gyre model · Windows · 653 passed, 2 skipped
- Closed basin against the exact solution, largest error over the largest value: 0.079 at 30 cells, 0.047 at 60, 0.034 at 90.
- The Earth at 3 degrees, 18 named currents written down with their directions before the first run: 17 right. Wrong: the flow through Drake Passage. A first run gave 16, on a coast that was missing Eurasia through a fault in the reader, and is not counted.
- Direction at the coast against the arrows of `--currents`, 22 worlds, about 1,555 arrows: 0.70, 0.69 and 0.69 with 45, 60 and 75 cells across, 0.56 to 0.77 by world at 60. The answer does not hang on the grid.
- led to: none

### T-20261222-9 · 2026-12-22 · unittest (tests/), one process per file, and a list of places read by eye · Windows · 647 passed, 2 skipped
- One atlas map at 1000 px with six kingdoms; 6 realms, 22 towns, 2 ranges and a sea written down by eye. All 22 towns landed within 8 px of the given point, all six realms took their name, and the ranges and the sea took theirs. One range was first given 85 px off by mistake, and the command listed it as not found.
- led to: none

### T-20261222-8 · 2026-12-22 · unittest (tests/), one process per file, and borders read from pictures · Windows · 645 passed, 2 skipped
- Worlds of 5041 cells with 6 realms, drawn in the atlas style at 1000 px, imported at 8100 cells and matched realm to realm. Share of the land in the right realm. The setting was tuned on seeds 1, 4, 5, 7, 11, 12, 23 and 31; the seeds below were not used for it.

| Seed | 2 | 3 | 6 | 8 | 9 | 10 | 13 | 14 | 15 | 16 | 17 | 18 | mean |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| no border colour | 0.63 | 0.80 | 0.47 | 0.69 | 0.73 | 0.69 | 0.55 | 0.54 | 0.64 | 0.58 | 0.57 | 0.58 | 0.62 |
| `--border-colour`, `--tol` 40 | 0.90 | 0.90 | 0.84 | 0.98 | 0.87 | 0.92 | 0.89 | 0.73 | 0.77 | 0.98 | 0.99 | 0.58 | 0.86 |

- `--tol` 55 picks up more of the thin line: mean 0.89, worst 0.73, on the same seeds.
- Only maps drawn by this tool were tried. A border drawn in the colour of a road or a label will not separate from it.
- led to: none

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
- led to: none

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
- led to: none

### T-20261222-5 · 2026-12-22 · unittest (tests/), one process per file, and a sweep of pictures · Windows · 637 passed, 2 skipped
- Finder tuned on worlds 1, 4, 11 and 12 pictures in a second drawing style; the numbers below are from worlds and pictures it was not tuned on.
- Fantasy style, worlds 5, 7, 12, 23, 31: 39 to 97 finds per 1000 px picture, 0 to 2 of them wrong, 32 to 39 percent of the peaks. At 2000 px 56 to 69 percent, 0 to 12 wrong, mostly hill arcs.
- Second style (bare carets, wobbly pen, half black, filled; seven fonts; roads), 16 pictures: 24 to 78 percent of the peaks, 0 to 5 wrong.
- False alarms on pictures without peaks: 3 of 78, four finds each, from zigzag roads, coasts and star-chart lettering.
- Marked ground (reach 12 units): 72 to 82 percent of the real mountain ground, 84 to 89 percent of it right.
- Heights of eight fantasy maps imported again (sea recoloured blue), without and with the finder: r 0.22 to 0.52 and 0.70 to 0.82; mean error 486 to 976 m and 323 to 759 m. Better on 8 of 8.
- led to: none

### T-20261222-4 · 2026-12-22 · unittest (tests/), one process per file · Windows · 634 passed, 2 skipped
- A region, a realm map and a plate map of a world: `remake` changes nothing while the world is the same, and after an edit each passes `check`. The remade region is byte for byte the one a new `zoom` of the edited world gives.
- led to: none

### T-20261222-3 · 2026-12-22 · unittest (tests/), one process per file · Windows · 633 passed, 2 skipped
- An outline and a point from one GeoJSON file give the same 8 files, byte for byte, as the same two edits typed.
- led to: none

### T-20261222-2 · 2026-12-22 · unittest (tests/), one process per file · Windows · 632 passed, 2 skipped
- A 16-bit heightmap of 512 by 512 (metres), equirectangular to conic and back: `nearest` 0 of 262,144 heights changed, read from the written files; `smooth` mean 0.45 m, 232 m at most. With and without numpy the heights differ by 1 step at most.
- `--avoid` on a road 6 pixels wide through a mountain area: more than 10 peaks stood on it before, 0 after.
- led to: none

### T-20261222-1 · 2026-12-22 · unittest (tests/), one process per file · Windows · 631 passed, 2 skipped
- An empty list of edits: every file but the recipe byte for byte the same, for 2 generated worlds and 4 imports. Water computed again from the same ground: 0 of 5,041 to 16,129 cells differ.
- 139 random edits over 17 worlds (12 generated, 5 imported), 7 to 9 in a row on each: raise and lower 300 to 2,500 m, land, sea, coasts moved by 10 to 40 units, rivers led to a random point. 0 failed bars in `check`, the new one included. Undoing them all gave every first file back, byte for byte, in 17 of 17. River lines that ended higher than they began were refused.
- A bay filled on a world of 12,100 cells: 237 cells of ground changed, 36 of 36 towns stayed, 28 roads stayed and 7 changed, 71 names stayed.
- Speed: about 1 s for an edit on 5,000 cells, 4 s on 16,000.
- led to: none

### T-20261221-10 · 2026-12-21 · unittest (tests/), one process per file · Windows · 619 passed, 2 skipped
- Fitted plates against hidden ones. A generated world grows from 12 plates that the fit never reads. Score: F1 of the fitted closing boundaries against the true ones that left mountains on land. Chance: the plates of six other seeds.
  - Settings chosen on seeds 1 to 6: 0.48 within 40 units of 1000 (chance 0.23), 0.65 within 70 (0.38).
  - Seeds 11 to 22, measured once after the settings were frozen: 0.44 (0.19) and 0.60 (0.34).
  - The same worlds imported from a picture without heights: seed 11 0.37 (0.21) and 0.50 (0.35), seed 23 0.18 (0.17) and 0.37 (0.30). That is near chance.
  - With the mountains marked by colour: seed 11 0.54 and 0.69, seed 23 0.48 and 0.66.
- Bar in `check`, high ground nearer to closing boundaries than all land: held in 160 of 160 runs (12 generated worlds, 8 imports, 2 seeds; 2, 3, 5 and a free number of plates). With a free number the high ground is within 100 units in 41 to 100 percent, all land in 22 to 89.
- Land that runs off the frame is filled within 1.2 percent of the frame for a half, a band, two corners, an inner sea and an island.
- Speed: 0.2 to 0.7 s for a map of 5,000 to 16,000 cells.
- led to: none

### T-20261221-9 · 2026-12-21 · unittest (tests/), one process per file · Windows · 611 passed, 2 skipped
- Equidistant conic: x 0.2952057, y 0.2424021 on Snyder's worked example (1987 p.298). There and back under 1e-9 degrees for five pairs of parallels.
- Pictures, `--sample nearest`, a noise picture where every pixel differs: 0 pixels changed there and back for equirectangular to conic, azimuthal equal-area, Web Mercator, Mollweide and Equal Earth over a region, for conic to equirectangular, and for a whole world to the conic. Same result with and without numpy.
- Pictures, `--sample smooth`: a drawn map with labels, 1000 by 1000, to a conic and back: mean error 0.82 of 255, 38 at most. From that conic to equirectangular and back: 0.23 and 9. A planet texture of 1024 by 512 to the conic: 0.00 and 1.
- Whole worlds with `nearest`, 1024 by 512, centred on 100 east: at most 0.2 percent of the pixels changed on Lambert azimuthal, Mollweide, Robinson and Equal Earth, where a line is squeezed into a point or the size was held to 40 megapixels.
- Vector files: every vertex within 1e-7 m of `project` for the single point, and back within 1e-9 degrees. Robinson within 5e-5, as for points.
- Speed: 40 megapixels take 16 s with `nearest` and 30 s with `smooth`, the way back included. Without numpy about 12 s for each megapixel.
- led to: none

### T-20261221-8 · 2026-12-21 · unittest (tests/), one process per file · Windows · 592 passed, 2 skipped
- Sub-hex lattice: for every ratio from 2 to 12, flat and pointed, each large hex owns exactly ratio squared small ones, with no gap, no overlap and no number used twice.
- Shared sides: 587 child maps of one hexcrawl (ratios 2, 5, 6, 12) hold 1,162 small hexes seen on a second map, 0 differ. Blocks of neighbouring child maps of a world agree the same way.
- Hexcrawl parent: the parent's terrain keeps 0.80 of the hexes it owns, to the nearest whole hex.
- World parent, seed 11, 50 km hexes: largest gap between a land share on the child map and in the world's own cells was 0.302 at ratio 3, 0.162 at ratio 6 and 0.106 at ratio 12, with means of 0.057, 0.034 and 0.022 (the worse of worlds with the default cells and 20,000). The bar is 0.9 / sqrt(the smaller of cells and small hexes) + 0.04. A low ratio is a coarse sample.
- led to: none

### T-20261221-7 · 2026-12-21 · unittest (tests/), one process per file · Windows · 583 passed, 2 skipped
- Hex grid: 8,000 random points on four grids (flat and pointed, even and stretched scale) all lie inside the hex they are given. Every hex has six neighbours at the stated size to 1e-9. Layout and numbers equal those of `gen hexcrawl`. Every number read back from the drawing sits in its own hex.
- A picture from 40 to 60 degrees north with `--hexes 50mi`: the six neighbours of a hex near 50 degrees lie 50 miles away by geodesic, within 0.5 percent.
- On a world the drawing without the hex lines equals the one made without `--hexes`, byte for byte.
- led to: none

### T-20261221-6 · 2026-12-21 · unittest (tests/), one process per file · Windows · 572 passed, 2 skipped
- `render PICTURE` on an 800 x 600 test map with three coloured areas, a label and a river: every peak, hill and tree has its foot in its own area (2 px), none stands on the label or the river, the embedded picture equals the file byte for byte, and two runs give the same bytes. Areas given as a colour, a box and a `trace` file give peak counts within 15 percent of each other.
- Seeds 7 and 11 in the fantasy, limned and topographic styles: the SVG equals the one from 1.9.0 byte for byte.
- A 1200 px map takes about 2 s as a PNG.
- led to: none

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
- led to: C-20261221-5

### T-20261221-4 · 2026-12-21 · unittest (tests/), one process per file · Windows · 558 passed, 2 skipped
- How far the analysis of an import agrees with the original: worlds of seeds 4, 7, 11, 23 at 16000 cells, exported without their towns and imported again. Koppen classes are compared cell by cell with the nearest original cell. A town matches when an original lies within 17.5 km, half the least spacing; a random dry spot does so 7 to 17 percent of the time.

| Input | Koppen group same | Koppen class same | New towns on an old site | Old cities and towns with a new one within 35 km | Currents found again, same kind |
|---|---|---|---|---|---|
| heights and lines | 88 to 91 % | 80 to 83 % | 64 to 72 % | 95 to 100 % | 86 to 100 % |
| lines only | 53 to 68 % | 29 to 38 % | 42 to 55 % | 74 to 97 % | 86 to 100 % |
| colour picture | 53 to 67 % | 30 to 39 % | 49 to 57 % | 79 to 86 % | 82 to 100 % |

- Without heights the climate is 5 to 8 degrees too warm on average: the placeholder land averages 150 to 200 m, the original 880 to 1,420 m. Inferring heights is wishlist W6.
- Bars set from this for maps with heights, at 6000 cells: group 85 %, class 72 %, currents 85 %, cities and towns 90 %, new towns on an old site 50 %.
- led to: none

### T-20261221-3 · 2026-12-21 · unittest (tests/), one process per file · Windows · 549 passed, 2 skipped
- `import` of 14 real One Page Dungeon exports (versions 1.1.1 and 1.2.4b) and 2 real city exports (0.12.3, one on a coast with a castle, one on a river), not kept here: no failing check bar on any. The floor squares equal the squares of the export on all 14, apart from the corners cut from round rooms. All 939 buildings keep their coordinates exactly.
- One of the 14 has two passages side by side with only a wall line between them. The line is kept for drawing and for Universal VTT; `path` moves by squares and does not see it.
- led to: none

### T-20261221-2 · 2026-12-21 · unittest (tests/), one process per file · Windows · 543 passed, 2 skipped
- `import` of a finished picture: world seed 7 rendered in the topographic style with labels, roads, legend, title, scale bar and north arrow (1000 px). Land and sea agree on 93.1 percent of cells, 96.0 with the four boxes ignored. 76.6 percent of the original river cells are found, 62.6 percent of the imported ones match; lettering and roads cut the rivers.
- led to: none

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
- led to: C-20261221-1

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
- led to: L-072

### T-20261116-32 · 2026-11-16 · gen system --companion (Holman-Wiegert)
- Formula check: mu 0.5, e 0, a_b 20 AU gives 5.48 AU (the notes' 9.2 AU was the mu = 0 term). test_companion_limit: q 1, 20 AU, e 0 keeps every apoapsis within 5.48 AU and passes; a planet moved to 6 AU fails the bar; random companions on seeds 1-10 pass. Seeds 1-200 random: 1147 of 1311 planets kept.
- led to: L-076

### T-20261116-31 · 2026-11-16 · gen system orbit record, temperature, lock, eccentricity
- pytest -q full suite: 277 passed, 2 skipped (before: 272 passed, 2 skipped). New TestOrbitPhysics: Kepler 4 AU / 1 sun 8.0 yr, 1 AU / 0.25 sun 2.0 yr; solar day 23.934 h with 365.256 d gives 24.00 h; T_eq Earth 254.6 K, +33 K about 288 K; lock time Earth 1 AU over 10 Gyr, 0.05 AU / 0.2 sun under 1 Gyr; physics lock flag equals the locked texture on seeds 1-10 (M star).
- Default bytes: seeds 1-3 before and after, map.svg, orbits.svg, names.json, recipe.json identical; old system.json fields equal.
- Sweep seeds 1-200 (default, --lock physics, --companion random): 0 bar failures; rocky planets locked 142 (distance) vs 415 (physics), agree 489/792; largest e 0.18; 11 systems with no HZ planet; HZ planets' mean temperature 218-317 K, median 263 K.
- led to: L-075, L-074, L-073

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
- led to: C-20261116-17, L-061

### T-20261116-23 · 2026-11-16 · gen dungeon --corridor on blocks
- pytest tests: 268 pass, 2 skip (84 s). CorridorWidth.test_blocks_wide_halls: seeds 1-20 default equals corridor 1; corridor 2 one agent-2 region on at least 18 of 20. Sweep seeds 1-100 at 48x36: agent 2 at corridor 2 one region 97/100; agent 3 at corridor 3 84/100; corridor 1 agent 2 0/100.
- led to: C-20261116-16, L-060

### T-20261116-22 · 2026-11-16 · gen dungeon --corridor on cyclic
- pytest tests: 267 pass, 2 skip (81 s). New test_cyclic_wide_corridors_keep_the_gate: seeds 1-10 corridor 1 equals default; corridor 2 has no door squares, goal unreachable without the key (gap gated), completion path found, eroded agent 2 is one region touching every room; cyclic corridor 4 refused. Sweep seeds 1-100: agent 2 joins all rooms 0/100 at corridor 1, 100/100 at 2; agent 3 at corridor 3 90/100. Default cyclic seed 3 files byte-identical to origin/main; check passes at corridor 2 (L-059).
- led to: C-20261116-15, L-059

### T-20261116-21 · 2026-11-16 · gen dungeon --corridor
- pytest tests: 266 pass, 2 skip (73 s). CorridorWidth: seeds 1-20 corridor 1 equals default; corridor 2 eroded at agent 2 is one region touching every room; cave and corridor 4 refused. Sweep seeds 1-100: agent 2 joins all rooms 0/100 at corridor 1, 100/100 at 2; agent 3 at corridor 3 97/100. Default seed 3 files byte-identical to 0.20.0; check passes at corridor 2 and 3.
- led to: C-20261116-14

### T-20261116-20 · 2026-11-16 · path --agent
- pytest tests: 264 pass, 2 skip (71 s). AgentBars: hand grid (a one-square gap blocks a 2-wide body, a two-square gap passes); bsp, cave and battle at agent 2: 20 random pairs each, every path square's 2 x 2 body is walkable and the cost is never below the agent-1 cost; CLI JSON carries agent; agent 0 refused; hex, deck and world refused.
- led to: C-20261116-13

### T-20261116-19 · 2026-11-16 · nav --agent erosion
- pytest tests: 261 pass, 2 skip (71 s). TestNav.test_agent_erosion: 6x4 hand grid against the fit rule; 20 recipes (block, cave, cyclic, battle x 5 seeds) at agent 2 and 3 pass every nav bar and every rect square's N x N body is walkable; agent 1 byte-identical to no flag; agent 0 refused.
- led to: C-20261116-12

### T-20261116-18 · 2026-11-16 · pytest (python -m pytest -q tests) after row 4, region chunks · Windows · 260 passed, 2 skipped (live) in 74 s
New TestGen cases: `gen region --chunk 1,1` twice gives byte-identical files; recipe carries place (world_seed, chunk, chunk_km) and seed = `place_seed(7, "region", "1,1@250")`; same window via --window keeps seed 7 and a different mesh; `check` on the chunk has no FAIL (zoom bars vs parent); bad chunks exit. Default world, region and zoom outputs for seed 7 diffed byte-identical against origin/main. No existing expectation changed.
- led to: C-20261116-11

### T-20261116-17 · 2026-11-16 · pytest (python -m pytest -q tests) after row 4, per-place seeds · Windows · 258 passed, 2 skipped (live) in 81 s
New TestPlaceSeeds: `place_seed` pinned and stable; `gen system --sector-seed 7 --hex H` byte-identical to `gen sector --seed 7 --systems` systems/H for three hexes (system.json, names.json, recipe.json, map.svg, orbits.svg); default sector writes no systems/. No existing expectation changed.
- led to: C-20261116-10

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

### T-20261116-13 · 2026-11-16 · before/after output comparison for the port flag (seed 7, 1600 cells, raster 64) · Windows, Python 3.14 · identical apart from the new field
- map.svg, mesh.json, names.json, heights.png, heights.pgw, sources.json byte-identical; features.geojson and recipe.json equal once `port` and `ports` are removed. 39 of 48 settlements are ports on this small map.
- led to: L-057

### T-20261116-12 · 2026-11-16 · pytest (python -m pytest -q) after row 21, ports only on open coast · Windows, Python 3.14 · 244 passed, 2 skipped (live) in 81 s
- New tests/test_ports.py (5): enclosed sea is not open; child with no border sea inherits the parent's mask (and stays closed when the parent says enclosed); every world and child settlement's port flag equals "touches open sea", lakeshore-only towns are never ports, recipe `ports` matches; bar 14 passes on world and child and fails when an inland town is flagged; same seed byte-identical. Bar counts in test_mpw.py moved 13 to 14 and 16 to 17.
- led to: L-055, L-056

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

### T-20261116-7 · 2026-11-16 · skill eval trigger-projection, `claude -p --plugin-dir` (sonnet) · Windows · 3/3 passed
- Prompt: projection choice for Antarctica plus projecting three points. mapwright fired in 3 of 3 runs, so the description change did not undertrigger it.
- led to: none

### T-20261116-6 · 2026-11-16 · unittest (tests/) · Windows · 241 passed, 2 skipped (after merging origin/main)
- New: battle title/legend outside the grid (square + hex, 3 seeds), treasure on a floor cell inside its room (cyclic --branches 2/4/8, 40 seeds each), legend CLI on battle and dungeon recipes. Battle render PNG rendered twice: same md5.
- led to: L-044, L-045, L-046

### T-20261116-5 · 2026-11-16 · skill evals after shortening the description to 1,007 characters · 10/10 runs
- `python evals/run.py`: trigger-find-place 3/3; trigger-read-gpx, trigger-path, trigger-export 1/1 each; four decoys 0 fired (1 run each). Pytest 233 pass, 2 skip on the merged branch.
- led to: C-20261116-4

### T-20261116-4 · 2026-11-16 · skill evals, `python evals/run.py` (`claude -p --plugin-dir`, sonnet, other installed plugins present) · Windows · 38/38 runs passed
- L-042 description edit (find phrase names OpenStreetMap or Overpass data with its licence; example 'which projection for a world map' swapped for 'find OpenStreetMap data for this area and its licence'; 'projects points' dropped from the list): trigger-find-place 3/3, then decoys 4/4 not fired (one run each).
- Body trim (SKILL.md 24,508 -> 8,748 bytes; per-verb detail moved verbatim to references/cli-read-write.md, cli-find.md, cli-generate.md, cli-render.md, cli-export.md), then the whole suite with each case's run count: triggers 8/8 at 3 of 3 (find-place 3/3 again, so 6/6 after the edit); decoys 4/4 at 0 of 3 (evergreen-map, chartwright, polywright-capture, pixelwright fired or nothing); action-gen-dungeon evidence exit 0; action-export-vtt evidence exit 0.
- Each run in a fresh temp folder with copies of scripts/ and tests/fixtures/. Trigger runs capped at 3 turns. Unittest: 220 pass, 2 skip.
- not covered: interactive loop, second OS, repeated action runs, whether the moved detail is read when needed (actions passed, so the pointers held for dungeon and dd2vtt).
- led to: L-042 closed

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

### T-20261115-5 · 2026-11-15 · unittest (tests/) + aistyle grid on a real server · Windows, Python 3.14, Chrome 157, ComfyUI 0.44.2, Z-Image Turbo (bf16) on an RTX 5060 Ti 16 GB · 188/188 passed, 2 skipped (live) in 43 s
- New (24 and one live test, tests/test_aistyle.py; the HTTP layer and the SVG rasteriser are faked, so no GPU, network or browser): looks and template; slots keep their types; workflow hash stable and seed-sensitive; denoise step grid; model size; a swapped model marks the licence unstated; `render_parts` joins to the byte-identical render in all six styles; the control picture has no text, circles, legend, scale bar or north arrow; dry run writes the control PNG and workflow and makes no HTTP call; a full faked pass calls stats, upload, prompt, history, view in that order and writes picture, raw styled picture and sidecar (model, licence class, look, prompt, seed, denoise, steps, workflow hash, tool version, numbers; no server address); the check bar passes, fails on a swapped picture (sha256) and on a picture shifted 9 px (land IoU), skips when the picture is gone, and is absent with no sidecar; server errors (400 on queue, an execution error, a timeout) and a missing host are plain messages; doctor without a host makes no call; no LAN address in any public file.
- Label bars on a styled picture: the code-set layer of the composite (labels, rivers, legend, scale bar, north arrow) equals the labelled render's layer line for line in atlas and ink-and-parchment, and `label_bars` gives the same result for both, so bars 14 and 15 (no overlap, none cut by the edge) hold by construction. The OCR read-back bar stays skipped: tesseract is not installed here; the reason is printed, never a pass.
- Live (`MAPWRIGHT_LIVE=1` and a server in `MAPWRIGHT_COMFYUI`): one real pass, painted-atlas, seed 1, denoise 0.45, bar passed (land IoU 0.9572); `check` on that folder showed bar 17 PASS and, for a second picture made at 0.65, bar 18 FAIL (IoU 0.8997). Passed 2026-11-15.
- Grid (tests/aistyle_grid.py): 72 pictures at 1024 x 1024, 9 steps, cfg 1, res_multistep, simple. World seed 7 (16k cells, 81 settlements, 22 lakes, 1941 river samples): 4 looks x seeds 1, 2, 3 x denoise 0.35, 0.45, 0.55, 0.65 (48). World seed 23 (52 settlements): 4 looks x 3 seeds x 0.45, 0.55 (24). Both worlds pooled below; the denoise that runs is steps / int(steps / typed).

| Look | Denoise typed (as run) | Pass | Land IoU min / mean / max | Coast within 3 px | Settlements on painted land, min | Rivers on painted land, min | Lakes the model kept | River lines the model kept (noise floor) |
|---|---|---|---|---|---|---|---|---|
| ink-and-parchment | 0.35 (0.36) | 3 of 3 | 0.9435 / 0.9612 / 0.9707 | 0.92 | 0.9877 | 0.9974 | 0.56 | 0.78 (0.01) |
| ink-and-parchment | 0.45 (0.45) | 6 of 6 | 0.9250 / 0.9442 / 0.9619 | 0.87 | 0.9615 | 0.9948 | 0.09 | 0.54 (0.02) |
| ink-and-parchment | 0.55 (0.5625) | 0 of 6 | 0.8728 / 0.8999 / 0.9138 | 0.68 | 0.9383 | 0.9861 | 0.02 | 0.22 (0.03) |
| ink-and-parchment | 0.65 (0.692) | 0 of 3 | 0.7301 / 0.7442 / 0.7599 | 0.35 | 0.7160 | 0.9567 | 0.03 | 0.13 (0.04) |
| painted-atlas | 0.35 (0.36) | 3 of 3 | 0.9638 / 0.9681 / 0.9732 | 0.91 | 1.0000 | 0.9969 | 0.79 | 0.60 (0.10) |
| painted-atlas | 0.45 (0.45) | 6 of 6 | 0.9526 / 0.9591 / 0.9697 | 0.90 | 0.9615 | 0.9964 | 0.65 | 0.42 (0.09) |
| painted-atlas | 0.55 (0.5625) | 4 of 6 | 0.9226 / 0.9344 / 0.9447 | 0.78 | 0.9136 | 0.9856 | 0.43 | 0.27 (0.09) |
| painted-atlas | 0.65 (0.692) | 0 of 3 | 0.8667 / 0.8760 / 0.8914 | 0.47 | 0.8889 | 0.9820 | 0.35 | 0.20 (0.11) |
| satellite | 0.35 (0.36) | 3 of 3 | 0.9495 / 0.9547 / 0.9583 | 0.83 | 0.9877 | 0.9959 | 0.88 | 0.54 (0.14) |
| satellite | 0.45 (0.45) | 6 of 6 | 0.9244 / 0.9419 / 0.9527 | 0.79 | 0.9423 | 0.9956 | 0.76 | 0.41 (0.14) |
| satellite | 0.55 (0.5625) | 2 of 6 | 0.9024 / 0.9204 / 0.9342 | 0.72 | 0.8846 | 0.9890 | 0.63 | 0.34 (0.18) |
| satellite | 0.65 (0.692) | 0 of 3 | 0.8919 / 0.8954 / 0.8997 | 0.49 | 0.8148 | 0.9701 | 0.11 | 0.31 (0.26) |
| watercolour | 0.35 (0.36) | 3 of 3 | 0.9771 / 0.9797 / 0.9810 | 0.98 | 1.0000 | 0.9948 | 0.83 | 0.51 (0.01) |
| watercolour | 0.45 (0.45) | 6 of 6 | 0.9596 / 0.9660 / 0.9736 | 0.94 | 0.9423 | 0.9938 | 0.69 | 0.39 (0.01) |
| watercolour | 0.55 (0.5625) | 5 of 6 | 0.9389 / 0.9465 / 0.9547 | 0.82 | 0.9231 | 0.9902 | 0.40 | 0.18 (0.02) |
| watercolour | 0.65 (0.692) | 0 of 3 | 0.8875 / 0.8930 / 0.8982 | 0.54 | 0.8642 | 0.9706 | 0.35 | 0.12 (0.03) |

- How it is measured. Truth: the recipe's own land mask rastered at the picture's size, with lake polygons and a 3 px band round every river left out, because lakes and rivers are redrawn in code. Styled picture: land or sea by colour alone, from a 15-bit colour table trained on that picture's pixels at least 12 px from the true coast, then a 3x3 close and open. IoU = land in both / land in either. The clean render scores 0.972 to 0.988 on the same measure (its coast line and anti-aliasing cost the rest). Cross-check with the fixed water rule of `read`: within 0.02 of the table on the three blue-sea looks at denoise 0.45 and below, and useless on ink-and-parchment (0.26 to 0.41 on the clean render), which is why the table is used (L-030).
- Bars, set from the table: land IoU >= 0.92 (worst picture at 0.45 or below: 0.9244; best at 0.65: 0.8997); code-set rivers with painted land within 3 px >= 0.98 (worst at 0.45 or below: 0.9938); settlements with painted land within 3 px >= 0.94 (worst at 0.45 or below: 0.9423, 3 of 52). Passing all three: 12 of 12 at 0.35, 24 of 24 at 0.45, 11 of 24 at 0.55, 0 of 12 at 0.65. Denoise ceiling: 0.45 typed, which runs as 0.45; the next grid value tried, 0.55 (runs as 0.5625), fails more than half. The IoU and settlement bars sit close under the worst 0.45 picture, so another world can fail at 0.45 now and then: change the seed or lower the denoise, do not loosen the bar.
- Rivers, said plainly: the model does not keep them. Share of visible river samples where the styled picture still has the clean render's line (a third of its centre-minus-sides colour vector within 3 px): 0.51 to 0.78 at 0.35, 0.39 to 0.54 at 0.45, 0.18 to 0.34 at 0.55, with a noise floor of 0.01 to 0.03 on ink and watercolour and 0.09 to 0.26 on atlas and satellite, where texture passes the test by chance. Lakes fare the same (0.09 to 0.76 kept at 0.45). So there is no river-survival bar on the model's picture: rivers and lakes are set in code on top (L-028), which makes them exact, and the bar that remains is that they sit on painted land.
- What the eye sees: at 0.45 and below the result is a light repaint of the code render (texture, softer relief, paper). The heavily painted pictures are the 0.65 ones, and they redraw the coast. A stronger look needs a control image as a second hold (not built).
- Timings: control render 2 s (browser), server 13 to 17 s per picture warm (31 to 91 s for the first, model load), recipe masks 0.7 s, measure 0.5 s per picture, composite 2 s.
- led to: L-028, L-029, L-030, L-031, L-032

### T-20261115-4 · 2026-11-15 · unittest (tests/) + export sweep · Windows, Python 3.14, Chrome 157 · 163/163 passed, 1 skipped (live) in 38 s
- New (32, tests/test_export.py). Each proof reads the written file with code that does not share the writer's arithmetic.
- Heightmaps (world 128 px raster, region 100 x 60): Unity RAW 129 and 513 (file size N x N x 2 bytes, values 0 to 65535), Unreal PNG 253 and 1009, Godot R16 and 16-bit PNG, Roblox 8 and 16 bit. Bar: read-back height within one quantisation step of the recipe height after the stated bilinear resample. Measured: half a step in every case (worst 0.5 steps over 8 seeds x world and region x 6 targets; step 0.13 m at 16 bit over an 8.4 km range, 33 m at 8 bit). At the recipe's own size the Godot export is the identity. Sizes outside the engine's list are refused (512 for Unity, 1000 for Unreal, 5000 for Roblox). The first RAW row is the recipe's north row and `--flip` reverses the rows (asymmetric map). Unreal's Z scale and Z location put values 0 and 65535 back on min and max within 1 cm. Roblox colormap: every pixel is a material colour, same size as the heightmap, Mud pixels match the below-sea-level count within 3 percent.
- Tiled: dungeon, square battle (base64 + zlib, 16 px tiles) and a 2-deck ship parse; layer size equals the grid; every gid is 0 or in the tileset, whose image is columns x tile wide; floor cells equal the recipe's as a set and every row decodes to the recipe's symbols; wall and door object counts equal the recipe's; the CSV equals local ids with -1 for empty. Forced failures fail their bar: a floor tile turned to wall, gid 99, a short layer, an object outside the map, broken JSON; a flip bit on a gid is masked and passes. Hex and world recipes refused.
- Deck plans to Universal VTT: one file per deck, pixels_per_grid 50, image 40 x 21 squares x 50 px, a portal on every door square and one light per room; a door end moved 0.4 squares fails. All Universal VTT exports (dungeon, battle, 2 decks): colours match ffRRGGBB, every portal closed, no wall segment under a portal; an RRGGBBAA colour, a 6-digit colour, an open portal and a wall laid on a door each fail the new bar.
- Hex battle PNG: same canvas as map.svg (2050 x 1415 px at 100 px hexes), all 320 hex centres carry their cell's colour, 6 or fewer flat colours.
- Mesh: 33 x 33 samples give 1089 vertices and 2048 faces, all indices valid, vertex heights within 0.001 m of the resample, faces counter-clockwise from above, 128 open rim edges. With a base: 1218 vertices, 2432 faces, every edge shared by exactly two faces and crossed once each way, Euler characteristic 2, positive volume, lowest top point 2.000 mm above the bottom, longer side 100.000 mm. Removing a face gives 3 open edges; flipping one gives 3 same-way edges. Manifest sha256 equals the file's.
- Print: A4 with 3 mm bleed gives a 2551 x 3579 px PNG (exactly 216 x 303 mm at 300 dpi) and a PDF whose MediaBox is 612.283 x 858.898 pt; Letter landscape 792 x 612 pt; 150 x 100 mm with 2 mm bleed at 127 dpi gives 770 x 520 px. Bar: PNG exact, MediaBox within 0.5 pt. Measured over 60 PDFs (10 papers x 3 bleeds x 2 orientations): worst MediaBox and TrimBox difference 0.0001 pt after the box rewrite; before it Chrome's own page was off by up to 0.57 pt and failed 6 of 24. PNG sizes exact up to A2 at 300 dpi (5031 x 7087 px). The rewritten PDF opens in pypdf, PyMuPDF, mutool and poppler (hand check, not a unit test). Eight crop marks, each in the bleed on a trim line. No browser: a RuntimeError naming Chrome or Edge, exit 2, no file. The pixel table of references/games-film-print.md 6.1 is reproduced for 7 papers.
- Sweep: 20 seeds x (bsp, cave, square battle) x (tmj, tmj base64, dd2vtt), 20 hex PNGs, 20 seeds x 4 deck shapes x (tmj, dd2vtt) = 2540 bars; 8 seeds x (world, region) x (6 heightmaps, 3 meshes) = 352 bars; 0 failures.
- Timings (seed 7 world, 512 px raster): Unity 513 0.4 s, 2049 1.8 s; Unreal 1009 0.7 s, 2017 1.5 s; Roblox 4096 with colormap 6.0 s; mesh 257 0.6 s (66 049 vertices, 5 MB), 513 with base 2.1 s (18 MB); hex PNG 1.4 s; PDF 0.5 s; A4 PNG at 300 dpi 2 s, A2 5 s.
- Not measured: an import into Unity, Unreal, Godot, Roblox, Tiled or Foundry (none run here); the files are proven against their written formats only.
- led to: L-024, L-025, L-026, L-027

### T-20261115-3 · 2026-11-15 · unittest (tests/) + space sweep · Windows, Python 3.14 · 131/131 passed, 1 skipped (live) in 28 s
- New (16, tests/test_space.py): sector, real-star, system, planet (all six kinds) and deck bars pass with byte-identical regeneration; forced failures fail their bar (a world cut off from the routes, a jump route labelled long, a star moved 0.01 pc, two planets squeezed together, moons flung out of the Hill sphere, a texture sampled in (u, v) fails both the seam and the pole bar, a room walled off, a lift moved on one deck, the outer airlock door sealed); T5 file read by header in any column order; planet export to PNG with its sphere note.
- Planet tolerances measured on 20 seeds x 6 kinds at 512 px: correct sphere sampling worst seam ratio 1.54 (gas), worst pole ratio 0.375 (ice); (u, v) sampling seam 5 to 20, pole 0.8 to 1.0. Bars set at seam 2.5 x the 90th percentile adjacent-column difference (+0.5 grey level) and pole row std 0.5 x the texture std, width 512 or more. At 256 px the ice pole ratio reached 0.49 (2 of 120 failed at 0.25), so 256 is refused. Crater slope fitted -1.84 to -2.26 for b = 2 (limit 0.35).
- Sweep: 20 seeds x (subsector, sparse subsector jump 1, full sector, system any/M/F, ship, 3-deck ship, station) = 1545 bars, 0 failures; 40 seeds x 4 deck shapes, 0 failures after L-023.
- Timings (generate, then check with regeneration): subsector 0.04 s + 0.05 s; sector 32x40 0.28 s + 0.32 s; real near stars 0.01 s + 0.03 s; system under 0.01 s + 0.04 s; deck 40x21x2 0.03 s + 0.04 s; planet 512 px about 0.9 s (+1 s check), 1024 px about 4.3 s.
- led to: L-021, L-022, L-023

### T-20261115-2 · 2026-11-15 · unittest (tests/) + place sweep · Windows, Python 3.14 · 115/115 passed, 1 skipped (live) in 15 s
- New (17, tests/test_places.py): city, dungeon (bsp, cave) and battle (square, hex) bars pass with byte-identical regeneration; a city from a parent world takes its settlement's name and language and stores `../world`; forced failures fail their bar (an isolated street, a street through the wall, a walled-off room, a loose wall end, a PNG one pixel per square off, a wall outside the image, a door end off a wall, a fractional pixels_per_grid, broken JSON, a label on top of the title); hex with odd pps and Universal VTT for a city or hex map are refused.
- Sweep: 20 seeds x (city, city with sea and river, city without wall, bsp, cave, square battle, hex battle) = 1241 bars; after the fixes in L-019 and L-020, 0 failures; 60 more battle seeds per grid, 0 failures.
- Timings (generate, then check with regeneration): city 6 rings 0.14 s + 0.19 s, 10 rings 0.20 s + 0.37 s; dungeon bsp 48x36 at 70 px 0.06 s + 0.09 s; cave 80x60 at 70 px 0.16 s + 0.21 s; battle 30x20 at 100 px 0.04 s + 0.08 s, 40x30 at 140 px 0.12 s + 0.15 s; hex 30x20 0.01 s + 0.03 s.
- led to: L-018, L-019, L-020

### T-20261115-1 · 2026-11-15 · unittest (tests/) · Windows, Python 3.14 · 98/98 passed, 1 skipped (live) in 13 s
- New (18, tests/test_find.py, network mocked): every catalogue entry and every result of 11 offline queries and of an online query (mocked Nominatim, Commons, LoC) has a licence and a credit; Commons per-file licence and author read from extmetadata; ten rapid Nominatim requests never closer than 1 s apart; the rate holds across two processes through rate.json; 429 reports Retry-After; 14 never-scrape URLs refused with no request made; look-alike hosts not refused; planet and global GEBCO refused; 300 MB Content-Length refused and a stream past the cap stopped with no file left; a second fetch is a cache hit with no request; sources.json and CREDITS.txt hold both sources' credits; an unknown host needs --licence and --credit; the OpenTopography key reaches the request but not sources.json or CREDITS.txt; CLI exits non-zero on a refusal.
- Live smoke (MAPWRIGHT_LIVE=1, one Nominatim request for Reykjavik): passed 2026-11-15.
- led to: L-016, L-017

### T-20261114-4 · 2026-11-14 · unittest (tests/) + tests/roundtrip_trace.py · Windows, Python 3.14.6 · 81/81 in 13 s
- New (20, tests/test_read.py): PNG decoder (RGB round trip, all five filters, RGBA over white, palette at 1 bit, grey at 2 bit, 16 bit); rings with a hole and an island, diagonal pixels kept apart; Douglas-Peucker; thinning to one centre line; affine from 6 exact GCPs recovers the transform within 1e-9 and rms under 1 mm; 3 points flagged as proving nothing, a 0.001 deg error shows as tens of metres, collinear points refused; world file round trip within 1e-9; read without tesseract says "not sure" in text, printed scale, scale, georeference, legend and names; a fake tesseract's TSV gives words, a low-confidence count and the 1:50,000 scale; GCPs write a .pgw and the right metres per pixel; `--answers` gives ok, mismatch, dropped and not sure verdicts and catches a scale bar 50 percent off; trace georeferenced by GCPs and by `--world auto` agree; a coloured river traces to one line; raster round trip bar.
- Round trip, stdlib land raster (topographic, 512 px, no labels), seeds 7, 11, 23 at 4000 cells, distances in raster px (1 px = 1.95 km): recipe coast to traced median 0.26-0.29, p95 0.75-2.96; traced to recipe coast median 0.49-0.52, p95 0.66-0.67. Bar in the unit test: median <= 1 px and p95 <= 4 px both ways.
- Round trip, full headless Chrome render (1000 px, labels, roads, rivers, legend), same seeds, coast plus lake rings: recipe to traced median 0.57-0.61 px, p95 2.98-7.82 px; traced to recipe median 1.06-1.23 px, p95 20.6-47.7 px. The traced-to-recipe tail is real non-water ink (label halos, legend, scale bar, north arrow over the sea), not coast error. Not a unit test: needs a browser.
- Timings: trace of a 512 px raster 0.10-0.17 s; of a 1000 px PNG 0.8-1.2 s; Chrome render 1.1-1.6 s.
- OCR not measured on real maps: tesseract absent on this machine; the OCR path is covered by a fake only.
- led to: L-013, L-014, L-015


### T-20261114-3 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6 · 61/61 in 15 s
- New (11): render SVG byte-identical twice in every style, LF only, all layers present; bad style and bad extension refused; river width varies with flow; label bars pass and catch a forced overlap and an edge cut; OCR bar is None (skipped) without tesseract; shipped width table at least as wide as Georgia, Arial, Palatino and Times hmtx for letters, digits and punctuation; legend lists only drawn symbols; style list; serve binds 127.0.0.1, serves page and SVG, 404 elsewhere; sheet by styles and by seeds; PNG (1000 px wide) and PDF through headless Chrome; child map labels pass.
- Timings, `render` seed 7 (Ryzen 9 9900X, stdlib, 512 px raster): 16k cells 0.71-0.86 s, 65k cells 1.05-1.08 s; land raster is 95+ percent of it; placement under 0.02 s. PNG end to end at 65k 2.3 s (browser start included). SVG size 16k: topographic 401 KB, satellite 298 KB, ink-and-parchment 207 KB, atlas 197 KB, star-chart 123 KB, blueprint 110 KB; 65k: topographic 457 KB, ink-and-parchment 259 KB, atlas 252 KB.
- Labels seed 7 at 16k: 78-83 of 140 candidates placed per style, 0 overlaps, 0 edge cuts; the rest (mostly villages in dense clusters) dropped and listed.
- OCR bar not measured: tesseract absent on this machine.
- led to: L-010, L-011, L-012


### T-20261114-2 · 2026-11-14 · unittest (tests/) + generator sweep · Windows, Python 3.14.6 · 35/35 in 1.1 s
- New: Robinson against PROJ builtins.gie (+a=6400000) forward rows within 0.1 mm, inverse rows within 1e-9 deg; gen world folder contents, 16-bit heights.png, all 7 bars pass on a 1600-cell world and its child; same seed byte-identical (8 files), other seed differs; zoom alias; coarse child refused; check exits non-zero on a river made to run uphill.
- Timings, `gen world --seed 7` (Ryzen 9 9900X, stdlib): 16k cells 1.01 s (mesh 0.05, plates+noise 0.22, erosion 0.16, hydrology 0.01, climate 0.04, files+render 0.53); 65k cells 3.54 s (0.20 / 0.92 / 0.86 / 0.08 / 0.16 / 1.33). `gen region` 16k cells 0.77 s; full-window 131k-cell child of a 65k parent 5.5 s.
- Sweep: seeds 1-7 at 16k and 65k, 5 windows each (70 child maps): every bar passed; child coast max 0.841 parent spacings (mean 0.10-0.18), parent rivers in the child max 0.611. World bars on seed 7: 317 river cells / 0 failures, 22 lakes max 1 outlet, 8 files identical, sea-level temp by 10-deg band 24.9/21.3/15.7/10.6/5.6/2.2 C, windward 88 vs leeward 19 cm/yr.
- led to: L-003 (closed), L-004, L-005, L-006

### T-20261114-1 · 2026-11-14 · unittest (tests/) · Windows, Python 3.14.6 · 24/24 in 0.5 s
- Round trips: GeoJSON to GPX to GeoJSON, GeoJSON to KML to GeoJSON (polygon with hole), GPX to KML to GPX, all within 1e-7 deg (coordinates are written with repr, so they come back exact).
- Shapefile (written by the test: CW outer, CCW hole, DBF NAME field, .prj) to GeoJSON: outer CCW, hole CW, names and CRS read.
- Geodesics: Geoscience Australia's Flinders Peak to Buninyong (GRS80) 54 972.271 m within 1 mm, azimuths within 0.01"; GeographicLib docs' Wellington to Salamanca (WGS84) 19 959 679.267 m within 1 mm, azimuths within 1e-6 deg. Near-antipodal pair falls back with the method stated.
- Area: WGS84 whole-earth 510 065 621.724 km2 within 0.01 km2; authalic radius 6 371 007.181 m.
- Projections, 10-degree grid to +-80 lat: forward then inverse worst error webmercator 1.8e-14, equirectangular 7.1e-15, mollweide 2.3e-13, laea 2.3e-12 (also centred 20E 50N, points within 2000 km of the antipode skipped), robinson 2.8e-14, equalearth 5.7e-14 deg (bar 1e-9).
- Equal-area: Mollweide, LAEA and Equal Earth keep the area ratio of a 10x10 deg equatorial cell to one at 55-65N within 1e-6 (2000 points per edge); Web Mercator misses by more than 50%, as it should.
- led to: L-001, L-002
