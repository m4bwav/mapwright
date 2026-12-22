## [2026-12-06] fix | Wiki Gallery printed its title twice

The Gallery page (wiki commits 6056e6d, 22d28af) opened with `# Gallery`, which repeated the title GitHub already shows from the file name. wikiwright `check` flags this (L-139 `title-printed-once`), plus a link to the `gallery/places` folder, which a wiki cannot serve. So the agent that wrote the gallery pushed without running `wikiwright.py check`. Fixed in wiki 476693e: removed the heading, linked a raw CSV. Check now: 16 pages, 0 errors.
Rule: run `python ../wikiwright/skills/wikiwright/scripts/wikiwright.py check ../mapwright.wiki` before every wiki push.
Follow-up: wikiwright 1.2.0 (PR #46) adds a pre-push hook that runs check; installed in ../mapwright.wiki, so a failing page can no longer be pushed from this clone.
