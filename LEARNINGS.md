# Learnings: mapwright

Research: [RESEARCH.md](RESEARCH.md).

Procedural lessons for [skills/mapwright/SKILL.md](skills/mapwright/SKILL.md). Changes are logged in [CHANGELOG.md](CHANGELOG.md); test runs in [TESTS.md](TESTS.md). Trigger and Hypothesis are required.

## Active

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
