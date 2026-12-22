# W6 scope: heights from a flat drawing

Problem: a map imported without heights got a placeholder of 150 to 200 m on average, so rivers, climate and biomes computed from it were too warm and too wet or dry in the wrong places.

## Shape

- No new command. `import` estimates heights whenever the input holds none.
- The estimate is a river profile. Every land cell drains to a drawn river or the coast, and the ground climbs upstream at a slope that falls as the drained area grows (slope = k * area ^ -0.45, the common stream-power form). Divides end up between rivers.
- Mountain marks raise k inside them. They come from GeoJSON features tagged as mountains, from `--mountain-colour` or from `--mountain-box` on a picture.
- import.json records version `import-2` and the marked cells. Folders written as `import-1` keep the placeholder, so their `check` still passes.
- The output says "estimated", in the import report, recipe.json and heights note.

## Bars

- Every drawn river runs downhill (already a bar, kept).
- k is fitted on seeds 4 and 7 and tested on 11 and 23, which take no part in the fit.
- Mean land height within 50 percent of the original, and mean error below the placeholder's, on the held-out seeds.
- Koppen group agreement above the placeholder's on the held-out seeds.

## Limits

- A coast and rivers do not say how high the land is. Without marks the estimate gives a plausible height, not the real one.
- Since 1.19.0 drawn peaks are found by shape (`scripts/mpw_symbols.py`). Round humps are since 1.29.0. Since 1.30.0 `--shaded-relief` estimates heights from light and shadow (`scripts/mpw_shading.py`). Hill symbols are not found.
- The test maps are this tool's own worlds, so the fit is to its terrain.

## Hill arcs (second pass, 1.38.0)

- `hills` in `scripts/mpw_symbols.py`: a separate stroke whose upper edge follows a parabola within 0.75 px on average, 0.17 to 0.45 as high as wide, with four or more near each other.
- The cells within 18 map units of one go into `hills` of import.json. `estimate_heights` gives them a middle slope and, on a map that has hills, a gentler one to ground without symbols. An import.json without the key is rebuilt as before.
- Bar: better rank correlation on the mean of twelve worlds and on none worse. Met: 0.61 to 0.72, better on all (TESTS.md T-20261222-26).
- Not done: arcs that touch another symbol, forests drawn as trees.
