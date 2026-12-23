## [2026-12-23] add | Old continents in full on maps of a region (1.45.0)

- What: `gen drift --back` completes lands that run off a map of a region (`scripts/mpw_beyond.py`). The fit sees the real coasts only; the merged continent is completed as one and cut where its lands tore apart. Design and dead ends: [plans/wishlist-W14.md](../plans/wishlist-W14.md). Measured: TESTS T-20261223-1.
- What took longest was the look of the made-up coasts. Two things helped more than any setting: measuring the line that the picture draws instead of a number counted on the cells (LEARNINGS L-095), and heights beside the coast that follow the distance to it (L-096).
- A dead end for later: matching the average roughness of real coasts. A few deep bays make most of that average, so every stretch came out ragged.
- Next: finding every town or tree that looks like one a person points at (wishlist rows W1 and W6).
