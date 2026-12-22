---
date: 2026-12-22
op: release
---
# 1.16.0: heightmaps in another projection, symbols that avoid a colour

Second pass over the wishlist gaps (W9, W8). Measurements: [TESTS.md](../../TESTS.md) T-20261222-2.

- A 16-bit value travels as two bytes in the red and green channels, so `nearest` needed no new code. `smooth` works because the cubic is linear: 256 times the high byte plus the low byte, before any rounding.
