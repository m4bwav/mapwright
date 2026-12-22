# AGENTS.md

Rules for any AI agent working in this repository. `CLAUDE.md` imports this file.

## What this is

mapwright: one hub skill, `skills/mapwright/`, for maps of real, fantasy and sci-fi worlds (read, write, find, generate). `scripts/mpw.py` is the CLI, `references/` the research (load one file when a step needs it), `ai-docs/` the plans, log and handoff (start with `ai-docs/HANDOFF.md`; decisions in `ai-docs/plans/design.md`).

## Rules

- Scripts: Python 3.9+, standard library only. numpy, shapely, pyproj, GDAL and geographiclib are optional, probed by `mpw.py doctor`, and never imported at the top level (a test checks this). UTF-8, LF.
- Proof bars are numbers: format round trips within 1e-7 degrees, projection round trips within 1e-9 degrees, equal-area ratios within 1e-6, distances against published values to 1 mm. Never loosen one without a new measurement written in TESTS.md.
- Every change gets a test. Run `python -m unittest discover -s tests`.
- Never say "codemap" or "map this repo" in a description: that is evergreen-map's ground. Choropleths belong to chartwright.
- Never ship maps of published settings or scraped commercial tiles in the plugin, examples or tests.
- A release bumps `plugin.json`, `.claude-plugin/plugin.json`, `VERSION` in `mpw.py`, `metadata.version` in SKILL.md and the CHANGELOG together.
- No private names, hostnames or paths in public files. Plain short sentences, no em dashes, relative links. No AI attribution anywhere.

## When you change a generator

- Same seed, same bytes. Draw a new random field from a stream of its own (`P.Rng(seed, <unused number>)`), a fixed number of times per item. When a value can be given or stored, draw it anyway and then override it: a skipped draw shifts every later one.
- New default behaviour gets a recipe key, and a recipe without the key keeps the old behaviour (`params.goal`, `params.climate`). A folder written by the last release must still pass `check`.
- Keep derived flags out of scoring. Generate before and after, strip the new keys and compare the bytes.
- A bar measures the finished file, not the numbers the generator kept: labels are measured back from the SVG. Set its limit between the worst correct case and the best wrong one, both measured, and write down the size it was measured at.
- Try a new measure on a map drawn by hand before trusting a sweep: the first dead-end measure scored 0 on all 500 maps.
- Anything that blocks movement keeps the open ground in one piece. Count the open regions before and after each clump and take it back when the count changes.
- A formula or a year from a book is checked against the paper or the source before it becomes a bar. Where sources disagree, the bar warns and does not fail.

## Commands

- Tests: `python -m unittest discover -s tests`
- The same tests faster, one process for each file: `python ai-docs/tools/suite.py`
- Version in all four files at once: `python ai-docs/tools/bump.py X.Y.Z`
- Doctor: `python scripts/mpw.py doctor`
- Inspect: `python scripts/mpw.py inspect tests/fixtures/track.gpx`
- Distance: `python scripts/mpw.py measure distance -41.32 174.81 40.96 -5.50`
- Gallery commands still work: `python ai-docs/tools/gallery_run.py <wiki-clone> <page> <work folder>`. Run it after a change to `import` or a drawing style, look at old and new side by side, and replace the pictures that changed.
- Definition of done for a wiki gallery item (wikiwright 1.4.0 rule, owner 2026-12-19): every image or player on a gallery or sample page has a brief description or bold label before it and, after it, a copyable code block with the exact command and seed (or the prompt, model and seed) that made it. Split a gallery into category sub-pages once a page passes about 3-5 examples per topic or 15 items. Run `python <wikiwright>/skills/wikiwright/scripts/wikiwright.py check <wiki-clone>` to 0 errors before pushing the wiki.
