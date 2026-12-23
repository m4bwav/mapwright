# Learnings: mapwright

Research: [RESEARCH.md](RESEARCH.md).

Procedural lessons for [skills/mapwright/SKILL.md](skills/mapwright/SKILL.md). Changes are logged in [CHANGELOG.md](CHANGELOG.md); test runs in [TESTS.md](TESTS.md). Trigger and Hypothesis are required.

## Active

### L-096 · 2026-12-23 · `the-line-runs-between-the-cells`: where a drawn line is a level of the heights, the heights beside it decide how it looks
- Trigger: made-up coasts looked frayed beside real ones, though the noise in them was weaker.
- Hypothesis: the picture draws the line where the ground crosses the sea level between two cells. Beside the made-up coast the ground jumped from 100 m to -150 m, so the line ran round every cell in steps.
- Rule: near a coast that is computed, give the cells on both sides heights in proportion to their signed distance from it. Then the line lies where the coast is, between the cells, and only waves of a few cells and more show.
- Evidence: distance of the drawn coast from its own average line over 3 cells 0.10 against 0.17 before; test `test_the_coast_runs_between_the_cells_and_not_along_them`. T-20261223-1
- Scope: skill

### L-095 · 2026-12-23 · `measure-what-is-drawn`: match the finished line at several lengths, not the average of a number from the cells
- Trigger: two blind judges in a row called made-up coasts too ragged, although their roughness had been set to that of real coasts by a number.
- Hypothesis: the number was counted on the cells and averaged. A few deep bays and capes make up most of the average of a real coast, whose length is calm. Matching the average made every stretch ragged. And noise in a band of its own beside the long bends made knobs all of one size.
- Rule: compare the line that the picture draws, made up against real, at three lengths and as quartiles. Use noise of one spectrum from the longest bends to the finest, and take its falloff from the coast next to it.
- Evidence: medians 0.10, 0.23 and 0.50 cells against 0.13, 0.24 and 0.47 for real coasts; 0.17, 0.34 and 0.61 for the version that lost. T-20261223-1
- Scope: skill

### L-094 · 2026-12-23 · `the-rim-of-a-raster-is-sea`: look at the outermost pixels before trusting a coast near the frame
- Trigger: lands of a region made by `gen region` and read back from its `heights.png` ended a hair inside the frame, along a straight line, and the way back took that for a coast.
- Hypothesis: the mesh of a generated map ends a little inside its frame, and the raster fills the rest with sea. Pictures with a border do the same.
- Rule: a coast that runs along the frame one or two cells from it is the edge of the picture. `mpw_beyond.bared` finds such a strip; use it when a new feature reads coasts near the frame.
- Evidence: land share of the outermost rows of such a raster 0, 0, 0.01, 0.15, 0.25. T-20261223-1
- Scope: skill

### L-093 · 2026-12-23 · `sea-of-today-is-no-evidence`: know what a blank says before using it
- Trigger: gulfs opened between the made-up parts of two lands that fit each other everywhere else.
- Hypothesis: the sea of today beside a land had been taken for sea in the old continent as well. It only says that this one land ends there; another land that runs off the map may have gone on along it.
- Rule: when data is carried on into the unknown, ask of every known value which question it answers, and leave open what it does not.
- Evidence: `loose` in `Grown`, scripts/mpw_beyond.py; `test_a_land_goes_on_along_the_coast_of_another`. T-20261223-1
- Scope: skill

### L-092 · 2026-12-22 · `twelve-side-by-side`: look at a sheet of a dozen seeds before a drawing counts as done
- Trigger: the old view of a globe passed all bars and 797 tests, while on one planet a single land covered the whole globe. The first repair then pushed the lands of three other planets to the rim, and its own test passed too.
- Hypothesis: bars and tests used one or two maps, chosen because they looked good.
- Rule: after a change to a drawing, put a dozen seeds on one sheet and look at it, also after the repair. Then write the fault found as a property test on random input.
- Evidence: `cap` in scripts/mpw_pangaea.py; `test_a_circle_round_places`. T-20261222-32
- Scope: skill

### L-091 · 2026-12-22 · `whole-things-in-the-frame`: a picture about continents must hold whole continents
- Trigger: the owner turned the first old continents down. The method had been judged on its fit, 16 of 16 in blind pairs, and the pictures showed corners of continents, because the map of today ended there.
- Hypothesis: the judges compared two ways to lay the same cut-out pieces, so what was wrong with both never came up.
- Rule: before a method is measured, ask what the picture claims to show and whether the frame holds all of it. In a blind pair, ask also what is wrong with both.
- Evidence: answers of the question page `mapwright-past-1`; scripts/mpw_pangaea.py. T-20261222-32
- Scope: skill

### L-090 · 2026-12-22 · `looks-right-measure-anyway`: compare a famous picture with the published numbers by the command the reader will type
- Trigger: the Earth with eight pairs of places looked like the Pangaea of an atlas. Measured against the published rotations, three lands were turned by 36 to 41 degrees. The bench had been right with nearly the same pairs.
- Hypothesis: a bench feeds the method by another door than the command, and the eye accepts what it expects.
- Rule: the number in the documents comes from the folder that the documented command writes, and it is worked out again whenever the example changes.
- Evidence: 1,043 km against 429 with two more pairs. T-20261222-32
- Scope: skill

### L-089 · 2026-12-22 · `score-the-right-answer-too`: when a fit is wrong, first ask what the right one is worth
- Trigger: three lands of the Earth lay wrong, and it was not clear whether the search or the measure had failed.
- Hypothesis: both faults look the same from outside, and the search is the one people work on.
- Rule: put the known answer through the same measure. If it scores less than the wrong one, no search will help: change the measure or ask for one more fact. If it scores more, mend the search.
- Evidence: 119,148 for the published arrangement against 122,978 for the one found. T-20261222-32
- Scope: skill

### L-088 · 2026-12-22 · `a-scrap-can-hold-it-all`: small leftovers of a cut must follow the thing they hang on
- Trigger: on a plate map 14 cells of a land lay across the border on the next plate, and the rule that lands of plates that do not close stay together held two continents 3,700 km apart in place.
- Hypothesis: a border drawn by a rule cuts near a coast more often than not, and each scrap counts as contact.
- Rule: after things are cut by a border, look for the parts under the least size that touch the other side, and give them back before any rule about neighbours runs.
- Evidence: `scraps` in `pieces`, scripts/mpw_back.py; tests/test_pangaea.py `test_a_plate_map_of_it_says_what_the_lands_are`. T-20261222-32
- Scope: skill

### L-087 · 2026-12-22 · `name-what-you-drop`: a reader says which parts of a file it left out
- Trigger: the palisade of an imported village was missing, and the import said nothing.
- Hypothesis: the reader took the parts it knew by name and passed over the rest, which was right for one version of one generator.
- Rule: keep a list of the parts a reader knows, and print the names of all others.
- Evidence: C-20261222-31

### L-086 · 2026-12-22 · `one-world-every-format`: export one map in every format and compare the imports
- Trigger: the full JSON export lost its largest lake and the GeoJSON of the cells lost all of them, while each import alone looked right.
- Hypothesis: a reader checked against its own file has nothing to disagree with.
- Rule: when a program offers several formats, bring one world in through each and compare land, lakes, heights and borders cell by cell. The cell that differs names the fault.
- Evidence: C-20261222-31

### L-085 · 2026-12-22 · `a-sample-knows-what-its-maker-knew`: finish a reader on real files
- Trigger: the reader of Azgaar saves passed all its tests, and four real saves lost 19 of 24 lakes. The save written for the tests had no lake.
- Hypothesis: a sample made by hand holds what its maker already knew about the format. Lakes stored at sea level were not known.
- Rule: before a reader counts as done, run it on real files, best the ones among the program's own tests, and count each kind of thing in the file and in the folder. Then write the faults found into the small sample.
- Evidence: C-20261222-31: 23 of 24 lakes stay now, where 5 stayed before

### L-084 · 2026-12-22 · `address-not-host`: on a shared host the address says whose file it is
- Trigger: `fetch` credited coast data of Natural Earth to another project with another licence, because both keep files on the same host and the catalogue took the first match.
- Hypothesis: a host was unique to a source when the catalogue was small; three sources later it was not, and nothing said so.
- Rule: when a catalogue entry adds a host that another entry has, both name their part of the path. A test goes through the catalogue and fails otherwise.
- Evidence: tests/test_find.py `test_on_a_shared_host_the_address_tells_the_source`. T-20261222-30
- Scope: skill

### L-083 · 2026-12-22 · `free-a-forbidden-answer`: another answer is only one when it holds with the ban lifted
- Trigger: `--guess 2` first gave near copies of the best arrangement. With the best pair forbidden it gave arrangements pressed against the edge of the ban.
- Hypothesis: a search under a ban finds the nearest place outside it, not another good one.
- Rule: forbid, search, then lift the ban and let the answer settle. Keep it only if it stays clearly elsewhere, and say so when no more are left.
- Evidence: `assemble` in scripts/mpw_back.py; tests/test_back.py `test_other_guesses_are_other_places`. T-20261222-30
- Scope: skill

### L-082 · 2026-12-22 · `averages-part-better`: for a shape, limit the average and not the worst cell
- Trigger: a bar on the worst cell, set on maps of 16,000 cells, failed 5 right worlds of 24 at 2,500 cells and stood at 1.76 against a limit of 1.8 on a right one.
- Hypothesis: the worst of thousands of cells grows with their number and with rounding at the coast; a bend moves all of them.
- Rule: measure right and wrong maps at three sizes or more before a limit ships, and prefer the average when a fault touches the whole.
- Evidence: right maps 0.387 to 0.468 cells, the mildest wrong one 0.492. T-20261222-30
- Scope: skill

### L-081 · 2026-12-22 · `try-the-real-world`: run a new method once on the Earth with the commands alone
- Trigger: the fit had been measured on masks cut to South America and Africa. The first run on raw coast data, all lands in, closed the whole Atlantic, and showed a hidden letter, lands without their own names and a wrong credit within a minute.
- Hypothesis: a sample cut for the test leaves out what its author did not think of; a real place brings it along.
- Rule: before the pictures are made, take open data of a real place through the published commands from the first to the last. Everyone knows the answer, and each command on the way is tested too.
- Evidence: T-20261222-30, the first picture of the wiki page.
- Scope: skill

### L-080 · 2026-12-22 · `rounding-keeps-its-side`: round a value that has a side so that it stays on it
- Trigger: a run of 0 years gave two sea cells back as land. They were 3 cm deep, and the file keeps heights to a decimal.
- Hypothesis: `round` moves -0.03 to -0.0, and `h < 0` is the test for sea everywhere.
- Rule: where the sign decides (sea or land), round and then keep the sign: the sea stays at -0.1 or lower. The same for any limit that is tested later, such as crust of 35 km.
- Evidence: `metres` in scripts/mpw_drift.py; tests/test_drift.py `test_no_time_gives_the_map_back`. T-20261222-29
- Scope: skill

### L-079 · 2026-12-22 · `credit-what-stands-now`: a text that says why something is there must not name the last thing that touched it
- Trigger: the story of a drifted world gave a peak of 5,580 m to a meeting that had ended 43 million years before, and another range to an event of its last million years.
- Hypothesis: each cell kept only the last event. A small late event hides the one that built the range, and old crust that has worn away still counts in a total.
- Rule: keep a running majority for each cell (the event and its weight), let the weight wear down with the thing itself, and take the reason from the part the sentence is about: the high part, when the sentence gives the height. Then read the text beside the picture.
- Evidence: `credit` and `facts` in scripts/mpw_drift.py; five worlds read against their strips. T-20261222-29
- Scope: skill

### L-078 · 2026-12-22 · `judge-with-the-makers-input`: a bar that works an input out again calls the generator's own function
- Trigger: a right world failed the bar on yearly range. The bar took the wind from each cell's own latitude, and the climate has one wind for a row of cells.
- Hypothesis: the bar was written from the rule in the text, and the generator has a grid version of it. They differ only at the edge of a wind belt, so it stayed hidden.
- Rule: before a bar recomputes wind, latitude or distance, find the function the generator calls and call that one. Run old worlds through both versions before the swap: none may go from pass to fail.
- Evidence: `row_winds` in scripts/mpw_gen.py; 40 worlds, 37 against 38. T-20261222-29
- Scope: skill

### L-077 · 2026-12-22 · `no-answer-needs-a-rival`: check "it cannot be done" against random tries before a command says so
- Trigger: a command is about to tell the person that a wish is impossible, because the solver behind it did not meet it.
- Hypothesis: least squares aims at values, while the wish was a yes or no, so it misses answers that exist.
- Rule: before the message ships, run 1,000 or more random answers through the same score. If they beat the solver, fix the solver. Say "cannot" only for what is proved, and "none was found" for the rest.
- Evidence: plate motions for drawn boundaries: random tries beat least squares on 10 of 12 worlds, by up to 32 points. T-20261222-28
- Scope: skill

## Archived

Folded 2026-11-16 (C-20261116-3) into [LEARNINGS-ARCHIVE.md](LEARNINGS-ARCHIVE.md): entries now enforced by a test or by code, closed fixes, and merged duplicates.
