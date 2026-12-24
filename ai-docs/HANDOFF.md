# HANDOFF: mapwright

Status: finished (session 46, 2026-11-17: three more books distilled and applied to references, no release since the change is docs only; session 45 reopened for four books, built and released 0.25.0). 0.25.0 released and installed: climate model 2 (PR #72), `sky` charts and sky period rules (PR #70), orbit physics and companions in gen system (PR #71). Tests 301 pass + 2 skip. Book notes in Ai/technique-harvest/ai-docs/books (geosystems-christopherson-birkeland, rosenfelder-planet-construction-kit, nick-kanas-star-maps, traveller-world-builders-handbook). Waiting on the owner: nothing; other 'wanted' books need him to supply them. Wiki at 0.25.0 (ea28d15; verify script and output in notes/2026-11-16-wiki-verify.*). Next, optional: (0) bug: gen system --sector-seed 5 --hex 0102 makes M8 V while sector.tab says G8 V (--tab pins only the class letter, gives G5 V); make the per-place system honour the sector's star; sky-sample shows 15 of 16 labels; (1) seasonal rain so climate model 2 makes s/w/Am/Aw; check the typed station normals against a source; (2) constellation figures/boundaries dial (L-071); (3) skipped gen system items listed in PR #71; (4) corridor for cave; (5) heavy worth A/B once there is real use; (6) round 3 book builds R3-1..R3-12 in notes/book-build-backlog.md: tactile render/check/export, sky figures/boundaries dial (L-071), horizon view, ecliptic, deep-sky symbols, Milky Way, screenprint style, --rough, pictorial POI icon layer, --compress. Before declaring 'finished' again, check the books the owner has supplied (the books folder named; ask, or read the git-ignored ai-docs/books/local-paths.md) against books.md. Each release: update the wiki in the same session. Next free IDs: L-077, T-20261116-34, C-20261116-19. Beat: three communities stay no-asks. Subagents run on Opus 5.5, effort low; give code agents disjoint modules and ID ranges, keep version, CHANGELOG and SKILL.md with the master.

2026-12-13: 1.3.0 adds eight map types (`gen nodemap|roomgrid|platformer|wfc|skirmish|metro|maze|realms`), see [log/2026-12-13-120000-eight-map-types.md](log/2026-12-13-120000-eight-map-types.md). Next, optional: a label placer for metro stations; recheck the metro, maze and realms sources; Metroidvania world maps with ability gates.

2026-12-13 later: 1.4.0 released: metro label placer, `gen metroidvania`, seasonal rain with `render --style koppen`, sector star kept in `gen system`, sky labels (see [log/2026-12-13-180000-optional-items.md](log/2026-12-13-180000-optional-items.md) and [log/2026-12-13-200000-release-1.4.0.md](log/2026-12-13-200000-release-1.4.0.md)). README strip gains a row of game maps and Koppen (47 maps); wiki Gallery gains a 'Game maps and climate' section, Generate-Game-Maps gains Metroidvania, Styles/Commands list koppen, fantasy and limned, Generate-Space documents the full-star pin and `--sector-size`/`--sector-density`. Open, optional: Cs (Mediterranean) is rare, one or two cells a world, since little rain falls on 30-40 deg west coasts; `gen wfc`, `gen platformer` and `gen roomgrid` render too plain or small for the README strip (kept off it); realms draw as blocky cell squares; Generate-Worlds sample bar output on the wiki is still from 0.25.0.

2026-12-06: 0.42.0 released (PR #103): `relief` command for real places, `MAPWRIGHT_PNG_SCALE`, wiki Gallery (26 maps with commands), README strip. Reddit drafts: [notes/2026-12-06-reddit-showcase.md](notes/2026-12-06-reddit-showcase.md). Waiting on the owner: posting to Reddit (drafts get rewritten first). Next, optional: better battle, cave and to-scale system renders for a second gallery round; OSM rivers and roads over relief maps.

2026-12-06 later: 0.43.0 released (PRs #105-#109): fantasy style (worlds, regions, cities), old-school/vellum/battlemat looks, cave chambers, lava glow, swamp and road battle maps, system charts (schematic/scale/log), sector and deck redesign, planet globe and clouds, relief with Natural Earth water, frame, graticule, numpy path. Wiki Gallery rebuilt (34 maps). Open, optional: curved sea labels (label bars read x,y from text elements, needs rework first), ice symbols on arctic fantasy maps, hex battle maps still flat, city generator puts the sea far from town, sol8 cave fills half its canvas, rings on gas giants.

2026-12-11: 1.1.0 in a pull request, not merged or released: `site --views all` writes the aerial, topo and aerial-with-contours sheets on one frame from one run; new [references/site-maps.md](../references/site-maps.md) (how to make site maps for land and real estate) and `scripts/data/site-sample.geojson` (invented lots). Built on a machine with no route to the tile servers, so every test uses stub tiles. Open: draw the sample with real tiles and look at it (move the invented lots if they land badly), then the wiki: a "Site maps" section on the Gallery page, a Site-Maps how-to page and a README strip row. Drafts and the checklist: [notes/2026-12-11-site-maps-wiki-draft.md](notes/2026-12-11-site-maps-wiki-draft.md). Two unit tests fail on that Linux machine for reasons that predate the change (TESTS.md T-20261211-1); rerun on Windows before the release.

2026-12-11 later (Windows): site maps live on the wiki (Gallery section, Site-Maps page, sidebar, Home; wiki 17a9cb9, pushed on the owner's yes before the release). PR 113 also gained `site --outlines` (credit line source) and own-colour outlines drawn inside their lot. Windows tests 493 pass, 2 skip. Sample lots kept where they were. PR 113 shipped in 1.2.0; the own-colour fix and README row shipped in 1.2.1. Nothing open on site maps. The wiki pre-push hook pointed at a removed wikiwright-prepush folder; fixed in the local wiki clone only.

2026-12-14: 1.5.0 adds `gen geology` and `gen tectonic` plus the polywright 3D hand-off; see [log/2026-12-14-geologic-maps.md](log/2026-12-14-geologic-maps.md). Wiki: Geologic-Maps page and Gallery section.

2026-12-21: wishlist from an r/mapmaking thread recorded in [notes/2026-12-21-mapmaking-wishlist.md](notes/2026-12-21-mapmaking-wishlist.md): 11 requests in 5 groups (import and edit, analysis layers on an existing map, texture symbols, picture reprojection, hex overlay and sub-hex maps), each with what 1.5.0 does today and the gap. Nothing built. Most rows wait on one step: turning an outside map into a recipe folder. Docs only, no version bump.

Continue prompt: [plans/mapwright-continue-prompt.md](plans/mapwright-continue-prompt.md)

## Wishlist build

Prompt: [plans/2026-12-21-wishlist-continue-prompt.md](plans/2026-12-21-wishlist-continue-prompt.md). This section is its state.

- Status: in progress, second pass (2026-12-23). Every row W1 to W14 has shipped at least once. What is left are the gaps under Next.
- Shipped: W1 first part in 1.6.0 (`import` for pictures, heightmaps, GeoJSON and Azgaar `.map`), 1.6.1 (`--ignore` boxes on pictures), 1.7.0 (Watabou dungeon and city exports). W1 is done. 1.8.0 (W3, W4, W7: `--km`, measured agreement, realms with the true coast). 1.9.0 (W6: estimated heights, mountain marks, lost lakes fixed). 1.10.0 (W8: `render PICTURE` with drawn symbols, `scripts/mpw_texture.py`). 1.11.0 (W10: `render MAP --hexes`, `scripts/mpw_hexes.py`). 1.12.0 (W11: `gen hexcrawl --parent DIR --hex`, `scripts/mpw_subhex.py`). 1.13.0 (W9: `project MAP --from A --to B`, `scripts/mpw_project.py`). 1.14.0 (W5: plates fitted to an imported map, `scripts/mpw_plates.py`). 1.15.0 (W2: `edit WORLD ...`, `scripts/mpw_edit.py`). 1.16.0 (second pass: 16-bit heightmaps in `project`, `--avoid` for symbols). 1.17.0 (second pass: `edit` takes shapes from GeoJSON). 1.18.0 (second pass: `remake`). 1.19.0 (second pass: drawn peaks found by shape, `scripts/mpw_symbols.py`). 1.20.0 (second pass: borders and capitals of the imported map, `realm_plan` in `scripts/mpw_more.py`). 1.21.0 (second pass: `render --realms`, `scripts/mpw_borders.py`; W5 without heights closed with a reason, TESTS T-20261222-7). 1.22.0 (second pass: `import --border-colour`, `scripts/mpw_regions.py`, TESTS T-20261222-8). 1.23.0 (second pass: `import map.png places.csv`, `read_list` in `scripts/mpw_import.py`, `_pointed` in `scripts/mpw_human.py`). 1.24.0 (second pass: `render --gyres`, `scripts/mpw_gyres.py`). 1.25.0 (second pass: `import --height-colours`, `scripts/mpw_tints.py`). 1.26.0 (second pass: `import --biome-colours`, `drawn_biomes` in `scripts/mpw_import.py`). 1.27.0 (second pass: `read` lists legend colours, `scripts/mpw_legend.py`). 1.28.0 (second pass: realms grown from names, `_seat_realms` in `scripts/mpw_more.py`). 1.29.0 (second pass: round humps, `domes` and `arches` in `scripts/mpw_symbols.py`; `render --peaks`). 1.30.0 (second pass: `--shaded-relief`, `scripts/mpw_shading.py`). 1.31.0 (second pass: `render PICTURE --symbols-from DIR`). 1.32.0 (second pass W2: `serve WORLD --edit`, `scripts/mpw_draw.py`, `scripts/data/draw.html`). 1.33.0 (second pass W1: `serve PICTURE --out NEW`, `scripts/mpw_marks.py`, `scripts/data/marks.html`). 1.34.0 (second pass W1: lettering and frames, `_rims` and `_frame` in `scripts/mpw_import.py`). 1.35.0 (second pass W1: Azgaar cells and JSON, `scripts/mpw_azgaar.py`; the real saves are in that project's `tests/fixtures`). 1.36.0 (second pass W1: maps drawn in lines, `scripts/mpw_outline.py`). 1.37.0 (second pass W1: rivers and lakes by line colour, `scripts/mpw_lines.py`). 1.38.0 (second pass W6: hill arcs, `hills` in `scripts/mpw_symbols.py`). 1.39.0 (second pass W1: towns by their dots, `scripts/mpw_towns.py`). 1.40.0 (W12: plates drawn by hand, `scripts/mpw_bounds.py`, page `scripts/mpw_sketch.py`). 1.41.0 (W13: plates run forward, `gen drift`, `scripts/mpw_drift.py`, strip and plate map in `scripts/mpw_strip.py`). 1.42.0 (W14: `gen drift --back`, `scripts/mpw_back.py`). 1.43.0 (second pass W1: real exports of Azgaar and Watabou, lakes, names, villages; `scripts/mpw_azgaar.py`, `scripts/mpw_watabou.py`). 1.44.0 (second pass W14: whole globes, `scripts/mpw_globe.py` for the fit on the ball, `scripts/mpw_pangaea.py` for the run and its pictures; `--beside`, `--cut`). 1.45.0 (second pass W14: lands of a region completed beyond the frame, `scripts/mpw_beyond.py`; `--no-beyond`).
- In flight: W1 with W6, finding every town or tree that looks like one you point at. A branch exists once it is pushed: `symbols-like-this`.
- A past world (`gen drift --back`, 1.42.0, `scripts/mpw_back.py`) is one too, of version `back-1` (a flat map), `back-2` (a whole globe) or `back-3` (a region whose lands were completed beyond the frame; `wide` in `drift.json` holds the wider mesh): `drift.json` holds a turn and a shift, or a turn about a pole, for every land, `max_places` is -1, and `mpw_drift.backward(DIR)` tells the two apart. The strip of both is `mpw_strip.page`.
- A drifted world is an ordinary world built by `mpw_import.build` from an import.json of version `drift-1`; its run is `drift.json`, made again by `mpw_drift.result`. `edit` and `names` copy the run and rewrite `history.txt` (`tell`).
- For later rows: imports live in `scripts/mpw_import.py`; `build` turns import.json into the folder and `estimate_heights` fills in heights when the input has none (gated on the import.json version, so older folders rebuild unchanged). `edit` replays the list `edits` over the first world (`scripts/mpw_edit.py`); `gen_world` and `build` hand it what they held in memory through `keep`.
- Waiting on the owner: nothing. The set `mapwright-past-2` was answered on 2026-12-23 and is closed. Whole continents on a map of the whole world: "Yes: whole continents, leave it as it is". The made-up parts beyond the edge of a region map: "Believable: complete the lands this way", so completing them stays the default and `--no-beyond` the way out. W14 is finished. The set before it, `mapwright-past-1`, was answered on 2026-12-22 and is closed: "Not convincing: rework the matching first", because the past map showed only the parts of the continents inside today's frame. 1.44.0 and 1.45.0 mend that. The tool's own first guess stays first (`total` in `assemble` of `scripts/mpw_back.py` is right as it is).
- The plate tools question was answered on 2026-12-22 with all three: W12, W13 and W14, all shipped. That set is closed.
- Next: the second pass gaps, most useful first:
  1. W1: towns drawn as rings, squares or houses; fewer wrong finds among drawn trees (`mpw_towns.py`, 58 percent right in the fantasy style). W6: forests drawn as trees.
  2. W4: let the climate read the gyres (needs a new recipe key, and a measure that says it is better than the rule).
  3. A few ordinary worlds of 1,000 cells fail the bar on inland rain (3 of 40 seeds, such as 6). Measure and mend it, or say why not.
  4. W2: erosion after an edit is closed with a reason (TESTS T-20261222-14). Watabou's neighbourhood generator is untried: the author's site does not list it, so no export could be made.
- When these are done or closed with a reason, write `Status: finished`.
- Each row that shows something also gets a picture on the wiki page Gallery-Your-Own-Maps, and a line or tile in the README (asked for on 2026-12-21).

## Request (2026-11-14)

"can you create a prompt for an evergreen mapmaking plugin? for reading, writing, finding, and generating life-like and fantasy maps and for science fiction"

## Request (2026-11-15)

"it should be familiar with different map generation in games and pathfinding". Added to the todo list: research files references/game-map-generation.md and references/pathfinding.md (started 2026-11-15, session 13), then a hub skill pointer, `explain` entries, and build rows (a `path` command and path bars in `check`) in ai-docs/notes/book-build-backlog.md.

## Next

1. Images and wiki done 2026-11-14 (PR #3 banner + social preview, set in Settings; wiki live at 0.2.0, note ai-docs/notes/2026-11-14-github-wiki.md). At each release rerun the wiki verify script and diff. D.5 done; open: OCR on real maps (no tesseract), a measured reading set for names/legend/scale (Step D "Reading pictures" share), wiki not yet updated to 0.3.0. D.4 open items (LEARNINGS L-010..012): OCR bar untested (no tesseract), straight river labels, star-chart has no catalogue stars, blueprint labels garble when a sheet shrinks.
2. Open issues from D.3 (LEARNINGS L-009): a grandchild window with no sea fails bar 1 (predates D.3); one dry child sits on bar 7's 20-sample edge; no ferries yet (islands get their own road nets).
3. Done: hero banner, social preview, wiki (see 1).
4. Run evergreen-convert on mapwright (adds evergreen.json) so `harvest targets` picks up harvest.json.
5. Then: read/trace, find/fetch, gen city/dungeon/battle, space gens, export, aistyle.
6. Source pass 3 in small batches (~170 unverified marks; priority never-scrape terms, tabletop formats, Snyder values).
7. Beat: read AI rules of r/mapmaking, r/cartography, Cartographers' Guild before any asks.

## Owner's answers (ask/mapwright-setup-1, answered 2026-11-14, set closed)

- Name: mapwright (final).
- Repository: public now (create m4bwav/mapwright public when the first code lands).
- First maps: none of the owner's projects at first; design so the gaming and learning plugins (studywright/studyquest, ludowright, grindwright, engine plugins) can call it. Step E picks examples from those plugins' needs.
- AI styling: optional; the plugin must know the latest non-AI and AI map generation methods.
- Keyed services: free keys allowed (no paid plans).
- Beat: engage where communities allow AI-assisted questions.

## Waiting on the owner

Nothing open. Books: add a books question to the next askwright set if more are wanted.

## Guesses made while writing the prompt (small rulings, change freely)

- One plugin for all three kinds of world, not three.
- Choropleths and other statistical maps: ownership to be settled with chartwright in the design note.
- The everscout beat starts read-only, since hand-drawn map communities are often hostile to AI art.
- Maps of published settings are never shipped in the plugin, examples or tests.

## Permission grants

None yet.
