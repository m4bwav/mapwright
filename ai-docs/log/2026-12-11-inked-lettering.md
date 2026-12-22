# 2026-12-11 Inked lettering harvest

- Fantasy labels now get seeded per-letter `dy` and `rotate` (`_inked_attrs` in scripts/mpw_render.py, PRs #114 and #115). Other styles produce the same files as before.
- Dead end: a measurement that sent `render` output to /dev/null hid a NameError crash. `cmp` then compared stale or missing files, and `check` measured its own default render. Measure from files the run just wrote, and fail loudly when a render fails (`|| echo FAIL`).
- The r/cartography post draft is in ai-docs/notes/2026-12-11-cartography-post.md.
