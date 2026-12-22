---
date: 2026-12-22
op: release
---
# 1.42.0: the old continent a map came from (W14)

- `gen drift --back --parent MAP` lays the lands of a map together by the coasts that face each other and shows how they came apart. Scope and bars: [wishlist-W14.md](../plans/wishlist-W14.md).
- Measurements: [TESTS.md](../../TESTS.md) T-20261222-30. Lessons L-081 to L-084 in [LEARNINGS.md](../../LEARNINGS.md).
- Small calls made without asking: 4 cm a year by default; 150 km left between coasts for the shelves; lands under 3 percent ride with a neighbour; at most five guesses; no towns on a past world; the bar of the scope note (three pairs in four within 300 km) was missed at 70 percent and left as measured, because tuning to the test worlds would prove nothing.
- Dead ends:
  - Counting how well borders fit in small steps (tenths of a degree) moved nothing: at 200 km cells the fit of South America and Africa is already as good as any motion on a flat map.
  - A limit on the worst cell of a moved land fails right maps of other sizes. The average separates them.
  - Forbidding the best pair and keeping what the search then finds gives arrangements pressed against the ban. Lift the ban and let the answer settle.
  - A crack drawn by hand through a land that never opened cannot be undone. The command refuses it.
- `fetch` credited files to the first source on their host. Found while making the first gallery picture from open coast data.
- `ai-docs/tools/gallery_run.py` now writes the JSON files a gallery page shows, so pages that import them can be run again.
- What is next stands in [HANDOFF.md](../HANDOFF.md), section "Wishlist build".
