# mapwright: build the r/mapmaking wishlist

This prompt does not change between sessions. State lives in the "Wishlist build" section of [../HANDOFF.md](../HANDOFF.md). Work in the mapwright repository (public, default branch `main`). Read [AGENTS.md](../../AGENTS.md) first and follow it.

## Goal

Build the rows of [the wishlist](../notes/2026-12-21-mapmaking-wishlist.md) (W1 to W11) so mapwright helps with a map the user already has: bring it in, change it, and work out what follows from it. The work is done when every row has shipped in a release, or is marked in the wishlist as declined with the reason, and the HANDOFF section says `Status: finished`.

## 1. Load state

1. Fetch, then make your own worktree and branch off `origin/main` for each piece of work. Never switch the shared clone's branch. Remove the worktree after its merge.
2. Read from your worktree, not the shared clone, which may be behind: the "Wishlist build" section of HANDOFF.md, the newest event files in [../log/](../log/), the wishlist, and the scoping note of any row in flight (`ai-docs/plans/wishlist-W<n>.md`).
3. Load the hub skill `skills/mapwright/SKILL.md`. Per row, load only the reference files that row names below.
4. Read the answers in any askwright set HANDOFF names for this work. Apply each answered set, then consume it.
5. Run `python scripts/mpw.py doctor` and note which optional libraries this machine has.

## 2. Rules for every row

- Look before building. Check `python scripts/mpw.py <command> -h` and the references. Extend an existing command before adding a new one. Imported maps become ordinary recipe folders, so every existing command can run on them.
- Scope first. Before any code, write `ai-docs/plans/wishlist-W<n>.md`: the problem the row solves in one sentence, the inputs, the outputs, the numeric bar that proves it works, and what it will not do. Decide small calls yourself and flag them in the PR and the log. Put larger calls on an askwright page, build the recommended default meanwhile, and do not wait.
- Bars are numbers (AGENTS.md). Write each new bar and its first measurement in TESTS.md. Every change gets a test.
- Standard library only on the main path. numpy, GDAL and the other optional libraries may add a faster path, probed by `doctor` and never imported at the top level.
- Say plainly what is an approximation. Help text, references and README call a rule of thumb a rule of thumb, never a simulation of the real thing.
- Build from published methods, cited in `references/`. Never copy a commercial tool's behaviour, interface or presets. Reading another program's file format to import it is fine.
- The CHANGELOG "because" line names the problem the row solves, in neutral voice. No personal names anywhere in the repository.
- Pictures a person will judge go through artwright-judge blind pairs first, then to the owner on an askwright page. Waiting on that review never stops other rows.
- Never post or announce anything on r/mapmaking or any other community. The beat rule in HANDOFF.md keeps them read-only.
- Ship each row on its own: branch, PR, tests, the version bump in every file AGENTS.md lists, CHANGELOG, README, skill text and wiki in the same session (wikiwright `check` at 0 errors before the wiki push). Squash-merge once checks pass, then tag and release. Then update the row in the wishlist: its "Today" cell says what shipped and in which version, its "Gap" cell what is still missing.
- Tests: `python -m unittest discover -s tests` takes several minutes on Windows, so run it in the background. Two tests fail on Linux only (TESTS.md T-20261211-1).
- At most one heavy subagent at a time. Give it a disjoint module and its own ID range. The version, CHANGELOG and SKILL.md stay with the main session.

## 3. Order of work

Most rows wait on W1, so it comes first. A later row may move up when an earlier one is blocked.

1. **W1 import.** An import step (a new command, or a mode of `read`) turns an outside map into a recipe folder: a picture through colour classes (`read`, `trace`), a heightmap with a world file (`inspect`), GeoJSON outlines, then Azgaar `.map` and Watabou JSON ([fantasy-maps.md](../../references/fantasy-maps.md) section 9). Layers the input lacks, such as heights or the latitude band, come from flags or stated defaults, and the recipe records which layers were imported and which were filled in. Bar: `check`, `render`, `gen region --parent`, `gen tectonic --parent`, `gen realms --parent`, `path` and `travel` run on an imported recipe, and a generated world exported and imported again gives back its land and sea mask and its rivers within a measured tolerance.
2. **W3, W4 and W7 on imports.** Climate model 2, biomes, currents, settlements, roads, realms and travel run on an imported recipe. Mostly glue and tests. Bar: on a reimported generated world, the Koppen classes and settlement sites agree with the original's to a measured share.
3. **W6 heights from a flat drawing.** Infer a heightmap from the coast, the mountain marks and the rivers: rivers run downhill, the coast sits at sea level, marked ranges are local highs. Bar: on generated worlds with known heights, every river runs downhill, and the error against the true heights is measured and recorded. Label the output an estimate.
4. **W8 texture symbols.** `render --style fantasy` and `limned` work on an imported recipe. A lighter path draws hills, mountains and forests from `trace` outlines alone, with no third-party art.
5. **W10 hex overlay.** Numbered hexes at a stated scale over any picture or recipe. The scale comes from a georeference (`read` fits one from control points) or a stated size per hex. Reuse the hex code and numbering of `gen hexcrawl`, `gen battle --grid hex` and `gen sector`.
6. **W11 sub-hex maps.** A child hex map for a chosen parent hex ID, at a stated ratio of small hexes to one large hex. It keeps the parent hex's terrain and matches the neighbouring parents' children along shared edges. Bar: terrain shares within a measured tolerance of the parent's, and shared edges match exactly.
7. **W9 reprojection.** Add equidistant conic to `project`. Reproject a whole picture and a whole vector file in both directions, and recentre on a chosen point ([projections.md](../../references/projections.md), [formats-and-tools.md](../../references/formats-and-tools.md)). Bars: point round trips within the 1e-9 degrees of AGENTS.md, vectors moved exactly, the picture's round-trip error measured and printed, and the output sized so no source pixel is thrown away.
8. **W5 tectonics on an imported map.** Build option 2 of the wishlist's open question: fit plausible present-day plate boundaries to the land as drawn, reusing `gen tectonic`. Ask the owner on an askwright page whether options 1, 3 or 4 are also wanted and add them as new rows if so. Do not wait for the answer.
9. **W2 edit and rerun.** Commands that move a coast, raise or lower a range, or reroute a river in a recipe, then rerun the steps that depend on it (rivers, climate, settlements) and report what changed. Bar: `check` passes after each edit, and layers outside the edit's reach do not change.

## 4. What waits on the owner

Put the question on an askwright page, name the set in HANDOFF.md, and carry on with other rows:

- which tectonics options beyond option 2 are wanted;
- a new required dependency, or installing or running a downloaded third-party program (reading its docs and file formats is free);
- any account, API key, paid plan or bulk download;
- shipping symbol sets, fonts, textures or data whose licence is not clearly open;
- publishing to a package registry or plugin directory, and posting anywhere;
- any unattended or scheduled run.

## 5. When to stop

- Never stop after one row. When a row merges, start the next.
- Stop when the context check reaches CAUTION. Push the current branch, open its PR, record where it stands in HANDOFF.md, then hand over.
- Stop when every remaining row waits on the owner, and say what waits.
- When every row has shipped or been declined, set `Status: finished` in the HANDOFF section.

## 6. Hand over

1. Run the evergreen-wrapup skill if it is installed. A failure is reported and never blocks the steps below.
2. Update the "Wishlist build" section of HANDOFF.md: rows shipped with their versions, the row in flight (branch, PR, next step), askwright sets waiting, and the next row.
3. Add an event file to `ai-docs/log/`.
4. Only then print the start command for this file, `Execute <absolute path of this file>`, and the folder to start the next session in: the folder that holds the mapwright clone.
