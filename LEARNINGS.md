# Learnings: mapwright

Research: [RESEARCH.md](RESEARCH.md).

Procedural lessons for [skills/mapwright/SKILL.md](skills/mapwright/SKILL.md). Changes are logged in [CHANGELOG.md](CHANGELOG.md); test runs in [TESTS.md](TESTS.md). Trigger and Hypothesis are required.

## Active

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
