---
date: 2026-12-22
op: release
---
# 1.17.0: shapes for `edit` from GeoJSON; hand-over

1.10.0 to 1.17.0 shipped in one session: W8, W10, W11, W9, W5, W2, then two releases of the second pass (W9 and W8 gaps, W2 gap). Measurements: [TESTS.md](../../TESTS.md) T-20261221-6 to T-20261222-3.

- Shapes come in the coordinates of `features.geojson`: metres, y north, 1000 metres to a map unit. Files in degrees or pixels fall within 2 km of the corner and are refused.
- What is next stands in [HANDOFF.md](../HANDOFF.md), section "Wishlist build".
