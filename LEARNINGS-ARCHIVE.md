# Learnings archive: mapwright

Retired from [LEARNINGS.md](LEARNINGS.md). Each entry keeps its id; the reason is on its first line, or on its last since 2026-12-21.

## Consolidation 2026-12-21 (C-20261221-30)

The file held every entry twice from a merge; one copy went. 50 distinct entries were left. Most are held by code and tests, so what stayed to be written down went into AGENTS.md and references/cli-render.md. The reason is on the last line of each entry.

### L-066 · 2026-11-16 · `missing-climate-key-means-model-1`: old recipes regenerate the old climate byte for byte
- Trigger: climate model 2 (currents, marine coasts, continentality, snowline) had to change default output while every existing recipe folder must still pass the determinism bar.
- Hypothesis: a recipe records its climate model only when it has one, so its absence can name the old model.
- Rule: `params.climate` present = model 2 with those settings; absent = model 1. `gen world --climate-model 1` writes no key; regions inherit the parent's model; `regenerate`, `names --style` and `sheet --seeds` pass `p.get("climate")`.
- Evidence: seed 7 world and its default region from origin/main and from model 1 on the branch: all files identical. T-20261116-25
- Scope: skill
- Status: promoted: AGENTS.md, "When you change a generator" (C-20261221-30); references/realistic-land.md, tests/test_climate.py

### L-065 · 2026-11-16 · `continentality-coast-is-windward`: compare inland range with the windward coast, not any coast
- Trigger: first continentality bar took "coastal" as within one cell of any sea and failed seed 7 (15-20°: x1.12).
- Hypothesis: a lee coast (east coast in the westerlies, west coast in the trades) has continental air and a wide range, as on real east coasts.
- Rule: the bar's coastal set is the windward coast (sea on the upwind side within 1.5 cell spacings); inland is 1500+ km from sea on both sides.
- Evidence: seeds 1-12 after the change: every judged band x2.10-2.54. T-20261116-26
- Scope: skill
- Status: promoted: held by code and a test: the windward-coast set in scripts/mpw_gen.py; references/realistic-land.md

### L-064 · 2026-11-16 · `current-rain-loses-to-terrain`: judge the current bar on temperature, report rain
- Trigger: a real-world bar demanding east rain >= 1.5 x west at 15-35° failed 3 of 9 judged seeds (seed 2: x1.02, a windward range on the west coast).
- Hypothesis: orographic rain and rain shadow outweigh the current's rain term on real terrain; the temperature term has no rival.
- Rule: the `check` bar compares lowland (under 500 m) coastal strips band by band and fails only when the east coast is under 1.0 °C warmer; rain is reported. The strict 1.5x / 2 °C bar lives in the unit test on a flat symmetric continent.
- Evidence: seeds 1-12: 7 judged, all pass, east warmer by 2.6-3.1 °C; symmetric continent x4.09 and +3.56 °C. T-20261116-25
- Scope: skill
- Status: promoted: held by code and a test: the current bar in scripts/mpw_gen.py, tests/test_climate.py; references/realistic-land.md

### L-063 · 2026-11-16 · `marine-term-makes-cfb`: a linear sea-level temperature puts ET where Cfb belongs
- Trigger: book track s45 verdict 2; `sea_level_temp` gives about -2 °C at 60° everywhere.
- Hypothesis: a west-coast warm-drift term poleward of 30° (up to +10 °C, fading inland over about 1000 km) gives marine west coasts.
- Rule: keep the zonal line and add `coastal_terms`; bar 7 subtracts the coast-side terms before judging that temperature falls poleward (seed 12 failed bar 7 without that: 50-60° band 7.8 > 7.4).
- Evidence: lowland west-coast cells 45-60°, seeds 1-12, marine term off vs on: ET 243 / Dfc 86 / Cfb 0 vs Cfb 227 / Dfb 78 / Dfc 6; all land, Cfb+Cfc 885 vs 1313, Dfc 1697 vs 1120. A first try (+10 °C from 35°, 600 km reach, 800 km continentality) gave only Cfb 58 vs Dfb 157. T-20261116-26
- Scope: skill
- Status: promoted: held by code and a test: `coastal_terms` in scripts/mpw_gen.py and bar 7; references/realistic-land.md

### L-062 · 2026-11-16 · `climate-km-from-latitude`: the world is 1000 units wide but spans 60° of latitude
- Trigger: continentality needs "1500 km inland", but `WORLD` is 1000 km while 60° of latitude is about 6700 km.
- Hypothesis: climate distances measured in map units are inconsistent with the latitude the climate is built on.
- Rule: climate distances use `climate_km_per_unit` = latitude span x 111.2 / 1000 (minimum 1). Other tools' km (travel, scale bars) are unchanged.
- Evidence: symmetric continent 600 units wide on a 0-50° world = 3336 km; its centre is about 1670 km from both coasts. T-20261116-26
- Scope: skill
- Status: promoted: held by code and a test: `climate_km_per_unit` in scripts/mpw_gen.py, tests/test_climate.py

### L-076 · 2026-11-16 · `hw-limit-equal-mass-is-0274`: the Holman-Wiegert S-type limit for an equal-mass binary is 0.274 a_b, not 0.46
- Trigger: the book notes for the companion star item said an equal-mass pair 20 AU apart allows no planet beyond about 9.2 AU.
- Hypothesis: 0.464 is the constant term of the fit, which is the limit for a massless companion (mu = 0).
- Rule: use the full fit a_c/a_b = 0.464 - 0.380 mu - 0.631 e + 0.586 mu e + 0.150 e^2 - 0.198 mu e^2 (Holman and Wiegert 1999, eq. 1). Equal mass, e = 0, 20 AU gives 5.48 AU. Check quoted limits against the formula, never against a remembered fraction.
- Evidence: tests/test_space.py TestOrbitPhysics.test_formulas and test_companion_limit; T-20261116-32
- Scope: skill
- Status: promoted: held by code and a test: the full fit in scripts/mpw_space.py, TestOrbitPhysics; references/scifi-maps.md; the general rule is in AGENTS.md

### L-075 · 2026-11-16 · `physics-on-its-own-stream`: add derived fields from a new Rng stream so old seeds keep their bytes
- Trigger: adding eccentricity, days, tilt and albedo draws to `gen system` inside the orbit loop would shift every later draw on stream 202 and change every seed's orbits, moons and SVGs.
- Hypothesis: drawing the new fields after the loop on stream 203 (age on 205, companion on 204) leaves stream 202 untouched.
- Rule: new random fields in a generator go on a new P.Rng stream, drawn a fixed number of times per body. Seeds 1-3 before and after: map.svg, orbits.svg, names.json and recipe.json byte-identical; every old field in system.json equal; only new keys added.
- Evidence: T-20261116-31
- Scope: skill
- Status: promoted: AGENTS.md, "When you change a generator" (C-20261221-30); scripts/mpw_space.py

### L-074 · 2026-11-16 · `despin-time-locks-three-times-more`: the Gladman despin time locks 415 rocky planets where the distance rule locks 142
- Trigger: verdict 3, tidal lock from physics instead of "rocky inside half the HZ inner edge around M or K".
- Hypothesis: the timescale grows as a^6 and falls as M*^-2, so close-in planets around G and F stars lock too, which the distance rule never allowed.
- Rule: keep the distance rule as default (default textures unchanged) and offer `--lock physics` (Gladman 1996, Q 100, k2 0.3, 12 h initial spin, e below 0.1, against the drawn system age). The two rules agree on 489 of 792 rocky planets over seeds 1-200.
- Evidence: T-20261116-31 sweep; Earth at 1 AU around the Sun 20 Gyr (no lock), Earth-mass at 0.05 AU around 0.2 suns under 1 Gyr.
- Scope: skill
- Status: promoted: references/scifi-maps.md and references/cli-generate.md (`--lock physics`)

### L-073 · 2026-11-16 · `halve-e-until-no-crossing`: Rayleigh e with sigma 0.05 on Hill-spaced orbits rarely crosses; halve the pair when it does
- Trigger: verdict 4, eccentricity with a peri/apo crossing bar.
- Rule: draw e from a Rayleigh law (sigma 0.05, cap 0.3), then halve both e of any pair whose inner apoapsis reaches the outer periapsis, up to 40 passes. Over 600 systems (seeds 1-200, three variants) no crossing bar failed; largest e 0.18.
- Evidence: T-20261116-31; tests/test_space.py test_crossing_orbits_fail (a 1.0 e 0.3 against a 1.5 e 0.2: apo 1.3 above peri 1.2 fails).
- Scope: skill
- Status: promoted: held by code and a test: the crossing bar in scripts/mpw_space.py, test_crossing_orbits_fail; references/scifi-maps.md

### L-072 · 2026-11-16 · `tab-pin-grows-outward`: pinning a gas-giant count needs slots past the snow line
- Trigger: verdict 6, `gen system --hex` pinning counts from the sector's T5 row.
- Hypothesis: a drawn planet count can end before the snow line, so forcing gas into the remaining slots is not enough.
- Rule: with `--tab`, forbid gas past the pinned count, force gas when the remaining slots equal the giants still owed (only past the snow line), and add planets outward until the count is met. Star class pins from the Stars column only for M, K, G, F; belts are recorded, not generated. 20 of 20 rows of a seed-11 sector matched giants and class.
- Evidence: tests/test_space.py test_tab_row_pins_star_and_giants; T-20261116-33
- Status: promoted: held by code and a test: `--tab` in scripts/mpw_space.py, tests/test_space.py; references/scifi-maps.md

### L-071 · 2026-11-16 · `figures-boundaries-dial-skipped`: no figure or boundary drawing on sky charts yet
- Trigger: book track "sky" proposal 4 (figures full|faint|lines|none, boundaries none|wavy|iau).
- Hypothesis: drawing figures or boundaries needs line data per constellation, and the only boundary set worth using is the IAU one, too large to ship by hand.
- Rule: skipped as not cheap. The period lint already dates `stick-figures`, `constellation-boundaries` and `iau-boundaries` through `--uses`, so a chart drawn elsewhere can still be linted.
- Evidence: T-20261116-30
- Scope: skill
- Status: retired: a decision, not a lesson: figures and boundaries on sky charts are an open item in ai-docs/HANDOFF.md

### L-070 · 2026-11-16 · `star-chart-style-is-decorative`: the star-chart style's dots are not stars
- Trigger: the style drew 400 seeded dots and its description read "palette only for now".
- Rule: `check --style star-chart` adds one WARN bar ("decorative star field, not a sky chart"), never a FAIL; real stars go through `mpw.py sky`.
- Evidence: test_check_star_chart_style_warns; T-20261116-29
- Scope: skill
- Status: promoted: held by code and a test: the warning in `check --style star-chart`, tests/test_mpw.py; references/cli-render.md

### L-069 · 2026-11-16 · `sky-view-east-left`: a sky chart seen from Earth puts higher RA on the left
- Trigger: building `mpw.py sky` from RA/Dec.
- Hypothesis: projections give x growing eastward, as a globe seen from outside does; looking up with north at the top, east is on the left.
- Rule: `--orientation sky` negates x, `globe` keeps it. Test: RA 6h plots left of RA 5h in the sky view and right of it on the globe, for both projections. Name the option sky/globe, not the book's "geocentric", which reads as cosmology.
- Evidence: test_ra_east_left_in_sky_view; render of the Orion sample (Betelgeuse upper left of Rigel); T-20261116-29
- Scope: skill
- Status: promoted: held by code and a test: `--orientation sky|globe`, tests/test_sky.py; references/cli-render.md

### L-068 · 2026-11-16 · `iau-list-not-boundaries`: the 88 IAU constellations (1922) came eight years before their boundaries (1930)
- Trigger: book notes warned against one IAU year.
- Rule: two conventions, `iau-88` (1922) and `iau-boundaries` (1930), both fail. A 1925 chart may carry the list but not the boundaries.
- Evidence: test_iau_list_and_boundaries_apart; T-20261116-28
- Scope: skill
- Status: promoted: held by code and a test: the `iau-88` and `iau-boundaries` rules in scripts/mpw_render.py, tests/test_sky.py; references/scifi-maps.md

### L-067 · 2026-11-16 · `star-dates-disagree-warn`: sky period years the sources dispute are WARN only
- Trigger: Kanas puts the first print of Flamsteed numbers at 1765, not in Flamsteed's 1729 atlas; Wikipedia (checked 2026-11-16) names an early numbering in Halley's 1712 edition and Lalande's 1783 almanac for today's numbers. Hipparchus as the source of magnitudes is disputed. The book's Bonner Durchmusterung count (324,198) differs from Wikipedia's (342,198, 1859-1863).
- Hypothesis: a hard fail on a disputed year flags honest charts.
- Rule: fail only below the earliest defensible year (Flamsteed numbers 1712, magnitudes and ecliptic grid 150 BC, BD 1859); warn up to the later dates (1765 and 1783; Ptolemy c. 150 AD). Years that mark a famous atlas rather than first use (equatorial grid 1729, stereographic 1515, trapezoidal 1603, conic 1801, stick figures 1831, epoch 2000 in 1981) warn only.
- Evidence: test_flamsteed_numbers_not_1729, test_uncertain_years_warn_only; T-20261116-28
- Scope: skill
- Status: promoted: AGENTS.md, "When you change a generator" (C-20261221-30); references/scifi-maps.md, tests/test_sky.py

### L-061 · 2026-11-16 · `canny-from-geometry-doubles-the-denoise`: a coast hint drawn from the recipe lets the repaint run to 0.75
- Trigger: L-032 capped img2img at denoise 0.45; above it the coast drifted (0 of 4 pictures at 0.75).
- Hypothesis: a second hold on the coast, independent of the init image, lets the model repaint texture without moving the shore.
- Rule: for a stronger look use `--control canny` (strength 0.9, the default) and denoise up to 0.75: 8 of 8 pictures held the bar, IoU 0.94-0.96. Prefer canny over depth (depth 0.6 failed half at 0.75). Draw the hint from the land mask, never edge-detect a render. At 0.90 even canny slips (3 of 4).
- Evidence: T-20261116-24
- Scope: skill
- Status: promoted: references/ai-image-models.md; `--control canny` in scripts/mpw_aistyle.py, tests/test_aistyle.py

### L-060 · 2026-11-16 · `perpendicular-offset-not-signed`: widen a hall along the perpendicular axis, never by dx*o / dy*o
- When widening a hall drawn along (dx, dy), the first try added `dy*o` to x and `dx*o` to y: the sign flips between N and S (or E and W) halls, so the two halves of a 2-wide hall met one square apart and agent 2 reached every room on 0/100 block dungeons. Offset x by o when dx == 0 and y by o when dy == 0: 97/100. Status: applied in 0.23.0 (T-20261116-23).
- Status: promoted: held by code and a test: the hall offsets in scripts/mpw_places.py, tests/test_path.py

### L-059 · 2026-11-16 · `wide-corridor-centre-to-centre`: widen a cyclic edge from room centre to room centre, and gate the whole gap
- Trigger: extending --corridor to cyclic; rooms are 3-5 squares and only certainly cover the cell's middle line, so a corridor widened beside that line can end on a room's outer wall, and a lock on the single door square leaks round it.
- Rule: at corridor > 1 `_carve_edge` carves N wide (centred on the middle line) from cell centre to cell centre, so the run cuts a notch into each room; the edge keeps its lock or one-way flag and records `gap`, and `door_dist` applies the rule to every gap square. Ruling: locks and keys stay, as wide gates, rather than refusing corridor > 1 on cyclic.
- Evidence: seeds 1-100 at 48x36: eroded agent 2 joins every room 0/100 at corridor 1, 100/100 at 2; agent 3 at corridor 3 90/100. Gate bars pass (goal sealed without the key). tests/test_path.py test_cyclic_wide_corridors_keep_the_gate; T-20261116-22
- Scope: skill
- Status: promoted: held by code and a test: `_carve_edge` in scripts/mpw_places.py, test_cyclic_wide_corridors_keep_the_gate

### L-058 · 2026-11-16 · `open-coast-is-not-a-harbour`: touching open sea made 89% of settlements ports
- Trigger: after row 21 (0.13.0) ports were every settlement touching open sea; sweep of 24 worlds (seeds 1-8 at 800/1600/3200 cells) gave 742 of 835 (0.889).
- Hypothesis: settlement siting favours coast and rivers, so nearly every town is coastal; "touches open sea" is an eligibility test, not a port rule.
- Rule: `harbour_ports` ranks eligible settlements by `harbour_score` (two-ring land share for shelter + 0.5 x depth of the deepest open-sea neighbour, capped + 0.2 river mouth + rank bonus), ties by id, and keeps the best `port_cap(n) = max(1, ceil(n/4))`. Bar 14 now also fails above the cap.
- Evidence: same sweep after: 218 of 835 (0.261; 0.263/0.266/0.257 by size); tests/test_ports.py test_port_cap_and_harbour_rank, test_bar14_catches_too_many_ports; T-20261116-14
- Scope: skill
- Status: promoted: held by code and a test: `harbour_score` and `port_cap` in scripts/mpw_gen.py, tests/test_ports.py

### L-055 · 2026-11-16 · `ocean-is-not-open-sea`: mesh `ocean` marks every cell below sea level, not only sea joined to the border
- Trigger: row 21 (ports only on open coast) needed "touches the sea"; `ocean[c]` is `h < 0`, which also holds for a pocket below the waterline surrounded by land.
- Hypothesis: hydrology treats every below-zero cell as sea, so a coast test on `ocean` alone would call an enclosed pocket a coast.
- Rule: use `mpw_gen.open_sea(m, nb, parent)` (flood from border sea cells through sea cells) for anything that means navigable coast; keep `ocean` for drainage.
- Evidence: tests/test_ports.py test_enclosed_sea_is_not_open; T-20261116-12
- Scope: skill
- Status: promoted: held by code and a test: `open_sea` in scripts/mpw_gen.py, tests/test_ports.py

### L-056 · 2026-11-16 · `child-open-sea-from-parent`: a zoom window with no sea on its border cannot find open sea by itself
- Trigger: a child window that shows only an inner bay floods from no seed, so every bay town would lose its port flag.
- Hypothesis: open sea is a property of the whole world, and the window only sees part of it.
- Rule: when the child border has no sea, seed the flood with child sea cells whose nearest parent cell is open sea; the parent's mask comes from `open_sea_dir(parent)`, recursively, and is loaded only when needed.
- Evidence: tests/test_ports.py test_child_without_border_sea_inherits_parent; T-20261116-12
- Scope: skill
- Status: promoted: held by code and a test: `open_sea_dir` in scripts/mpw_gen.py, tests/test_ports.py

### L-057 · 2026-11-16 · `port-flag-adds-fields-only`: the port flag changed features.geojson and recipe.json by the new field alone
- Trigger: row 21 had to keep seeded output identical apart from the new field.
- Hypothesis: the flag is computed after settlements are picked and does not feed site scores, so placement, roads, names and map.svg do not move.
- Rule: keep derived flags out of scoring when a change must leave seeded maps in place; check by generating before and after and stripping the new keys.
- Evidence: seed 7, 1600 cells: map.svg, mesh.json, names.json, heights.png byte-identical; features and recipe equal after removing `port` and `ports`; T-20261116-13
- Scope: skill
- Status: promoted: AGENTS.md, "When you change a generator" (C-20261221-30); tests/test_ports.py

### L-047 · 2026-11-16 · `landlocked-window-drains-at-edge`: a window with no sea drains through the edge cells where the parent's flow leaves it
- Trigger: L-009; grandchild g2_0 (seed 2) failed bar 1 on all 60 river cells; all-land g1_0 and g1_1 passed only with 0 rivers.
- Hypothesis: Priority-Flood seeded only from sea, so with no sea every cell kept its raw height and water had no outlet.
- Rule: when a region holds no sea, `edge_outlets` marks the border cell nearest each point where a parent flow edge leaves the window (the biggest exit always, others at a tenth of its area or more; the lowest border cell if none), hydrology seeds Priority-Flood and the lift from them, mesh.json stores `outlets`, and bar 1 accepts a path ending at one. Windows with any sea are unchanged byte for byte.
- Evidence: T-20261116-8, T-20261116-9
- Scope: skill
- Status: promoted: held by code and a test: `edge_outlets` in scripts/mpw_gen.py, tests/test_mpw.py; references/realistic-land.md

### L-046 · 2026-11-16 · `legend-place-recipes`: `mpw.py legend` crashed on place recipes looking for mesh.json
- Trigger: the wiki run called `legend` on a battle map.
- Rule: battle maps list their own legend rows (text, --json, -o svg); city and dungeon refuse with "has no legend" and exit 1.
- Evidence: T-20261116-6 (test_legend_cli_on_place_recipes)
- Scope: skill
- Status: promoted: held by code and a test: the refusal in scripts/mpw.py, test_legend_cli_on_place_recipes

### L-045 · 2026-11-16 · `treasure-off-room`: branch treasure was drawn at the graph cell centre plus one, which misses rooms 3 squares tall
- Trigger: s17 sample dungeon-77-branches; seed 77 room 21 spans y 15-17, the marker went to y 18.
- Rule: `treasure_cell` picks the floor cell inside the room nearest one square below its centre; the SVG marker and the GeoJSON point both use it. Old placement: 49 misplaced across 3 x 40 cyclic seeds; new: 0.
- Evidence: T-20261116-6
- Scope: skill
- Status: promoted: held by code and a test: `treasure_cell` in scripts/mpw_places.py, tests/test_places.py

### L-044 · 2026-11-16 · `battle-frame-bands`: battle title and legend hid map squares
- Trigger: s17 battle-31-normal.png, legend over the bottom-right squares, title over trees.
- Rule: battle maps (square and hex) draw the grid inside `<g class="map" transform="translate(0,top)">` with a title band above and a legend band below. Export PNGs stay grid only, so the SVG is taller than the Tiled/VTT PNG. Render is still byte-deterministic.
- Evidence: T-20261116-6
- Scope: skill
- Status: promoted: held by code and a test: the bands in scripts/mpw_places.py and scripts/mpw_tactical.py, tests/test_export.py

### L-048 · 2026-11-16 · `bar7-arid-floor`: bar 7 does not judge the rain shadow when the windward side is under 50 cm/yr
- Trigger: L-009; an arid child at exactly 20 samples failed on 4.9 vs 5.2 cm/yr.
- Hypothesis: in a desert there is no moisture to shadow; a difference of tenths of a cm/yr is noise.
- Rule: `SHADOW_MIN_WET = 50` cm/yr windward mean, measured first (T-20261116-8: judged maps had windward 136.6 or more and differences 115.3 or more, so no judged map changes). The detail line says "too arid to judge".
- Evidence: T-20261116-8
- Scope: skill
- Status: promoted: held by code and a test: `SHADOW_MIN_WET` in scripts/mpw_gen.py, tests/test_mpw.py

### L-050 · 2026-11-16 · `trees-block-on-battle-maps`: tree cells are not passable, so scattered trees can seal pockets
- Trigger: s17 density sweep: dense battle maps failed "every door reached" on 14 of 30 seeds and one map reached 0.64 feature share.
- Hypothesis: PASS is (FLOOR, DOOR); TREE blocks. Tree clumps closed off doors and pockets, and fill_pockets then turned the pockets to rock.
- Rule: any blocking scatter must keep the open ground in one piece: count flood regions before and after each clump and take it back if the count changes; keep scatter off cells beside a door. The legend says trees block.
- Evidence: T-20261116-3
- Scope: skill
- Status: promoted: AGENTS.md, "When you change a generator" (C-20261221-30); references/cities-and-dungeons.md

### L-051 · 2026-11-16 · `hex-leaves-stale-map-png`: reusing one folder for a square then a hex map fails determinism
- Trigger: a test wrote a square battle then a hex battle into the same folder; check failed "byte-identical: map.png".
- Hypothesis: hex maps write no map.png, so the square map's PNG stays behind and the regenerated folder has none.
- Rule: one folder per grid kind in sweeps and tests (or clear the folder first).
- Evidence: T-20261116-3
- Status: promoted: held by code and a test: `write_place` clears what the new map does not write since C-20261221-30, tests/test_places.py

### L-052 · 2026-11-16 · `block-exit-match-by-growth`: grow the block grid from open exits and every exit inside the map is matched
- Trigger: row 7, `gen dungeon --method blocks`: an exit flag per side must meet an exit on the neighbour.
- Hypothesis: placing blocks in scan order needs back-tracking; growing from a start slot through open exits needs none, because a new block copies its placed neighbours' flags, closes the map edge and only rolls sides toward empty slots.
- Rule: growth stops only when no exit points at an empty slot. One race is left: two queued exits toward one slot. The second one opens the matching side on the placed block. The check bar reads the flags and the squares, so a break shows either way.
- Evidence: T-20261116-10; tests/test_places.py TestBlocks
- Scope: skill
- Status: promoted: held by code and a test: `blocks_dungeon` in scripts/mpw_places.py, TestBlocks

### L-053 · 2026-11-16 · `block-exit-chance-sets-restarts`: exit chance 0.55 needed up to 24 restarts, 0.65 needs 5
- Trigger: first sweep at exit chance 0.55: 200 seeds at 48x36 averaged 2.7 restarts to reach the 25-block bar, worst 24 of the 32 allowed.
- Hypothesis: the growth dies out early when too few sides open (a branching process near its critical point).
- Rule: exit chance 0.65 (ours). 1,000 seeds: worst 5 restarts, 66 percent need none. Restart cap 32 (ours), stream 6000 + k so bsp, cave and cyclic stay byte-identical.
- Evidence: T-20261116-10
- Scope: skill
- Status: promoted: held by code and a test: `BLOCK_EXIT_P` and `BLOCK_TRIES` in scripts/mpw_places.py, TestBlocks

### L-054 · 2026-11-16 · `blocks-path-bar-needs-restart`: a full block grid can still miss the map-width path bar
- Trigger: the first `check --range blocks` (500 seeds) gave path over diagonal 0.767 at the minimum, 46 steps on a 48-wide map, under the min_path bar.
- Hypothesis: a well-filled grid can still put the goal near the entrance when loops are many.
- Rule: `build_dungeon` restarts a blocks map on a short path too, continuing the same restart counter, so the recipe's `rerolls` counts both causes. After the fix the minimum is 0.833 (50 steps).
- Evidence: T-20261116-11
- Scope: skill
- Status: promoted: held by code and a test: the shared restart counter in `build_dungeon`, tests/test_places.py; references/cli-generate.md

### L-043 · 2026-11-16 · `jps-doors-and-python-speed`: JPS pruning breaks next to doors, and saves expansions but not time in Python
- Trigger: s17 `path --jps` build: dungeon doors forbid diagonals and carry one-way entry, which the JPS paper's uniform grid does not have; the 48-map sweep then showed 3.4 times fewer expansions but 0.39 s against A*'s 0.30 s.
- Hypothesis: pruning at a square is safe only when its 3x3 neighbourhood has uniform moves; the jump loop runs square by square in the interpreter, so pure-Python JPS pays for the scans it saves on the queue.
- Rule: make every square within one step of a door a jump point expanded with all of G.out's moves, and prove JPS against A* to 1e-9 on generated maps with doors before trusting it. Never sell `--jps` as faster in wall time; report expansions and time separately.
- Evidence: tests/test_path.py JumpPoints (MPW_JPS_STATS=1 prints the numbers)
- Scope: skill
- Status: promoted: references/pathfinding.md and references/cli-generate.md; tests/test_path.py

### L-042 · 2026-11-16 · `find-osm-undertriggers`: "find OpenStreetMap data ... tell me the licence" fires mapwright 1 of 3
- Trigger: T-20261116-2: trigger-find-place missed in one run and a rerun pair (1 hit of 3); it was 3/3 in T-20261116-1 after the Step F fix.
- Hypothesis: the prompt reads as a licence question sonnet can answer from memory, and the description says "find" maps of places but does not name OpenStreetMap, Overpass or data licences.
- Rule: closed 2026-11-16. Name the data source and the licence in the description ("finds OpenStreetMap or Overpass data for a place with its licence" plus the example 'find OpenStreetMap data for this area and its licence'). A licence question about a named source reads as answerable from memory unless the description names that source.
- Evidence: T-20261116-2 (1/3 before), T-20261116-4 (3/3 after, decoys 0/4 fired)
- Scope: skill
- Status: retired: closed 2026-11-16, the skill's description names the source and the licence

### L-009 · 2026-11-14 · `landlocked-window-no-drain`: Closed: grandchild of a landlocked window fails bar 1; arid windows sit on bar 7's sample limit
- Trigger: sweep: a grandchild whose window holds no sea fails bar 1 for every river cell (origin/main does the same, so it predates D.3). One arid child had exactly 20 windward samples after the causeway lift, so bar 7 judged a 4.9 vs 5.2 cm/yr desert and failed; before, it had 19 and was skipped.
- Hypothesis: Priority-Flood in a region seeds only from sea cells, so with no sea nothing drains; bar 7 has no margin at its 20-sample floor.
- Rule: closed 2026-11-16 by L-047 `landlocked-window-drains-at-edge` (edge outlets) and L-048 `bar7-arid-floor` (50 cm/yr windward floor, measured in T-20261116-8).
- Evidence: scratch sweep 2026-11-14
- Scope: skill
- Status: retired: closed 2026-11-16 by L-047 and L-048

### L-010 · 2026-11-14 · `bar-must-measure-the-output`: A label bar that reuses the placer's own boxes proves nothing
- Trigger: design of the `check` label bars.
- Hypothesis: if check reads the boxes the placer kept, a placer bug passes its own test.
- Rule: measure labels back from the rendered SVG's attributes (x, y, size, anchor, rotate, letter-spacing) with the width table, and test overlaps and edges on those boxes. Tests force an overlap and an edge cut into an SVG to prove the bar fails.
- Evidence: T-20261114-3
- Scope: skill
- Merged L-031 `line-test-needs-the-clean-render` (2026-11-16): a bare contrast test finds lines everywhere (22 to 33 percent of riverless places). Take the centre-minus-sides colour vector from the clean render at each river sample and count it kept when the styled picture holds a third of it in that direction; always report the noise floor from the same test where the recipe has no line, and keep that number out of the bar (T-20261115-5).
- Status: promoted: AGENTS.md, "When you change a generator" (C-20261221-30); label bars in scripts/mpw_render.py, line test in references/ai-image-models.md

### L-012 · 2026-11-14 · `judge-style-at-full-size`: Monospace labels look garbled when a sheet scales a map down
- Trigger: blueprint labels in a 480 px sheet cell read as noise; at full size they are clean.
- Hypothesis: Courier New strokes and the 2.5 px halo collapse below about 6 px text.
- Rule: judge a style from a full-size render, not from a sheet thumbnail; an OCR bar must run on the full-size PNG.
- Evidence: scratch renders 2026-11-14
- Scope: skill
- Status: promoted: references/cli-render.md, beside `sheet` (C-20261221-30)

### L-020 · 2026-11-15 · `always-draw-then-override`: A replayed parameter must not skip a random draw
- Trigger: regeneration of a city differed in features, names and map.svg.
- Hypothesis: `spokes or rng.randint(...)` drew a number only when spokes was unset; the recipe stores the drawn value, so the replay skipped the draw and every later number shifted.
- Rule: always draw, then override with the stored or given value. Same for battle maps: 'touches the map edge' is not one region; keep the largest edge region and fill the rest, or the entrance can sit in a cut-off strip.
- Evidence: T-20261115-2
- Scope: skill
- Merged L-033 `gate-on-a-recipe-key` (2026-11-16): new generator behaviour runs only when the recipe carries a new key (`params.goal`); `regenerate` passes `legacy=True` without it, new flags default to the old draw order draw for draw, and a fixture written by the old release keeps passing `check` (T-20261115-6).
- Status: promoted: AGENTS.md, "When you change a generator" (C-20261221-30); `legacy=True` in scripts/mpw_places.py

### L-021 · 2026-11-15 · `pole-row-scales-with-width`: a pole bar must name its resolution
- Trigger: sweep: the pole bar (top row std vs texture std) failed 2 of 120 textures at 256 px and passed all at 512.
- Hypothesis: with pixel centres the top row is a circle about pi equator pixels round, so its spread is the texture's local detail at that scale; a sharp feature (an ice crack, a crater rim) crossing the pole raises it, more so at low width.
- Rule: state the width the pole tolerance was measured at and refuse narrower textures; set the limit between the worst correct texture and the best wrong (u, v) one, both measured.
- Evidence: T-20261115-3
- Scope: skill
- Merged L-022 `seam-bar-needs-a-percentile` (2026-11-16): compare a texture seam with the 90th percentile of interior adjacent-column differences (2.5 x, +0.5 grey level), not the median, which is near zero on banded textures (T-20261115-3). General rule: set every bar between the worst correct and best wrong case, both measured.
- Status: promoted: AGENTS.md, "When you change a generator" (C-20261221-30); the pole and seam bars in scripts/mpw_space.py

### L-024 · 2026-11-15 · `chrome-rounds-pdf-page`: a browser PDF page is rounded, so cut the box back yourself
- Trigger: the print bar failed on A3 (MediaBox 841.92 x 1191.12 pt for 841.89 x 1190.55, off 0.57 pt) and A5 with bleed (0.505 pt), and the drawing lost up to one CSS pixel on its right and bottom edges.
- Hypothesis: headless Chrome rounds an `@page` size to whole points, then to 1/300 inch, and lays the page out on a viewport floored to whole CSS pixels, so the page is neither the size asked for nor always as large as the drawing.
- Rule: ask for a page 2 pt larger than needed, then set MediaBox (and BleedBox, TrimBox) to the drawing's rectangle, which hangs from the page's top-left corner, with an incremental update appended to the file; never edit the browser's bytes in place.
- Evidence: T-20261115-4 (60 PDFs, worst difference 0.0001 pt; pypdf, PyMuPDF, mutool and poppler read the update)
- Scope: skill
- Status: promoted: held by code and a test: the PDF page boxes in scripts/mpw_export.py, tests/test_export.py

### L-026 · 2026-11-15 · `hex-has-no-uvtt`: skip the hex Universal VTT export, it has no honest form
- Trigger: the open item "hex battle maps to VTT" from Step D.7.
- Hypothesis: a .dd2vtt holds one `pixels_per_grid` number for a square grid and no grid type, so an importer would lay squares over the hexes and every wall and door would sit on the wrong cell.
- Rule: refuse hex with the reason and send it to `export --to png` (same canvas as map.svg). Tiled's hexagonal orientation (staggeraxis y, staggerindex odd) is the honest hex target and is not built yet.
- Evidence: T-20261115-4
- Scope: skill
- Status: promoted: references/games-film-print.md (Tiled's hexagonal target) and the refusal in `export`; references/cli-export.md

### L-028 · 2026-11-15 · `thin-water-does-not-survive-img2img`: redraw lakes and rivers in code after the pass
- Trigger: first style passes kept the coast and painted over the rivers and the largest lake.
- Hypothesis: a 1 to 3 px line and a small flat patch are texture to the model; even a light repaint replaces them.
- Rule: lakes and rivers go in the code-set layer on top of the styled picture with roads, symbols and labels, and are left out of the land IoU. Measured share the model alone kept: river lines 0.51 to 0.78 at denoise 0.35, 0.39 to 0.54 at 0.45, 0.18 to 0.34 at 0.55; lakes 0.09 to 0.76 at 0.45 (means by look, two worlds pooled).
- Evidence: T-20261115-5
- Scope: skill
- Status: promoted: references/ai-image-models.md; the code-set layer in scripts/mpw_aistyle.py

### L-029 · 2026-11-15 · `denoise-on-the-step-grid`: the denoise typed is not the denoise that runs
- Trigger: the 0.55 and 0.65 columns of the grid ran further from the render than their names.
- Hypothesis: below 1, KSampler takes `steps` steps from the tail of an int(steps / d) step schedule, so the run value is steps / int(steps / d).
- Rule: at 9 steps 0.35 runs as 0.36, 0.45 as 0.45, 0.55 as 0.5625, 0.65 as 0.692. Record both in the sidecar and state a ceiling as the typed value with its run value.
- Evidence: T-20261115-5
- Scope: skill
- Status: promoted: references/ai-image-models.md; tests/test_aistyle.py

### L-030 · 2026-11-15 · `fixed-colour-rules-miss-parchment`: train the land and sea colours on each picture
- Trigger: the fixed water rule of `read` (blue clearly above red) gave a land IoU of 0.26 to 0.41 on the clean ink-and-parchment render, where sea and land are both tan.
- Hypothesis: a style changes what colour the sea is; only the picture itself knows.
- Rule: build a colour table per picture from pixels at least 12 px from the true coast (15-bit buckets, coarser buckets for unseen colours), apply it to every pixel, clean with a 3x3 close and open. The band where a coast can drift is never used for training. On blue-sea looks it agrees with the fixed rule within 0.02 at denoise 0.45 and below.
- Evidence: T-20261115-5
- Scope: skill
- Status: promoted: references/ai-image-models.md; the colour table in scripts/mpw_aistyle.py

### L-032 · 2026-11-15 · `the-look-arrives-after-the-coast-leaves`: img2img alone gives a light repaint inside the bar
- Trigger: the pictures that look most painted (denoise 0.65) failed every bar; the ones that pass (0.45 and below) sit close to the code render.
- Hypothesis: with only the init image holding it, the model trades geometry for style one for one.
- Rule: default and ceiling denoise 0.45; never raise it for a stronger look. A stronger look needs a second hold on the coast (a canny or depth control image drawn from the geometry), which is not built yet.
- Evidence: T-20261115-5
- Scope: skill
- Status: promoted: references/ai-image-models.md; the second hold it asked for is L-061

### L-034 · 2026-11-15 · `squares-forget-one-way`: a square BFS walks through a one-way door both ways
- Trigger: the first cyclic map passed every graph bar but the square-level gate bar found the goal reachable with the lock shut.
- Hypothesis: the route ran up the valve from the key to the goal; squares carry no direction, so the gate looked open.
- Rule: any square walk over a cyclic map uses `door_dist`, which lets a one-way door be entered only from its source side and a locked door only with the key. Measure the cyclic path as the completion walk (entrance to key, key to goal), not the plain shortest path.
- Evidence: T-20261115-6
- Scope: skill
- Status: promoted: held by code and a test: `door_dist` in scripts/mpw_places.py, tests/test_path.py

### L-035 · 2026-11-15 · `corridor-means-no-2x2`: a corridor square is one in no 2x2 open block
- Trigger: the first range run gave bsp a dead-end share of 0 on all 500 maps and counted room corners as corridors.
- Hypothesis: peeling one-neighbour squares stops at any room three squares wide, and a two-neighbour rule catches every room corner.
- Rule: corridor squares are those in no 2x2 open block; dead-end share counts the parts that hang off a single bridge. Check a new metric on a hand-drawn ring and a room-with-stub before trusting a sweep.
- Evidence: T-20261115-6 (the ring scores loop 1, dead end 0; the stub scores loop 0)
- Scope: skill
- Status: promoted: AGENTS.md, "When you change a generator" (C-20261221-30); the 2x2 rule in scripts/mpw_places.py, tests/test_places.py

### L-038 · 2026-11-15 · `road-cost-is-directed`: the road router charges the cell entered
- Trigger: world paths cost 1225.07 one way and 1234.13 the other.
- Hypothesis: `Router.step` multiplies by the terrain of the cell entered and adds a bridge only when entering a river, so the cost is directed even on flat ground.
- Rule: treat world and region graphs as directed: the symmetry bar applies to grids only, and a field (cost to a goal) runs Dijkstra on reversed edges.
- Evidence: T-20261115-7
- Scope: skill
- Status: promoted: references/pathfinding.md; scripts/mpw_path.py, tests/test_path.py

### L-039 · 2026-11-15 · `render-into-recipe-folder-breaks-determinism`: a render saved inside the recipe folder fails the byte-identical bar
- Trigger: Step E: `render DIR -o DIR/map.png --style star-chart` then `check DIR` failed "same seed gives byte-identical files" on sector and system; world and region failed on map.svg after a restyled render overwrote the gen's file.
- Hypothesis: space check compared the folder's file set both ways, so a file the gen never writes counted as a difference; world check compares the gen's own map.svg.
- Rule: fixed in 0.10.1 for space kinds (only files the gen writes must exist and match; extras are ignored). Still: render showcase copies outside the recipe folder or under another name, never over map.svg/map.png.
- Evidence: tests/test_space.py test_rendered_extra_file_does_not_fail_determinism
- Scope: skill
- Status: promoted: references/cli-render.md, beside `sheet` (C-20261221-30); tests/test_space.py

### L-041 · 2026-11-15 · `system-hz-legend-undrawn`: Closed: schematic system view names a green habitable zone it does not draw
- Trigger: Step E system seed 2077 (G9 V): legend says "green: habitable zone 0.88-1.56 AU", the schematic shows no green band, and no planet sits in the zone.
- Hypothesis: the schematic uses equal spacing, so the zone has no x extent; the legend line is shared with the to-scale view.
- Rule: closed 2026-11-16 (session 17): the key follows the drawing. Both views tag the band `class="hz"` and its key `class="legend-hz"`; the schematic with no planet in the zone prints the range without the colour. Test TestSystemHzLegend (40 seeds, both views, both cases seen).
- Evidence: Step E note 2026-11-15; T-20261116-3
- Scope: skill
- Status: retired: closed 2026-11-16, held by TestSystemHzLegend

### L-001 · 2026-11-14 · Web Mercator y: use atanh(sin phi), not log(tan(pi/4 + phi/2))
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: `project webmercator 0 0` gave y = -7.1e-10 m with the log-tan form (T-20261114-1).
- Hypothesis: tan(pi/4) is not exactly 1 in float64; atanh(sin 0) is exactly 0.
- Rule: write Mercator y as R * atanh(sin phi).
- Evidence: T-20261114-1
- Scope: skill

### L-002 · 2026-11-14 · GPX reorders features: waypoints, then routes, then tracks
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: the GeoJSON to GPX to GeoJSON round trip came back in a different feature order.
- Hypothesis: the GPX 1.1 schema requires wpt, rte, trk in that order, so the writer groups them.
- Rule: compare round trips by order within each kind, or order fixtures wpt, rte, trk.
- Evidence: T-20261114-1
- Scope: skill

### L-003 · 2026-11-14 · Robinson uses linear interpolation of the 5-degree table
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: design choice in 0.1.0 for a cheap Robinson with an exact inverse.
- Hypothesis: PROJ uses cubic-spline interpolation; linear gives slightly kinked meridians at 5-degree rows (unverified visually).
- Rule: before Robinson is used for a drawn world map, compare against PROJ's values and switch to the spline if the kinks show.
- Evidence: none yet
- 2026-11-14 closed: switched to PROJ's spline coefficients (robin.cpp). PROJ declares them as C floats; with double values y missed builtins.gie by 3 mm, rounded to float32 it matches to 4e-7 m. The float32 table does not meet exactly at the 5-degree nodes, so forward-then-inverse misses by up to 2e-5 deg there, in PROJ too; the round-trip bar for Robinson is 5e-5 deg (T-20261114-2).
- Scope: skill

### L-004 · 2026-11-14 · Priority-Flood lakes can get two outlets; fix by re-treeing, then lift
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: after re-treeing lakes with 1e-9 steps, 113 river cells failed the downhill bar (mesh.json rounds to 9 decimals), and some lakes had two spill points.
- Hypothesis: a flooded flat can be entered from two spills at near-equal levels; tiny epsilons vanish in rounding.
- Rule: inside raised flats route along the flood's push parent; give a lake with more than one exit a BFS tree to its lowest exit; then walk the receiver tree up from the sea and lift each cell to at least receiver + 1e-7. Never add epsilons smaller than the stored precision.
- Evidence: T-20261114-2
- Scope: skill

### L-005 · 2026-11-14 · Child coast drifts past 1 parent spacing where parent heights are near 0
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: the zoom bar failed (max 1.1-2.3 parent spacings) on flat low coasts and one-cell inland seas; detail noise and 3-nearest IDW put the zero line on the other side of a parent cell from the parent's linear coast.
- Hypothesis: the parent's coast is the zero line of its triangle surface, not of the IDW field.
- Rule: take each child cell's land/sea side from the parent's barycentric surface; let noise flip it only within a band of the parent coast, band = max(0, 0.8 parent spacing - 1.2 child spacing). Scale the detail amplitude with parent spacing.
- Evidence: T-20261114-2 (70 child maps, max 0.841)
- Scope: skill

### L-006 · 2026-11-14 · Embedded RGB PNG drew blank: width passed as bytes per row
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: map.svg showed only the sea colour.
- Hypothesis: the PNG width was len(row) of an RGB bytearray, three times the pixel width.
- Rule: for RGB rows pass len(row) // 3; render the SVG once with headless Chrome and look before trusting it.
- Evidence: T-20261114-2
- Scope: skill

### L-007 · 2026-11-14 · A child map floods parent settlements into new lakes and sea
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: bar 13 failed in a 20-seed sweep: parent settlements sat up to 38 km (2.4 parent spacings) inside a lake the finer child surface made, and parent road vertices snapped onto 2-cell islets in a child inlet.
- Hypothesis: settlements score high on lake shores and coasts, and the child's IDW plus detail noise fills shore valleys and shifts the coast inside its band.
- Rule: before child hydrology, lift child cells under parent settlements and sampled parent road points to just above sea level; after it, lift any of them a new lake covers to lake level + 1e-4 and route again (up to 3 passes). Snap within 1 parent + 1 child spacing; a road piece that crosses into another child landmass starts a new piece instead of dropping the road.
- Evidence: 20 seeds x 5 maps at 4k cells and 4 seeds at 16k: bar 13 max shift 3 km, road points max 3 km.
- Scope: skill

### L-008 · 2026-11-14 · Name and road layers must run on the rounded mesh
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: design: check and child maps rebuild sea, land, range and river-stem ids from mesh.json to match parent names by id.
- Hypothesis: build_mesh neighbours come from unrounded points; mesh.json stores 6 decimals, so a near-cocircular quad can flip and component ids could differ.
- Rule: build the human layer from the mesh dict as written (rounded values, _neighbours), never from the in-memory arrays.
- Evidence: bars 11 and 13 pass across the sweeps.
- Scope: skill

### L-011 · 2026-11-14 · The width table must be wider than the fonts the stacks name
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: first table had Georgia Italic 'r' (0.461 em) and Verdana '.' above the table value.
- Hypothesis: a too-narrow estimate lets drawn text overflow its collision box, so labels touch while the bar passes.
- Rule: keep em_width at or above every font in the style stacks; a test compares it with system TTF hmtx (Georgia, Arial, Palatino, Times) and skips where none exist. For monospace styles use a fixed 0.62 em.
- Evidence: T-20261114-3
- Scope: skill

### L-013 · 2026-11-14 · A 3x3 majority filter rounds square corners
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: a traced 20x20 square came back with corners cut (x 1.1 and 2.9 instead of 1 and 3) after `clean` with "5 of 9".
- Hypothesis: a corner pixel has only 4 set in its 3x3, so a plain majority clears it.
- Rule: vote with hysteresis: 6+ sets, 3 or fewer clears, otherwise keep. Specks and one-pixel strokes still go.
- Evidence: T-20261114-4
- Scope: script

### L-014 · 2026-11-14 · Filling small holes in a water mask also fills small islands
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: `--fill-holes 2000` cut label-halo noise on a full render but pushed recipe-to-traced p95 from 3 px to 19 px.
- Hypothesis: an island is a hole in the water polygon, the same shape as a label box.
- Rule: keep `--fill-holes` at 0 by default; state that label, legend and scale boxes over the sea show as holes.
- Evidence: T-20261114-4
- Scope: script

### L-015 · 2026-11-14 · Lakes are vector overlays, not in the land raster
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: tracing the stdlib land raster gave recipe-to-traced p95 of 46 px when lake rings were in the reference.
- Hypothesis: `land_rows` paints only z < 0 as sea; lakes are drawn later as SVG paths.
- Rule: compare a raster trace with coast lines only; compare a full browser render with coast plus lakes.
- Evidence: T-20261114-4
- Scope: tests

### L-016 · 2026-11-15 · An API key in a URL leaks into the cache name and the credit files
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: OpenTopography takes its key as a query parameter, so the natural URL to cache and record holds the key.
- Hypothesis: anything keyed on the full URL (cache hash, sources.json, CREDITS.txt) would store the secret.
- Rule: add the key only to the outgoing request; strip key-like parameters (api_key, key, token) before hashing or recording. A test checks the files.

### L-017 · 2026-11-15 · A rate limit kept in memory resets every run
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: Nominatim's 1 request per second covers the application, but each `mpw.py` call is a new process.
- Hypothesis: back-to-back CLI calls would each send at once and break the policy.
- Rule: keep the last request time per source in the cache folder (rate.json) and wait against it. A test runs two Http objects on one clock.

### L-018 · 2026-11-15 · Recursive lot cuts strand inner lots without a street
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: first city check: 891 of 1001 lots had no edge on the block boundary.
- Hypothesis: cutting across the long axis again and again leaves middle pieces whose every side is a cut.
- Rule: keep a cut only when both halves still have an edge on the block boundary; try the other axis, else stop splitting. The bar measures frontage from the stored lots, with 0.02 m tolerance for 2-decimal coordinates.
- Evidence: T-20261115-2
- Scope: skill

### L-019 · 2026-11-15 · A straight chord between far-apart ring nodes cuts through the wall
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: the wall bar found 4 to 10 streets crossing the wall; the ring outside the wall has only gate nodes, 60 degrees apart, and its chords dip inside.
- Hypothesis: a chord at radius r spanning angle a sits r cos(a/2) from the centre.
- Rule: draw ring streets, block sides and the wall as arcs with a point every 7.5 degrees. Count a crossing only when segments properly cross; a street ending on the wall is not a crossing.
- Evidence: T-20261115-2
- Scope: skill

### L-023 · 2026-11-15 · `hull-needs-a-space-row`: a hull that fills the grid leaves no outside for the airlock
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: every 16x11 deck failed with no airlock: the hull reached row 1, its wall row 0, and the outer door had no space square beyond it.
- Hypothesis: the half-beam was (H - 3) // 2, which leaves a wall row but no row of space.
- Rule: keep one row of space beyond the hull wall on each side ((H - 5) // 2); the airlock bar checks the outer door opens onto a space square.
- Evidence: T-20261115-3
- Scope: skill

### L-025 · 2026-11-15 · `sidecar-rounding-eats-the-step`: a scale written with too few digits breaks the read-back
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: heightmaps read back through their own sidecar missed the half-step bar by 0.0002 m.
- Hypothesis: metres per step rounded to 8 decimals is multiplied by up to 65535 on the way back, and min_m rounded to 4 decimals adds its own error.
- Rule: write metres_per_step with 12 decimals and min_m and max_m with 6; the test reads the file with the sidecar's numbers only, never the exporter's variables.
- Evidence: T-20261115-4
- Scope: skill

### L-027 · 2026-11-15 · `uvtt-alpha-first-closed-doors`: Universal VTT colours are AARRGGBB and an open portal is a window
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: source pass 3 read the Foundry importer: it drops the first two characters of a colour, reads `closed: false` as a window, and builds its own door wall from a portal's bounds.
- Hypothesis: a colour written RRGGBBAA still parses and only looks wrong in play, and an open door or a wall left under a door loads without any error.
- Rule: write `ffRRGGBB`, `closed: true` for every door, and leave the wall gap at each portal; `uvtt_bars` checks all three on dungeon, battle and deck exports.
- Evidence: T-20261115-4 (the 0.5.0 exports already met all three; the bar now fails each forced break)
- Scope: skill

### L-036 · 2026-11-15 · `h-is-taken`: a heuristic method named h shadowed the grid height
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: the first `path` run died with "'int' object is not callable" on G.h(...).
- Hypothesis: the graph classes store the grid height as self.h, which hides a method of the same name.
- Rule: never give a method a one-letter name a map class may also use for a size (w, h, x, y); the estimate is `est`.
- Evidence: T-20261115-7
- Scope: skill

### L-037 · 2026-11-15 · `tobler-flat-is-5-0367`: Tobler on the flat is 5.036742 km/h, not 5.037
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: a flat-leg test against d / 5.0374 failed by 1.6e-4 h.
- Hypothesis: 6 exp(-0.175) = 5.036742; 5.037 and 5.04 are that number rounded, so a 1e-6 bar against d / 5.037 cannot hold.
- Rule: test travel times against the formula (`TOBLER_FLAT`), and the published table only to its 0.01 km/h.
- Evidence: T-20261115-7
- Scope: skill

### L-040 · 2026-11-15 · `grid-map-title-ignored`: render --title did nothing on city, dungeon and battle maps
- Archived: enforced by tests or code (consolidation 2026-11-16, C-20261116-3).
- Trigger: `render DIR --title "The Sunken Vault"` still showed the generated name.
- Hypothesis: cmd_render sent places kinds to mpw_places.render_svg without the title.
- Rule: fixed in 0.10.1 (title replaces the recipe name in the label); space kinds now warn on stderr that --title is unused. The gen's map.png on grid maps is the unlabelled VTT image: render a labelled copy to another file.
- Evidence: tests/test_places.py test_cli_gen_check_render
- Scope: skill

### L-022 · 2026-11-15 · `seam-bar-needs-a-percentile`: compare the seam with the 90th percentile, not the median
- Archived: merged into L-021 (2026-11-16, C-20261116-3).
- Trigger: a gas giant with smooth bands failed the seam bar at 1.5 x the median adjacent-column difference while its seam was continuous.
- Hypothesis: most columns of a banded texture barely change, so the median is near zero, while a storm or crater crossing the seam makes one column pair as large as any interior pair with a feature.
- Rule: compare the seam with the 90th percentile of interior adjacent-column differences (2.5 x, +0.5 grey level); a (u, v) sampled texture still fails it by 5 to 20 times.
- Evidence: T-20261115-3
- Scope: skill

### L-031 · 2026-11-15 · `line-test-needs-the-clean-render`: a bare contrast test finds lines everywhere
- Archived: merged into L-010 (2026-11-16, C-20261116-3).
- Trigger: "is there a line here" fired on 22 to 33 percent of places with no river on the clean render (biome patches, hillshade).
- Hypothesis: contrast with both sides is common in a textured picture; a river is contrast in one colour direction at a known place.
- Rule: take the centre-minus-sides colour vector from the clean render at each river sample and count the river kept when the styled picture keeps a third of it in that direction. Always report the noise floor from the same test where the recipe has no line (means by look: 0.01 to 0.04 on ink and watercolour, 0.09 to 0.26 on atlas and satellite), and keep the number out of the bar.
- Evidence: T-20261115-5
- Scope: skill

### L-033 · 2026-11-15 · `gate-on-a-recipe-key`: key new generator behaviour on a recipe field old recipes lack
- Archived: merged into L-020 (2026-11-16, C-20261116-3).
- Trigger: adding a goal, wall cleanup and a new entrance to `gen dungeon` would change every file a 0.7.0 recipe regenerates.
- Hypothesis: a version-string comparison breaks when tests call the generator with its default version, and a new flag default that changes the draw order breaks the old seed (L-020).
- Rule: new behaviour runs only when the recipe carries the new key (`params.goal`); `regenerate` passes `legacy=True` without it. New flags default to the old behaviour draw for draw (the cave border test keeps its short-circuit, so border squares draw nothing). Keep a fixture written by the old release and run `check` on it.
- Evidence: T-20261115-6 (both 0.7.0 fixtures byte-identical; the cave defaults redraw the 0.7.0 cave cell for cell)
- Scope: skill
