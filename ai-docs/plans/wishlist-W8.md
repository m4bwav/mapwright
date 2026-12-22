# W8 scope: hills, mountains and trees on a map you already have

Problem: drawn mountains, hills and trees take long practice, so many maps stay flat colour. The fantasy style draws them, but only on a recipe folder, which redraws the whole map.

## Shape

- An imported map already works with `render DIR --style fantasy` and `--style limned`. Kept as it is.
- The lighter path: `render PICTURE -o OUT` draws symbols over the picture itself. `--mountains`, `--hills` and `--forest` each take a colour in the picture, a pixel box, or a GeoJSON file of outlines (what `trace` writes).
- `--layer` writes the symbols alone on a clear ground, to lay over the map in any drawing program.
- The drawing code is the one of the fantasy style. No fonts, brushes or pictures from anyone else.

## Bars

- The picture is embedded byte for byte.
- Every symbol stands inside its area.
- No symbol covers lettering, lines or water: at most 1 in 20 of the pixels under it is ink or water.
- The same input gives the same bytes.
- World and region maps drawn from a recipe do not change.

## Limits

- Areas come from the user, or since 1.31.0 from the world folder `import` made of the picture (`--symbols-from`).
- A map with a dark ground reads as ink everywhere; `--cover` draws over it.
